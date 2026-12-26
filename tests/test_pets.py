from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import Pet
from app.services import pet_service


def make_pet(owner, name="Burek", species="pies", **extra):
    return pet_service.create_pet(owner, {"name": name, "species": species, **extra})


def pet_data(**overrides):
    data = {
        "name": "Burek",
        "species": "pies",
        "breed": "",
        "birth_date": "",
        "chip_number": "",
        "allergies": "",
        "notes": "",
    }
    data.update(overrides)
    return data


def count_pets():
    return db.session.query(Pet).count()


@pytest.mark.parametrize("url", ["/pets/", "/pets/new"])
def test_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_list_shows_only_own_pets(auth_client, user, other_user):
    make_pet(user, "Burek")
    make_pet(other_user, "Mruczek", species="kot")

    html = auth_client.get("/pets/").get_data(as_text=True)

    assert "Burek" in html
    assert "Mruczek" not in html


def test_list_shows_empty_state(auth_client):
    html = auth_client.get("/pets/").get_data(as_text=True)

    assert "Nie dodałaś jeszcze żadnego zwierzaka" in html


def test_create_pet_saves_pet_for_logged_in_user(auth_client, user):
    response = auth_client.post(
        "/pets/new",
        data=pet_data(birth_date="2020-05-10"),
        follow_redirects=True,
    )

    pet = db.session.query(Pet).one()
    assert "Dodano zwierzaka: Burek" in response.get_data(as_text=True)
    assert pet.owner_id == user.id
    assert pet.birth_date == date(2020, 5, 10)
    assert pet.breed is None


def test_create_pet_requires_name(auth_client):
    response = auth_client.post("/pets/new", data=pet_data(name=""))

    assert "To pole jest wymagane" in response.get_data(as_text=True)
    assert count_pets() == 0


def test_create_pet_rejects_future_birth_date(auth_client):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = auth_client.post("/pets/new", data=pet_data(birth_date=tomorrow))

    assert "nie może być z przyszłości" in response.get_data(as_text=True)
    assert count_pets() == 0


def test_create_pet_rejects_invalid_chip_number(auth_client):
    response = auth_client.post("/pets/new", data=pet_data(chip_number="abc"))

    assert "Numer chipa to 9–15 cyfr" in response.get_data(as_text=True)
    assert count_pets() == 0


def test_detail_shows_own_pet(auth_client, user):
    pet = make_pet(user, "Burek", breed="Labrador")

    response = auth_client.get(f"/pets/{pet.id}")

    assert response.status_code == 200
    assert "Labrador" in response.get_data(as_text=True)


def test_detail_of_other_users_pet_returns_404(auth_client, other_user):
    pet = make_pet(other_user, "Mruczek", species="kot")

    response = auth_client.get(f"/pets/{pet.id}")

    assert response.status_code == 404


def test_edit_updates_pet(auth_client, user):
    pet = make_pet(user, "Burek")

    response = auth_client.post(
        f"/pets/{pet.id}/edit",
        data=pet_data(name="Max", breed="Owczarek"),
        follow_redirects=True,
    )

    assert "Zapisano zmiany" in response.get_data(as_text=True)
    assert pet.name == "Max"
    assert pet.breed == "Owczarek"


def test_edit_other_users_pet_returns_404_and_keeps_data(auth_client, other_user):
    pet = make_pet(other_user, "Mruczek", species="kot")

    response = auth_client.post(f"/pets/{pet.id}/edit", data=pet_data(name="Przejęty"))

    assert response.status_code == 404
    assert pet.name == "Mruczek"


def test_delete_removes_pet(auth_client, user):
    pet = make_pet(user, "Burek")

    response = auth_client.post(f"/pets/{pet.id}/delete")

    assert response.status_code == 302
    assert count_pets() == 0


def test_delete_other_users_pet_returns_404_and_keeps_pet(auth_client, other_user):
    pet = make_pet(other_user, "Mruczek", species="kot")

    response = auth_client.post(f"/pets/{pet.id}/delete")

    assert response.status_code == 404
    assert count_pets() == 1


def test_delete_requires_post(auth_client, user):
    pet = make_pet(user, "Burek")

    response = auth_client.get(f"/pets/{pet.id}/delete")

    assert response.status_code == 405


def test_deleting_user_removes_their_pets(user):
    make_pet(user, "Burek")
    make_pet(user, "Reksio")

    db.session.delete(user)
    db.session.commit()

    assert count_pets() == 0