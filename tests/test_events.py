from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import Event
from app.services import event_service, ics_service, pet_service
from app.services.event_service import add_months, group_events

TODAY = date(2026, 12, 26)


def make_event(pet, title="Szczepienie", due_date=None, **extra):
    fields = {
        "type": "szczepienie",
        "title": title,
        "due_date": due_date or date.today(),
        "repeat": "none",
        "notes": None,
        **extra,
    }
    return event_service.create_event(pet, fields)


def event_data(pet, **overrides):
    data = {
        "pet_id": str(pet.id),
        "type": "szczepienie",
        "title": "Szczepienie na wściekliznę",
        "due_date": "2027-01-10",
        "repeat": "none",
        "notes": "",
    }
    data.update(overrides)
    return data


def count_events():
    return db.session.query(Event).count()


@pytest.mark.parametrize(
    "start, months, expected",
    [
        (date(2026, 1, 31), 1, date(2026, 2, 28)),
        (date(2024, 1, 31), 1, date(2024, 2, 29)),
        (date(2026, 12, 15), 1, date(2027, 1, 15)),
        (date(2026, 3, 10), 12, date(2027, 3, 10)),
        (date(2026, 11, 30), 3, date(2027, 2, 28)),
    ],
)
def test_add_months(start, months, expected):
    assert add_months(start, months) == expected


def test_group_events_splits_by_date_and_status():
    events = [
        Event(title="stare", due_date=TODAY - timedelta(days=1), done=False),
        Event(title="dzis", due_date=TODAY, done=False),
        Event(title="za14", due_date=TODAY + timedelta(days=14), done=False),
        Event(title="za15", due_date=TODAY + timedelta(days=15), done=False),
        Event(title="zrobione", due_date=TODAY - timedelta(days=5), done=True),
    ]

    groups = group_events(events, today=TODAY)

    titles = {name: [event.title for event in items] for name, items in groups.items()}
    assert titles == {
        "overdue": ["stare"],
        "upcoming": ["dzis", "za14"],
        "later": ["za15"],
        "done": ["zrobione"],
    }


def test_mark_done_without_repeat_creates_no_new_event(pet):
    event = make_event(pet, due_date=TODAY)

    result = event_service.mark_done(event, today=TODAY)

    assert result is None
    assert event.done is True
    assert count_events() == 1


def test_mark_done_with_repeat_creates_next_event(pet):
    event = make_event(
        pet,
        title="Szczepienie roczne",
        due_date=date(2026, 12, 20),
        repeat="yearly",
        notes="Przynieść książeczkę",
    )

    next_event = event_service.mark_done(event, today=TODAY)

    assert event.done is True
    assert next_event.due_date == date(2027, 12, 20)
    assert next_event.done is False
    assert next_event.title == "Szczepienie roczne"
    assert next_event.repeat == "yearly"
    assert next_event.notes == "Przynieść książeczkę"
    assert next_event.pet_id == pet.id


def test_mark_done_skips_occurrences_in_the_past(pet):
    event = make_event(pet, due_date=date(2024, 12, 1), repeat="yearly")

    next_event = event_service.mark_done(event, today=TODAY)

    assert next_event.due_date == date(2027, 12, 1)


def test_mark_done_quarterly(pet):
    event = make_event(pet, due_date=date(2026, 12, 20), repeat="quarterly")

    next_event = event_service.mark_done(event, today=TODAY)

    assert next_event.due_date == date(2027, 3, 20)


def test_mark_done_twice_does_not_duplicate_next_event(pet):
    event = make_event(pet, due_date=date(2026, 12, 20), repeat="yearly")

    event_service.mark_done(event, today=TODAY)
    second = event_service.mark_done(event, today=TODAY)

    assert second is None
    assert count_events() == 2


def test_get_reminders_returns_only_own_open_events_in_range(user, pet, other_pet):
    make_event(pet, title="zaległe", due_date=TODAY - timedelta(days=2))
    make_event(pet, title="wkrótce", due_date=TODAY + timedelta(days=3))
    make_event(pet, title="później", due_date=TODAY + timedelta(days=40))
    done = make_event(pet, title="zrobione", due_date=TODAY - timedelta(days=1))
    event_service.mark_done(done, today=TODAY)
    make_event(other_pet, title="cudze", due_date=TODAY - timedelta(days=1))

    reminders = event_service.get_reminders(user, today=TODAY)

    assert [event.title for event in reminders["overdue"]] == ["zaległe"]
    assert [event.title for event in reminders["upcoming"]] == ["wkrótce"]
    assert reminders["later"] == []
    assert reminders["done"] == []


def test_build_ics_contains_event_data(pet):
    event = make_event(
        pet,
        title="Wizyta, kontrola; szczepienie",
        due_date=date(2027, 1, 10),
        notes="Linia 1\nLinia 2",
    )

    content = ics_service.build_ics([event], "PetPlanner")

    assert content.startswith("BEGIN:VCALENDAR\r\n")
    assert content.endswith("END:VCALENDAR\r\n")
    assert "DTSTART;VALUE=DATE:20270110" in content
    assert "DTEND;VALUE=DATE:20270111" in content
    assert "SUMMARY:Burek: Wizyta\\, kontrola\\; szczepienie" in content
    assert "DESCRIPTION:Linia 1\\nLinia 2" in content


