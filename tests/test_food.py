from app.extensions import db
from app.models import FoodProduct, PetFood
from app.services import food_service, pet_service
from app.services.http_client import ExternalServiceError
from tests.http_fakes import FakeResponse, install_fake_get

import pytest

BARCODE = "5901234123457"
PRODUCT_RESPONSE = {
    "code": BARCODE,
    "status": 1,
    "status_verbose": "product found",
    "product": {
        "code": BARCODE,
        "product_name": "Karma dla psa Premium",
        "brands": "PetBrand",
        "quantity": "2 kg",
        "ingredients_text": "Kurczak, ryż, marchew",
    },
}
NOT_FOUND_RESPONSE = {"code": BARCODE, "status": 0, "status_verbose": "product not found"}


def make_product(barcode="1111111111111", name="Karma testowa"):
    product = FoodProduct(barcode=barcode, name=name)
    db.session.add(product)
    db.session.commit()
    return product


def count_pet_foods():
    return db.session.query(PetFood).count()


def test_normalize_barcode_removes_spaces_and_hyphens():
    assert food_service.normalize_barcode(" 5901 234-123457 ") == BARCODE
    assert food_service.normalize_barcode(None) == ""


def test_fetch_product_parses_response_and_requests_given_barcode(app, monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse(PRODUCT_RESPONSE))

    product = food_service.fetch_product(BARCODE)

    assert product == {
        "barcode": BARCODE,
        "name": "Karma dla psa Premium",
        "brand": "PetBrand",
        "quantity": "2 kg",
        "ingredients": "Kurczak, ryż, marchew",
    }
    assert fake.calls[0]["url"].endswith(f"{BARCODE}.json")
    assert "product_name" in fake.calls[0]["params"]["fields"]


@pytest.mark.parametrize(
    "response",
    [FakeResponse(NOT_FOUND_RESPONSE), FakeResponse(status_code=404), FakeResponse({"status": 1, "product": {}})],
)
def test_fetch_product_returns_none_for_unknown_product(app, monkeypatch, response):
    install_fake_get(monkeypatch, response)

    assert food_service.fetch_product(BARCODE) is None


def test_fetch_product_raises_when_service_is_down(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(status_code=503))

    with pytest.raises(ExternalServiceError):
        food_service.fetch_product(BARCODE)


def test_get_or_fetch_product_saves_and_reuses_product(app, monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse(PRODUCT_RESPONSE))

    first = food_service.get_or_fetch_product(BARCODE)
    second = food_service.get_or_fetch_product(BARCODE)

    assert first.id == second.id
    assert db.session.query(FoodProduct).count() == 1
    assert len(fake.calls) == 1


def test_get_or_fetch_product_returns_none_and_saves_nothing(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(NOT_FOUND_RESPONSE))

    assert food_service.get_or_fetch_product(BARCODE) is None
    assert db.session.query(FoodProduct).count() == 0


def test_assign_food_creates_and_replaces_assignment(pet):
    first = make_product("1111111111111", "Karma A")
    second = make_product("2222222222222", "Karma B")

    food_service.assign_food(pet, first)
    food_service.assign_food(pet, second)

    assert count_pet_foods() == 1
    assert pet.food.product.name == "Karma B"


def test_remove_food_deletes_assignment_and_is_safe_without_one(pet):
    food_service.remove_food(pet)
    food_service.assign_food(pet, make_product())

    food_service.remove_food(pet)

    assert count_pet_foods() == 0


def test_food_pages_require_login(client):
    response = client.get("/food/pet/1")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_food_form_is_displayed(auth_client, pet):
    response = auth_client.get(f"/food/pet/{pet.id}")

    assert response.status_code == 200
    assert "Kod kreskowy" in response.get_data(as_text=True)


def test_assign_food_via_form(auth_client, pet, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(PRODUCT_RESPONSE))

    response = auth_client.post(
        f"/food/pet/{pet.id}", data={"barcode": "5901234 123457"}, follow_redirects=True
    )

    assert "Przypisano karmę: Karma dla psa Premium" in response.get_data(as_text=True)
    assert pet.food.product.barcode == BARCODE


def test_assign_unknown_barcode_shows_warning(auth_client, pet, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(NOT_FOUND_RESPONSE))

    response = auth_client.post(f"/food/pet/{pet.id}", data={"barcode": BARCODE})

    assert "Nie znaleziono karmy" in response.get_data(as_text=True)
    assert count_pet_foods() == 0


def test_assign_food_survives_service_outage(auth_client, pet, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(status_code=503))

    response = auth_client.post(f"/food/pet/{pet.id}", data={"barcode": BARCODE})

    assert response.status_code == 200
    assert "Nie udało się połączyć" in response.get_data(as_text=True)
    assert count_pet_foods() == 0


def test_assign_food_rejects_invalid_barcode_without_calling_api(auth_client, pet, monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse(PRODUCT_RESPONSE))

    response = auth_client.post(f"/food/pet/{pet.id}", data={"barcode": "abc"})

    assert "Kod kreskowy to 8–14 cyfr" in response.get_data(as_text=True)
    assert fake.calls == []


def test_food_of_other_users_pet_returns_404(auth_client, other_pet):
    assert auth_client.get(f"/food/pet/{other_pet.id}").status_code == 404
    assert auth_client.post(f"/food/pet/{other_pet.id}", data={"barcode": BARCODE}).status_code == 404
    assert auth_client.post(f"/food/pet/{other_pet.id}/remove").status_code == 404


def test_remove_food_via_route(auth_client, pet):
    food_service.assign_food(pet, make_product())

    response = auth_client.post(f"/food/pet/{pet.id}/remove")

    assert response.status_code == 302
    assert count_pet_foods() == 0


def test_pet_detail_shows_assigned_food(auth_client, pet):
    product = make_product(name="Karma Premium Test")
    product.ingredients = "Kurczak i ryż"
    db.session.commit()
    food_service.assign_food(pet, product)

    html = auth_client.get(f"/pets/{pet.id}").get_data(as_text=True)

    assert "Karma Premium Test" in html
    assert "Kurczak i ryż" in html


def test_deleting_pet_removes_food_assignment(pet):
    food_service.assign_food(pet, make_product())

    pet_service.delete_pet(pet)

    assert count_pet_foods() == 0
    assert db.session.query(FoodProduct).count() == 1