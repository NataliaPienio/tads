import re

from app.extensions import db
from app.models import FoodProduct, PetFood
from app.services.http_client import get_json
from app.services.pet_service import commit_or_rollback

FOOD_API_URL = "https://world.openpetfoodfacts.org/api/v2/product/{barcode}.json"
FOOD_FIELDS = "code,product_name,brands,quantity,ingredients_text"
BARCODE_PATTERN = re.compile(r"^\d{8,14}$")


def normalize_barcode(raw):
    return re.sub(r"[\s-]", "", raw or "")


def fetch_product(barcode):
    data = get_json(
        FOOD_API_URL.format(barcode=barcode), params={"fields": FOOD_FIELDS}
    )
    if not isinstance(data, dict) or data.get("status") == 0:
        return None
    product = data.get("product")
    if not isinstance(product, dict) or not product.get("product_name"):
        return None
    return {
        "barcode": barcode,
        "name": str(product["product_name"]).strip()[:200],
        "brand": (product.get("brands") or None),
        "quantity": (product.get("quantity") or None),
        "ingredients": (product.get("ingredients_text") or None),
    }


def get_or_fetch_product(barcode):
    cached = db.session.scalar(db.select(FoodProduct).filter_by(barcode=barcode))
    if cached is not None:
        return cached
    data = fetch_product(barcode)
    if data is None:
        return None
    product = FoodProduct(**data)
    db.session.add(product)
    commit_or_rollback()
    return product


def assign_food(pet, product):
    pet_food = db.session.scalar(db.select(PetFood).filter_by(pet_id=pet.id))
    if pet_food is None:
        db.session.add(PetFood(pet_id=pet.id, product_id=product.id))
    else:
        pet_food.product_id = product.id
    commit_or_rollback()


def remove_food(pet):
    pet_food = db.session.scalar(db.select(PetFood).filter_by(pet_id=pet.id))
    if pet_food is not None:
        db.session.delete(pet_food)
        commit_or_rollback()