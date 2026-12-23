import pytest
from sqlalchemy.exc import IntegrityError

from app.services.user_service import authenticate, create_user, get_user_by_email


def test_create_user_normalizes_email(app):
    user = create_user("  Ala@Example.COM ", "tajne1234")

    assert user.email == "ala@example.com"
    assert user.password_hash != "tajne1234"


def test_get_user_by_email_ignores_case(app):
    create_user("ala@example.com", "tajne1234")

    assert get_user_by_email("ALA@example.com") is not None
    assert get_user_by_email("inna@example.com") is None


def test_create_user_duplicate_raises_and_keeps_session_usable(app):
    create_user("ala@example.com", "tajne1234")

    with pytest.raises(IntegrityError):
        create_user("ala@example.com", "inne12345")

    assert get_user_by_email("ala@example.com") is not None


def test_authenticate_returns_user_for_valid_credentials(app):
    create_user("ala@example.com", "tajne1234")

    assert authenticate("ala@example.com", "tajne1234") is not None


def test_authenticate_returns_none_for_invalid_credentials(app):
    create_user("ala@example.com", "tajne1234")

    assert authenticate("ala@example.com", "zle-haslo") is None
    assert authenticate("nieznany@example.com", "tajne1234") is None