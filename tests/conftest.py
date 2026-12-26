import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.services.user_service import create_user
from app.services import pet_service



@pytest.fixture
def app():
    app = create_app(TestConfig)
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