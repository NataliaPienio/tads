from app.extensions import db
from app.models import Pet

OPTIONAL_TEXT_FIELDS = ("breed", "chip_number", "allergies", "notes")


def blank_to_none(value):
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def clean_fields(fields):
    cleaned = dict(fields)
    cleaned["name"] = cleaned["name"].strip()
    for field_name in OPTIONAL_TEXT_FIELDS:
        cleaned[field_name] = blank_to_none(cleaned.get(field_name))
    return cleaned


def commit_or_rollback():
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def list_user_pets(user):
    query = db.select(Pet).filter_by(owner_id=user.id).order_by(Pet.name)
    return db.session.scalars(query).all()


def get_user_pet_or_404(user, pet_id):
    query = db.select(Pet).filter_by(id=pet_id, owner_id=user.id)
    return db.first_or_404(query)


def create_pet(user, fields):
    pet = Pet(owner_id=user.id, **clean_fields(fields))
    db.session.add(pet)
    commit_or_rollback()
    return pet


def update_pet(pet, fields):
    for field_name, value in clean_fields(fields).items():
        setattr(pet, field_name, value)
    commit_or_rollback()
    return pet


def delete_pet(pet):
    db.session.delete(pet)
    commit_or_rollback()

def find_user_pet(user, pet_id):
    query = db.select(Pet).filter_by(id=pet_id, owner_id=user.id)
    return db.session.scalar(query)