@pytest.mark.parametrize("url", ["/events/", "/events/new", "/events/export.ics"])
def test_event_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_create_without_pets_redirects_to_add_pet(auth_client):
    response = auth_client.get("/events/new", follow_redirects=True)

    assert "Najpierw dodaj zwierzaka" in response.get_data(as_text=True)


def test_create_event_saves_event(auth_client, pet):
    response = auth_client.post(
        "/events/new",
        data=event_data(pet, repeat="yearly"),
        follow_redirects=True,
    )

    event = db.session.query(Event).one()
    assert "Dodano wydarzenie" in response.get_data(as_text=True)
    assert event.pet_id == pet.id
    assert event.due_date == date(2027, 1, 10)
    assert event.repeat == "yearly"
    assert event.notes is None


def test_create_event_requires_title(auth_client, pet):
    response = auth_client.post("/events/new", data=event_data(pet, title=""))

    assert "To pole jest wymagane" in response.get_data(as_text=True)
    assert count_events() == 0


def test_create_event_requires_date(auth_client, pet):
    response = auth_client.post("/events/new", data=event_data(pet, due_date=""))

    assert "To pole jest wymagane" in response.get_data(as_text=True)
    assert count_events() == 0


def test_create_event_for_other_users_pet_is_rejected(auth_client, pet, other_pet):
    response = auth_client.post("/events/new", data=event_data(other_pet))

    assert response.status_code == 200
    assert count_events() == 0


def test_list_shows_only_own_events(auth_client, pet, other_pet):
    make_event(pet, title="Moje wydarzenie")
    make_event(other_pet, title="Cudze wydarzenie")

    html = auth_client.get("/events/").get_data(as_text=True)

    assert "Moje wydarzenie" in html
    assert "Cudze wydarzenie" not in html


def test_complete_event_creates_next_occurrence(auth_client, pet):
    event = make_event(pet, due_date=date.today(), repeat="yearly")

    response = auth_client.post(f"/events/{event.id}/done", follow_redirects=True)

    assert "Kolejny termin" in response.get_data(as_text=True)
    assert event.done is True
    assert count_events() == 2


def test_complete_other_users_event_returns_404(auth_client, other_pet):
    event = make_event(other_pet)

    response = auth_client.post(f"/events/{event.id}/done")

    assert response.status_code == 404
    assert event.done is False


def test_edit_event_updates_data(auth_client, pet):
    event = make_event(pet, title="Stary tytuł")

    response = auth_client.post(
        f"/events/{event.id}/edit",
        data=event_data(pet, title="Nowy tytuł"),
        follow_redirects=True,
    )

    assert "Zapisano zmiany" in response.get_data(as_text=True)
    assert event.title == "Nowy tytuł"


def test_edit_other_users_event_returns_404(auth_client, pet, other_pet):
    event = make_event(other_pet, title="Cudze")

    response = auth_client.post(
        f"/events/{event.id}/edit", data=event_data(pet, title="Przejęte")
    )

    assert response.status_code == 404
    assert event.title == "Cudze"


def test_delete_event_removes_it(auth_client, pet):
    event = make_event(pet)

    response = auth_client.post(f"/events/{event.id}/delete")

    assert response.status_code == 302
    assert count_events() == 0


def test_delete_other_users_event_returns_404(auth_client, other_pet):
    event = make_event(other_pet)

    response = auth_client.post(f"/events/{event.id}/delete")

    assert response.status_code == 404
    assert count_events() == 1


def test_export_ics_contains_only_own_open_events(auth_client, pet, other_pet):
    make_event(pet, title="Moje otwarte")
    done = make_event(pet, title="Moje zrobione")
    event_service.mark_done(done)
    make_event(other_pet, title="Cudze")

    response = auth_client.get("/events/export.ics")
    body = response.get_data(as_text=True)

    assert response.mimetype == "text/calendar"
    assert "Moje otwarte" in body
    assert "Moje zrobione" not in body
    assert "Cudze" not in body


def test_index_shows_overdue_event_for_logged_in_user(auth_client, pet):
    make_event(
        pet, title="Odrobaczanie zaległe", due_date=date.today() - timedelta(days=3)
    )

    html = auth_client.get("/").get_data(as_text=True)

    assert "Zaległe" in html
    assert "Odrobaczanie zaległe" in html


def test_pet_detail_lists_its_events(auth_client, pet):
    make_event(pet, title="Wizyta kontrolna")

    html = auth_client.get(f"/pets/{pet.id}").get_data(as_text=True)

    assert "Wizyta kontrolna" in html


def test_deleting_pet_removes_its_events(pet):
    make_event(pet)
    make_event(pet, title="Druga")

    pet_service.delete_pet(pet)

    assert count_events() == 0