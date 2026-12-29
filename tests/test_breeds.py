import pytest
from sqlalchemy import func

from app.extensions import db
from app.models import Breed
from app.services import breed_service, pet_service
from app.services.http_client import ExternalServiceError
from tests.http_fakes import FakeResponse, install_fake_get

DOG_BREEDS = [
    {
        "id": 1,
        "name": "Affenpinscher",
        "temperament": "Stubborn, Curious",
        "life_span": "10 - 12 years",
        "weight": {"imperial": "6 - 13", "metric": "3 - 6"},
        "origin": "Germany, France",
    },
    {
        "id": "labrador-retriever",
        "name": "Labrador Retriever",
        "temperament": "Friendly, Active",
        "life_span": "10 - 12 years",
        "origin": "Canada",
    },
    {"id": 3, "name": "Border Collie"},
]


def count_breeds():
    return db.session.scalar(db.select(func.count()).select_from(Breed))


def test_fetch_breeds_sends_api_key_to_dog_api(app, monkeypatch):
    app.config["DOG_API_KEY"] = "klucz-psa"
    fake = install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))

    items = breed_service.fetch_breeds("pies")

    assert len(items) == 3
    assert len(fake.calls) == 1
    assert fake.calls[0]["url"] == "https://api.thedogapi.com/v1/breeds"
    assert fake.calls[0]["headers"]["x-api-key"] == "klucz-psa"


def test_fetch_breeds_uses_cat_api_without_key_header(app, monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse([{"id": "abys", "name": "Abyssinian"}]))

    breed_service.fetch_breeds("kot")

    assert fake.calls[0]["url"] == "https://api.thecatapi.com/v1/breeds"
    assert "x-api-key" not in fake.calls[0]["headers"]


def test_fetch_breeds_follows_pages(app, monkeypatch):
    monkeypatch.setattr(breed_service, "PAGE_SIZE", 2)
    fake = install_fake_get(
        monkeypatch, FakeResponse(DOG_BREEDS[:2]), FakeResponse(DOG_BREEDS[2:])
    )

    items = breed_service.fetch_breeds("pies")

    assert len(items) == 3
    assert [call["params"]["page"] for call in fake.calls] == [0, 1]


def test_fetch_breeds_stops_when_api_ignores_paging(app, monkeypatch):
    monkeypatch.setattr(breed_service, "PAGE_SIZE", 2)
    fake = install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS[:2]))

    items = breed_service.fetch_breeds("pies")

    assert len(items) == 2
    assert len(fake.calls) == 2


def test_fetch_breeds_skips_invalid_items(app, monkeypatch):
    payload = [{"id": 1, "name": "Ok"}, {"name": "BezId"}, "tekst", {"id": 2}]
    install_fake_get(monkeypatch, FakeResponse(payload))

    items = breed_service.fetch_breeds("pies")

    assert [item["name"] for item in items] == ["Ok"]


def test_fetch_breeds_raises_on_unexpected_payload(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse({"message": "błąd"}))

    with pytest.raises(ExternalServiceError):
        breed_service.fetch_breeds("pies")


def test_sync_breeds_stores_breeds(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))

    synced = breed_service.sync_breeds("pies")

    affen = db.session.scalar(db.select(Breed).filter_by(name="Affenpinscher"))
    labrador = db.session.scalar(db.select(Breed).filter_by(name="Labrador Retriever"))
    collie = db.session.scalar(db.select(Breed).filter_by(name="Border Collie"))
    assert synced == 3
    assert count_breeds() == 3
    assert affen.weight_metric == "3 - 6"
    assert labrador.external_id == "labrador-retriever"
    assert collie.temperament is None


def test_sync_breeds_updates_existing_without_duplicates(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))
    breed_service.sync_breeds("pies")
    changed = [dict(DOG_BREEDS[0], temperament="Zmieniony")] + DOG_BREEDS[1:]
    install_fake_get(monkeypatch, FakeResponse(changed))

    breed_service.sync_breeds("pies")

    affen = db.session.scalar(db.select(Breed).filter_by(name="Affenpinscher"))
    assert count_breeds() == 3
    assert affen.temperament == "Zmieniony"


def test_sync_breeds_failure_leaves_database_unchanged(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(status_code=500))

    with pytest.raises(ExternalServiceError):
        breed_service.sync_breeds("pies")

    assert count_breeds() == 0


def test_ensure_breeds_fetches_when_table_is_empty(app, monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))

    breed_service.ensure_breeds("pies")

    assert count_breeds() == 3
    assert len(fake.calls) == 1


def test_ensure_breeds_skips_api_when_breeds_exist(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))
    breed_service.sync_breeds("pies")
    fake = install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))

    breed_service.ensure_breeds("pies")

    assert fake.calls == []


def test_ensure_breeds_waits_before_retrying_after_failure(app, monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse(status_code=500))

    breed_service.ensure_breeds("pies")
    breed_service.ensure_breeds("pies")

    assert len(fake.calls) == 1
    assert count_breeds() == 0


def test_ensure_breeds_ignores_unsupported_species(app):
    breed_service.ensure_breeds("ptak")

    assert count_breeds() == 0


def test_search_breeds_filters_case_insensitively_and_limits(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))
    breed_service.sync_breeds("pies")

    assert breed_service.search_breeds("pies", "LAB") == ["Labrador Retriever"]
    assert breed_service.search_breeds("pies", "", limit=2) == [
        "Affenpinscher",
        "Border Collie",
    ]


def test_find_breed_matches_name_case_insensitively(app, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))
    breed_service.sync_breeds("pies")

    assert breed_service.find_breed("pies", "border collie").name == "Border Collie"
    assert breed_service.find_breed("pies", "Nieznana") is None
    assert breed_service.find_breed("pies", None) is None
    assert breed_service.find_breed("kot", "Border Collie") is None


def test_breed_search_requires_login(client):
    response = client.get("/breeds/search")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_breed_search_returns_matching_names(auth_client, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))

    response = auth_client.get("/breeds/search", query_string={"species": "pies", "q": "bord"})

    assert response.get_json() == ["Border Collie"]


def test_breed_search_returns_empty_list_for_unsupported_species(auth_client):
    response = auth_client.get("/breeds/search", query_string={"species": "ptak", "q": "a"})

    assert response.get_json() == []


def test_breed_search_survives_api_failure(auth_client, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(status_code=500))

    response = auth_client.get("/breeds/search", query_string={"species": "kot", "q": "a"})

    assert response.status_code == 200
    assert response.get_json() == []


def test_pet_detail_shows_breed_info(auth_client, pet, monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(DOG_BREEDS))
    breed_service.sync_breeds("pies")
    pet_service.update_pet(
        pet, {"name": "Burek", "species": "pies", "breed": "labrador retriever"}
    )

    html = auth_client.get(f"/pets/{pet.id}").get_data(as_text=True)

    assert "O rasie: Labrador Retriever" in html
    assert "Friendly, Active" in html


def test_pet_detail_hides_breed_info_for_unknown_breed(auth_client, pet):
    pet_service.update_pet(
        pet, {"name": "Burek", "species": "pies", "breed": "Wymyślona rasa"}
    )

    html = auth_client.get(f"/pets/{pet.id}").get_data(as_text=True)

    assert "O rasie" not in html