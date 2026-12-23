import pytest

from app import create_app
from app.auth.utils import is_safe_redirect
from app.config import TestConfig
from app.extensions import db
from app.models import User
from app.services.user_service import create_user, get_user_by_email


def register(client, email="ala@example.com", password="tajne1234", confirm=None):
    return client.post(
        "/auth/register",
        data={
            "email": email,
            "city": "",
            "password": password,
            "confirm_password": confirm if confirm is not None else password,
        },
        follow_redirects=True,
    )


def login(client, email="ala@example.com", password="tajne1234", **kwargs):
    return client.post(
        "/auth/login", data={"email": email, "password": password}, **kwargs
    )


def test_register_creates_user(client):
    response = register(client, email="Ala@Example.com")

    assert response.status_code == 200
    assert "Konto zostało utworzone" in response.get_data(as_text=True)
    assert get_user_by_email("ala@example.com") is not None


def test_register_rejects_duplicate_email(client):
    create_user("ala@example.com", "tajne1234")

    response = register(client)

    assert "już istnieje" in response.get_data(as_text=True)
    assert db.session.query(User).count() == 1


def test_register_rejects_short_password(client):
    response = register(client, password="krotkie")

    assert "co najmniej 8 znaków" in response.get_data(as_text=True)
    assert get_user_by_email("ala@example.com") is None


def test_register_rejects_password_mismatch(client):
    response = register(client, confirm="inne12345")

    assert "muszą być takie same" in response.get_data(as_text=True)
    assert get_user_by_email("ala@example.com") is None


def test_register_rejects_invalid_email(client):
    response = register(client, email="to-nie-email")

    assert "poprawny adres e-mail" in response.get_data(as_text=True)


def test_login_success_redirects_and_shows_email(client):
    create_user("ala@example.com", "tajne1234")

    response = login(client)

    assert response.status_code == 302
    assert "ala@example.com" in client.get("/").get_data(as_text=True)


def test_login_wrong_password_shows_error(client):
    create_user("ala@example.com", "tajne1234")

    response = login(client, password="zle-haslo")

    assert response.status_code == 200
    assert "Nieprawidłowy e-mail lub hasło" in response.get_data(as_text=True)


def test_login_redirects_to_safe_next_url(client):
    create_user("ala@example.com", "tajne1234")

    response = login(client, query_string={"next": "/health"})

    assert response.headers["Location"] == "/health"


def test_login_ignores_external_next_url(client):
    create_user("ala@example.com", "tajne1234")

    response = login(client, query_string={"next": "https://zlosliwa.example"})

    assert response.headers["Location"] == "/"


def test_logout_logs_user_out(client):
    create_user("ala@example.com", "tajne1234")
    login(client)

    response = client.post("/auth/logout")

    assert response.status_code == 302
    html = client.get("/").get_data(as_text=True)
    assert "Zaloguj się" in html
    assert "ala@example.com" not in html


def test_logout_requires_login(client):
    response = client.post("/auth/logout")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


@pytest.mark.parametrize(
    "target, expected",
    [
        ("/pets", True),
        ("/pets?page=2", True),
        (None, False),
        ("", False),
        ("https://zlosliwa.example", False),
        ("//zlosliwa.example", False),
        ("/\\zlosliwa.example", False),
        ("pets", False),
    ],
)
def test_is_safe_redirect(target, expected):
    assert is_safe_redirect(target) is expected


class CsrfConfig(TestConfig):
    WTF_CSRF_ENABLED = True


def test_post_without_csrf_token_is_rejected():
    app = create_app(CsrfConfig)
    with app.app_context():
        db.create_all()

        response = app.test_client().post(
            "/auth/login", data={"email": "ala@example.com", "password": "x"}
        )

        assert response.status_code == 400
        db.session.remove()