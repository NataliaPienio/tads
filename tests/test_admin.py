from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from app.extensions import db
from app.services import admin_service, event_service, expense_service, pet_service
from app.services.user_service import create_user

PASSWORD = "tajne1234"
TODAY = date(2026, 12, 26)
ADMIN_URLS = [
    "/admin/",
    "/admin/users",
    "/admin/stats/pets-by-species",
    "/admin/stats/signups",
]


@pytest.mark.parametrize("url", ADMIN_URLS)
def test_admin_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


@pytest.mark.parametrize("url", ADMIN_URLS)
def test_regular_user_gets_403_on_admin_pages(auth_client, url):
    assert auth_client.get(url).status_code == 403


@pytest.mark.parametrize("action", ["block", "unblock", "promote", "demote"])
def test_regular_user_cannot_use_admin_actions(auth_client, other_user, action):
    response = auth_client.post(f"/admin/users/{other_user.id}/{action}")

    assert response.status_code == 403
    assert other_user.is_active is True
    assert other_user.role == "user"


def test_user_properties(user, admin_user):
    assert user.is_admin is False
    assert admin_user.is_admin is True
    assert user.is_active is True


def test_admin_link_is_visible_only_for_admins(admin_client, auth_client):
    assert "Panel admina" in admin_client.get("/").get_data(as_text=True)
    assert "Panel admina" not in auth_client.get("/").get_data(as_text=True)


def test_admin_dashboard_shows_overview(admin_client, pet):
    html = admin_client.get("/admin/").get_data(as_text=True)

    assert "Panel administratora" in html
    assert "Użytkownicy" in html


def test_users_page_lists_all_users(admin_client, pet, other_user):
    html = admin_client.get("/admin/users").get_data(as_text=True)

    assert "admin@example.com" in html
    assert "ala@example.com" in html
    assert "ola@example.com" in html


def test_admin_can_block_and_unblock_user(admin_client, other_user):
    blocked = admin_client.post(
        f"/admin/users/{other_user.id}/block", follow_redirects=True
    )
    assert "Zablokowano konto" in blocked.get_data(as_text=True)
    assert other_user.is_active is False

    unblocked = admin_client.post(
        f"/admin/users/{other_user.id}/unblock", follow_redirects=True
    )
    assert "Odblokowano konto" in unblocked.get_data(as_text=True)
    assert other_user.is_active is True


def test_blocked_user_cannot_log_in(app, admin_client, other_user):
    admin_client.post(f"/admin/users/{other_user.id}/block")

    response = app.test_client().post(
        "/auth/login", data={"email": "ola@example.com", "password": PASSWORD}
    )

    assert response.status_code == 200
    assert "Konto zostało zablokowane" in response.get_data(as_text=True)


def test_blocking_ends_existing_session(auth_client, admin_client, user):
    assert auth_client.get("/pets/").status_code == 200

    admin_client.post(f"/admin/users/{user.id}/block")
    response = auth_client.get("/pets/")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_blocked_user_cannot_get_api_token(client, admin_client, user):
    admin_client.post(f"/admin/users/{user.id}/block")

    response = client.post(
        "/api/v1/auth/token", json={"email": "ala@example.com", "password": PASSWORD}
    )

    assert response.status_code == 403


def test_blocking_invalidates_existing_api_token(client, admin_client, user):
    token = client.post(
        "/api/v1/auth/token", json={"email": "ala@example.com", "password": PASSWORD}
    ).get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/me", headers=headers).status_code == 200

    admin_client.post(f"/admin/users/{user.id}/block")

    assert client.get("/api/v1/me", headers=headers).status_code == 401


def test_admin_cannot_block_or_demote_self(admin_client, admin_user):
    blocked = admin_client.post(
        f"/admin/users/{admin_user.id}/block", follow_redirects=True
    )
    demoted = admin_client.post(
        f"/admin/users/{admin_user.id}/demote", follow_redirects=True
    )

    assert "Nie możesz zablokować własnego konta" in blocked.get_data(as_text=True)
    assert "Nie możesz odebrać sobie roli administratora" in demoted.get_data(as_text=True)
    assert admin_user.is_active is True
    assert admin_user.role == "admin"


def test_admin_can_promote_and_demote_user(app, admin_client, other_user):
    admin_client.post(f"/admin/users/{other_user.id}/promote")
    assert other_user.role == "admin"

    promoted = app.test_client()
    promoted.post("/auth/login", data={"email": "ola@example.com", "password": PASSWORD})
    assert promoted.get("/admin/").status_code == 200

    admin_client.post(f"/admin/users/{other_user.id}/demote")
    assert other_user.role == "user"
    assert promoted.get("/admin/").status_code == 403


def test_admin_action_on_unknown_user_returns_404(admin_client):
    assert admin_client.post("/admin/users/999/block").status_code == 404


def test_admin_actions_accept_only_post(admin_client, other_user):
    assert admin_client.get(f"/admin/users/{other_user.id}/block").status_code == 405


def test_admin_stats_endpoints_return_chart_data(admin_client, pet, other_pet):
    species = admin_client.get("/admin/stats/pets-by-species").get_json()
    signups = admin_client.get("/admin/stats/signups").get_json()

    assert sorted(zip(species["labels"], species["values"])) == [("Kot", 1), ("Pies", 1)]
    assert len(signups["labels"]) == 12
    assert sum(signups["values"]) == 3


def test_list_users_with_pet_counts(admin_user, user, pet, other_user):
    pet_service.create_pet(user, {"name": "Reksio", "species": "pies"})

    rows = admin_service.list_users_with_pet_counts()

    counts = {row[0].email: row[1] for row in rows}
    assert counts == {
        "admin@example.com": 0,
        "ala@example.com": 2,
        "ola@example.com": 0,
    }


def test_overview_counts_resources(admin_user, user, pet, other_user):
    base = {"type": "wizyta", "repeat": "none", "notes": None}
    event_service.create_event(
        pet, {**base, "title": "Zaległe", "due_date": TODAY - timedelta(days=2)}
    )
    event_service.create_event(
        pet, {**base, "title": "Wkrótce", "due_date": TODAY + timedelta(days=3)}
    )
    finished = event_service.create_event(
        pet, {**base, "title": "Zrobione", "due_date": TODAY - timedelta(days=5)}
    )
    event_service.mark_done(finished, today=TODAY)
    expense_service.create_expense(
        pet,
        {
            "category": "karma",
            "amount": Decimal("12.50"),
            "spent_on": TODAY,
            "description": None,
        },
    )

    assert admin_service.overview(today=TODAY) == {
        "users": 3,
        "active_users": 3,
        "blocked_users": 0,
        "admins": 1,
        "pets": 1,
        "open_events": 2,
        "overdue_events": 1,
        "expenses_total_grosze": 1250,
    }


def test_overview_counts_blocked_users(admin_user, other_user):
    other_user.is_active = False
    db.session.commit()

    result = admin_service.overview(today=TODAY)

    assert result["active_users"] == 1
    assert result["blocked_users"] == 1


def test_signups_by_month_counts_users_in_window(app):
    accounts = [
        ("a@example.com", datetime(2026, 9, 1)),
        ("b@example.com", datetime(2026, 10, 15)),
        ("c@example.com", datetime(2026, 12, 1)),
        ("d@example.com", datetime(2026, 12, 20)),
    ]
    for email, created_at in accounts:
        create_user(email, PASSWORD).created_at = created_at
    db.session.commit()

    result = admin_service.signups_by_month(months=3, today=TODAY)

    assert result == {"labels": ["2026-10", "2026-11", "2026-12"], "values": [1, 0, 2]}