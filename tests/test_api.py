from datetime import date, timedelta

import pytest

from app import create_app
from app.api import auth as api_auth
from app.config import TestConfig
from app.extensions import db
from app.models import Event, Pet, WeightLog
from app.services import event_service, pet_service, weight_service
from app.services.user_service import create_user

PASSWORD = "tajne1234"
BASE = "/api/v1"


@pytest.fixture
def headers(client, user):
    response = client.post(
        f"{BASE}/auth/token", json={"email": "ala@example.com", "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.get_json()['token']}"}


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


def make_weight(pet, weight_kg=10.0, measured_on=None):
    return weight_service.add_weight(
        pet, {"measured_on": measured_on or date.today(), "weight_kg": weight_kg}
    )


def test_token_endpoint_returns_bearer_token(client, user):
    response = client.post(
        f"{BASE}/auth/token", json={"email": "ala@example.com", "password": PASSWORD}
    )

    body = response.get_json()
    assert response.status_code == 200
    assert body["token_type"] == "Bearer"
    assert body["token"]
    assert body["expires_in"] == api_auth.TOKEN_MAX_AGE_SECONDS


def test_token_endpoint_rejects_wrong_password(client, user):
    response = client.post(
        f"{BASE}/auth/token", json={"email": "ala@example.com", "password": "zle-haslo"}
    )

    assert response.status_code == 401
    assert "error" in response.get_json()


@pytest.mark.parametrize("payload", [[1, 2], "tekst", {"email": "ala@example.com"}, {"email": 1, "password": 2}])
def test_token_endpoint_rejects_malformed_body(client, user, payload):
    response = client.post(f"{BASE}/auth/token", json=payload)

    assert response.status_code == 400


def test_token_endpoint_rejects_non_json_body(client, user):
    response = client.post(f"{BASE}/auth/token", data="email=ala")

    assert response.status_code == 400


@pytest.mark.parametrize(
    "method, url",
    [
        ("get", f"{BASE}/me"),
        ("get", f"{BASE}/pets"),
        ("post", f"{BASE}/pets"),
        ("get", f"{BASE}/events"),
        ("get", f"{BASE}/pets/1/weights"),
    ],
)
def test_endpoints_require_token(client, method, url):
    response = getattr(client, method)(url)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "error" in response.get_json()


def test_invalid_token_is_rejected(client):
    response = client.get(f"{BASE}/me", headers={"Authorization": "Bearer niepoprawny"})

    assert response.status_code == 401


def test_wrong_authorization_scheme_is_rejected(client, headers):
    token = headers["Authorization"].split()[1]

    response = client.get(f"{BASE}/me", headers={"Authorization": f"Basic {token}"})

    assert response.status_code == 401


def test_expired_token_is_rejected(client, headers, monkeypatch):
    monkeypatch.setattr(api_auth, "TOKEN_MAX_AGE_SECONDS", -1)

    response = client.get(f"{BASE}/me", headers=headers)

    assert response.status_code == 401


def test_browser_session_does_not_grant_api_access(auth_client):
    response = auth_client.get(f"{BASE}/me")

    assert response.status_code == 401


def test_me_returns_profile_without_secrets(client, headers):
    body = client.get(f"{BASE}/me", headers=headers).get_json()

    assert body["email"] == "ala@example.com"
    assert body["role"] == "user"
    assert "password_hash" not in body


def test_api_is_exempt_from_csrf_protection():
    class CsrfConfig(TestConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(CsrfConfig)
    with app.app_context():
        db.create_all()
        create_user("ala@example.com", PASSWORD)

        response = app.test_client().post(
            f"{BASE}/auth/token", json={"email": "ala@example.com", "password": PASSWORD}
        )

        assert response.status_code == 200
        db.session.remove()


def test_unknown_api_url_returns_json_404(client, headers):
    response = client.get(f"{BASE}/nie-ma-takiego", headers=headers)

    assert response.status_code == 404
    assert response.is_json
    assert "error" in response.get_json()


def test_wrong_method_returns_json_405(client, headers):
    response = client.delete(f"{BASE}/pets", headers=headers)

    assert response.status_code == 405
    assert response.is_json


def test_list_pets_returns_only_own_pets(client, headers, pet, other_pet):
    body = client.get(f"{BASE}/pets", headers=headers).get_json()

    assert [item["name"] for item in body] == ["Burek"]


def test_pet_payload_has_expected_fields(client, headers, pet):
    body = client.get(f"{BASE}/pets/{pet.id}", headers=headers).get_json()

    assert set(body) == {
        "id", "name", "species", "breed", "birth_date",
        "chip_number", "allergies", "notes", "created_at",
    }


def test_create_pet_returns_201_with_location(client, headers, user):
    response = client.post(
        f"{BASE}/pets",
        json={"name": "  Rex ", "species": "pies", "breed": "", "birth_date": "2020-05-10"},
        headers=headers,
    )

    body = response.get_json()
    pet = db.session.get(Pet, body["id"])
    assert response.status_code == 201
    assert response.headers["Location"].endswith(f"{BASE}/pets/{body['id']}")
    assert body["name"] == "Rex"
    assert body["breed"] is None
    assert body["birth_date"] == "2020-05-10"
    assert pet.owner_id == user.id


def test_create_pet_reports_validation_errors(client, headers):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = client.post(
        f"{BASE}/pets",
        json={"name": "", "species": "smok", "birth_date": tomorrow, "chip_number": "abc"},
        headers=headers,
    )

    assert response.status_code == 422
    assert set(response.get_json()["details"]) == {"name", "species", "birth_date", "chip_number"}
    assert db.session.query(Pet).count() == 0


def test_create_pet_rejects_wrong_value_types(client, headers):
    response = client.post(
        f"{BASE}/pets", json={"name": 123, "species": ["pies"]}, headers=headers
    )

    assert response.status_code == 422
    assert set(response.get_json()["details"]) == {"name", "species"}


def test_create_pet_rejects_non_object_json(client, headers):
    response = client.post(f"{BASE}/pets", json=["Rex"], headers=headers)

    assert response.status_code == 400


def test_get_other_users_pet_returns_404(client, headers, other_pet):
    response = client.get(f"{BASE}/pets/{other_pet.id}", headers=headers)

    assert response.status_code == 404
    assert "error" in response.get_json()


def test_put_replaces_pet_data(client, headers, user):
    pet = pet_service.create_pet(user, {"name": "Burek", "species": "pies", "breed": "Owczarek"})

    response = client.put(
        f"{BASE}/pets/{pet.id}", json={"name": "Max", "species": "kot"}, headers=headers
    )

    assert response.status_code == 200
    assert pet.name == "Max"
    assert pet.species == "kot"
    assert pet.breed is None


def test_put_other_users_pet_returns_404_and_keeps_data(client, headers, other_pet):
    response = client.put(
        f"{BASE}/pets/{other_pet.id}", json={"name": "Przejęty", "species": "pies"}, headers=headers
    )

    assert response.status_code == 404
    assert other_pet.name == "Mruczek"


def test_delete_pet_returns_204(client, headers, pet):
    response = client.delete(f"{BASE}/pets/{pet.id}", headers=headers)

    assert response.status_code == 204
    assert response.data == b""
    assert db.session.query(Pet).count() == 0


def test_delete_other_users_pet_returns_404_and_keeps_pet(client, headers, other_pet):
    response = client.delete(f"{BASE}/pets/{other_pet.id}", headers=headers)

    assert response.status_code == 404
    assert db.session.query(Pet).count() == 1


def test_list_events_returns_only_own_and_supports_filters(client, headers, user, pet, other_pet):
    second_pet = pet_service.create_pet(user, {"name": "Reksio", "species": "pies"})
    make_event(pet, "Wizyta")
    done_event = make_event(pet, "Zrobione")
    event_service.mark_done(done_event)
    make_event(second_pet, "Szczepienie Reksia")
    make_event(other_pet, "Cudze")

    all_events = client.get(f"{BASE}/events", headers=headers).get_json()
    by_pet = client.get(f"{BASE}/events?pet_id={second_pet.id}", headers=headers).get_json()
    open_events = client.get(f"{BASE}/events?done=false", headers=headers).get_json()

    assert sorted(item["title"] for item in all_events) == ["Szczepienie Reksia", "Wizyta", "Zrobione"]
    assert [item["title"] for item in by_pet] == ["Szczepienie Reksia"]
    assert sorted(item["title"] for item in open_events) == ["Szczepienie Reksia", "Wizyta"]


def test_create_event_returns_201_and_defaults_repeat(client, headers, pet):
    response = client.post(
        f"{BASE}/events",
        json={"pet_id": pet.id, "type": "wizyta", "title": "Kontrola", "due_date": "2027-01-10"},
        headers=headers,
    )

    body = response.get_json()
    event = db.session.get(Event, body["id"])
    assert response.status_code == 201
    assert body["repeat"] == "none"
    assert body["due_date"] == "2027-01-10"
    assert event.pet_id == pet.id


def test_create_event_reports_validation_errors(client, headers, pet):
    response = client.post(
        f"{BASE}/events",
        json={"pet_id": pet.id, "type": "nieznany", "title": "", "due_date": "nie-data"},
        headers=headers,
    )

    assert response.status_code == 422
    assert set(response.get_json()["details"]) == {"type", "title", "due_date"}


def test_create_event_requires_pet_id(client, headers):
    response = client.post(
        f"{BASE}/events",
        json={"type": "wizyta", "title": "Kontrola", "due_date": "2027-01-10"},
        headers=headers,
    )

    assert response.status_code == 422
    assert "pet_id" in response.get_json()["details"]


def test_create_event_for_other_users_pet_is_rejected(client, headers, other_pet):
    response = client.post(
        f"{BASE}/events",
        json={"pet_id": other_pet.id, "type": "wizyta", "title": "Kontrola", "due_date": "2027-01-10"},
        headers=headers,
    )

    assert response.status_code == 422
    assert response.get_json()["details"]["pet_id"] == "Nie znaleziono zwierzaka."
    assert db.session.query(Event).count() == 0


def test_get_and_delete_own_event(client, headers, pet):
    event = make_event(pet, "Wizyta")

    got = client.get(f"{BASE}/events/{event.id}", headers=headers)
    deleted = client.delete(f"{BASE}/events/{event.id}", headers=headers)

    assert got.get_json()["title"] == "Wizyta"
    assert deleted.status_code == 204
    assert db.session.query(Event).count() == 0


def test_other_users_event_returns_404_for_all_operations(client, headers, other_pet):
    event = make_event(other_pet, "Cudze")
    payload = {"pet_id": other_pet.id, "type": "wizyta", "title": "X", "due_date": "2027-01-10"}

    assert client.get(f"{BASE}/events/{event.id}", headers=headers).status_code == 404
    assert client.put(f"{BASE}/events/{event.id}", json=payload, headers=headers).status_code == 404
    assert client.delete(f"{BASE}/events/{event.id}", headers=headers).status_code == 404
    assert client.post(f"{BASE}/events/{event.id}/done", headers=headers).status_code == 404
    assert event.title == "Cudze"
    assert db.session.query(Event).count() == 1


def test_put_event_updates_and_moves_it_to_another_own_pet(client, headers, user, pet):
    second_pet = pet_service.create_pet(user, {"name": "Reksio", "species": "pies"})
    event = make_event(pet, "Stary tytuł")

    response = client.put(
        f"{BASE}/events/{event.id}",
        json={"pet_id": second_pet.id, "type": "groomer", "title": "Nowy tytuł", "due_date": "2027-02-01"},
        headers=headers,
    )

    assert response.status_code == 200
    assert event.title == "Nowy tytuł"
    assert event.pet_id == second_pet.id


def test_complete_event_creates_next_occurrence(client, headers, pet):
    event = make_event(pet, due_date=date.today(), repeat="yearly")

    response = client.post(f"{BASE}/events/{event.id}/done", headers=headers)

    body = response.get_json()
    assert response.status_code == 200
    assert body["event"]["done"] is True
    assert body["next_event"]["due_date"] > date.today().isoformat()
    assert db.session.query(Event).count() == 2


def test_complete_event_without_repeat_has_no_next_event(client, headers, pet):
    event = make_event(pet)

    body = client.post(f"{BASE}/events/{event.id}/done", headers=headers).get_json()

    assert body["next_event"] is None


def test_list_weights_is_sorted_by_date(client, headers, pet):
    today = date.today()
    make_weight(pet, 13.0, today)
    make_weight(pet, 11.0, today - timedelta(days=2))

    body = client.get(f"{BASE}/pets/{pet.id}/weights", headers=headers).get_json()

    assert [item["weight_kg"] for item in body] == [11.0, 13.0]


def test_create_weight_returns_201(client, headers, pet):
    response = client.post(
        f"{BASE}/pets/{pet.id}/weights",
        json={"measured_on": date.today().isoformat(), "weight_kg": 12.5},
        headers=headers,
    )

    assert response.status_code == 201
    assert response.get_json()["weight_kg"] == 12.5
    assert db.session.query(WeightLog).one().pet_id == pet.id


@pytest.mark.parametrize("value", [0, -1, 500, "abc", True, None])
def test_create_weight_rejects_invalid_values(client, headers, pet, value):
    response = client.post(
        f"{BASE}/pets/{pet.id}/weights",
        json={"measured_on": date.today().isoformat(), "weight_kg": value},
        headers=headers,
    )

    assert response.status_code == 422
    assert "weight_kg" in response.get_json()["details"]
    assert db.session.query(WeightLog).count() == 0


def test_create_weight_rejects_future_date(client, headers, pet):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = client.post(
        f"{BASE}/pets/{pet.id}/weights",
        json={"measured_on": tomorrow, "weight_kg": 10},
        headers=headers,
    )

    assert response.status_code == 422
    assert "measured_on" in response.get_json()["details"]


def test_weights_of_other_users_pet_return_404(client, headers, other_pet):
    payload = {"measured_on": date.today().isoformat(), "weight_kg": 5}

    assert client.get(f"{BASE}/pets/{other_pet.id}/weights", headers=headers).status_code == 404
    assert client.post(f"{BASE}/pets/{other_pet.id}/weights", json=payload, headers=headers).status_code == 404
    assert db.session.query(WeightLog).count() == 0


def test_delete_own_weight_returns_204(client, headers, pet):
    weight = make_weight(pet)

    response = client.delete(f"{BASE}/weights/{weight.id}", headers=headers)

    assert response.status_code == 204
    assert db.session.query(WeightLog).count() == 0


def test_delete_other_users_weight_returns_404(client, headers, other_pet):
    weight = make_weight(other_pet)

    response = client.delete(f"{BASE}/weights/{weight.id}", headers=headers)

    assert response.status_code == 404
    assert db.session.query(WeightLog).count() == 1