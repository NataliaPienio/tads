import pytest
import requests

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.services import breed_service, pet_service
from app.services.user_service import create_user

from flask import g, has_app_context
from flask.testing import FlaskClient


class IsolatedClient(FlaskClient):
    def open(self, *args, **kwargs):
        if has_app_context():
            g.pop("_login_user", None)
        return super().open(*args, **kwargs)

@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("Test próbował wykonać prawdziwe żądanie sieciowe.")

    monkeypatch.setattr(requests, "get", refuse)


@pytest.fixture
def app():
    breed_service.reset_sync_failures()
    app = create_app(TestConfig)
    app.test_client_class = IsolatedClient
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def user(app):
    return create_user("ala@example.com", "tajne1234")


@pytest.fixture
def other_user(app):
    return create_user("ola@example.com", "tajne1234")


@pytest.fixture
def auth_client(client, user):
    client.post(
        "/auth/login", data={"email": "ala@example.com", "password": "tajne1234"}
    )
    return client


@pytest.fixture
def pet(user):
    return pet_service.create_pet(user, {"name": "Burek", "species": "pies"})


@pytest.fixture
def other_pet(other_user):
    return pet_service.create_pet(other_user, {"name": "Mruczek", "species": "kot"})

@pytest.fixture
def admin_user(app):
    admin = create_user("admin@example.com", "tajne1234")
    admin.role = "admin"
    db.session.commit()
    return admin


@pytest.fixture
def admin_client(app, admin_user):
    client = app.test_client()
    client.post(
        "/auth/login", data={"email": "admin@example.com", "password": "tajne1234"}
    )
    return client