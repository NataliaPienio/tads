import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User


def make_user(email="ala@example.com", password="tajne123"):
    user = User(email=email)
    user.set_password(password)
    return user


def test_password_is_hashed(app):
    user = make_user(password="tajne123")

    assert user.password_hash != "tajne123"


def test_check_password(app):
    user = make_user(password="tajne123")

    assert user.check_password("tajne123") is True
    assert user.check_password("zle-haslo") is False


def test_new_user_has_default_role(app):
    user = make_user()
    db.session.add(user)
    db.session.commit()

    assert user.role == "user"
    assert user.created_at is not None


def test_email_must_be_unique(app):
    db.session.add(make_user(email="ala@example.com"))
    db.session.commit()

    db.session.add(make_user(email="ala@example.com"))

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()