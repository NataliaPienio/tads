import time

from flask import current_app
from sqlalchemy import func

from app.extensions import db
from app.models import Breed
from app.services.http_client import ExternalServiceError, get_json
from app.services.pet_service import commit_or_rollback

BREED_SOURCES = {
    "pies": {"url": "https://api.thedogapi.com/v1/breeds", "key_config": "DOG_API_KEY"},
    "kot": {"url": "https://api.thecatapi.com/v1/breeds", "key_config": "CAT_API_KEY"},
}
PAGE_SIZE = 100
MAX_PAGES = 10
SYNC_RETRY_SECONDS = 60

_last_failure = {}


def reset_sync_failures():
    _last_failure.clear()


def supports_species(species):
    return species in BREED_SOURCES


def is_valid_item(item):
    return (
        isinstance(item, dict)
        and item.get("id") is not None
        and bool(str(item.get("name") or "").strip())
    )


def clip(value, length):
    if value is None:
        return None
    return str(value)[:length]


def fetch_breeds(species):
    source = BREED_SOURCES[species]
    api_key = current_app.config.get(source["key_config"])
    headers = {"x-api-key": api_key} if api_key else {}
    collected = {}
    for page in range(MAX_PAGES):
        data = get_json(
            source["url"],
            params={"limit": PAGE_SIZE, "page": page},
            headers=headers,
        )
        if not isinstance(data, list):
            raise ExternalServiceError("Nieprawidłowa odpowiedź serwisu ras.")
        new_items = 0
        for item in data:
            key = str(item["id"]) if is_valid_item(item) else None
            if key is not None and key not in collected:
                collected[key] = item
                new_items += 1
        if len(data) < PAGE_SIZE or new_items == 0:
            break
    return list(collected.values())


def parse_breed(species, item):
    weight = item.get("weight")
    weight_metric = weight.get("metric") if isinstance(weight, dict) else None
    return {
        "species": species,
        "external_id": clip(item["id"], 50),
        "name": clip(str(item["name"]).strip(), 150),
        "temperament": item.get("temperament"),
        "life_span": clip(item.get("life_span"), 50),
        "weight_metric": clip(weight_metric, 50),
        "origin": clip(item.get("origin"), 100),
    }


def sync_breeds(species):
    items = fetch_breeds(species)
    query = db.select(Breed).filter_by(species=species)
    existing = {breed.external_id: breed for breed in db.session.scalars(query)}
    for item in items:
        data = parse_breed(species, item)
        breed = existing.get(data["external_id"])
        if breed is None:
            db.session.add(Breed(**data))
        else:
            for field_name, value in data.items():
                setattr(breed, field_name, value)
    commit_or_rollback()
    return len(items)


def has_breeds(species):
    query = db.select(func.count()).select_from(Breed).where(Breed.species == species)
    return db.session.scalar(query) > 0


def ensure_breeds(species):
    if not supports_species(species) or has_breeds(species):
        return
    failed_at = _last_failure.get(species)
    if failed_at is not None and time.monotonic() - failed_at < SYNC_RETRY_SECONDS:
        return
    try:
        synced = sync_breeds(species)
    except ExternalServiceError:
        _last_failure[species] = time.monotonic()
        current_app.logger.warning("Nie udało się pobrać ras dla gatunku %s.", species)
        return
    if synced == 0:
        _last_failure[species] = time.monotonic()


def search_breeds(species, query, limit=10):
    ensure_breeds(species)
    statement = db.select(Breed.name).where(Breed.species == species)
    if query:
        statement = statement.where(
            func.lower(Breed.name).contains(query.lower(), autoescape=True)
        )
    statement = statement.order_by(Breed.name).limit(limit)
    return list(db.session.scalars(statement))


def find_breed(species, name):
    if not name:
        return None
    statement = db.select(Breed).where(
        Breed.species == species, func.lower(Breed.name) == name.strip().lower()
    )
    return db.session.scalars(statement).first()