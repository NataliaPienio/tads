from flask import g, jsonify, url_for

from app.api import bp
from app.api.auth import token_required
from app.api.helpers import json_response, read_json, validation_error
from app.api.serializers import pet_to_dict
from app.api.validation import validate_pet
from app.services import pet_service


@bp.get("/pets")
@token_required
def list_pets():
    pets = pet_service.list_user_pets(g.api_user)
    return jsonify([pet_to_dict(pet) for pet in pets])


@bp.post("/pets")
@token_required
def create_pet():
    data, error = read_json()
    if error:
        return error
    cleaned, errors = validate_pet(data)
    if errors:
        return validation_error(errors)
    pet = pet_service.create_pet(g.api_user, cleaned)
    return json_response(
        pet_to_dict(pet), 201, url_for("api.get_pet", pet_id=pet.id)
    )


@bp.get("/pets/<int:pet_id>")
@token_required
def get_pet(pet_id):
    pet = pet_service.get_user_pet_or_404(g.api_user, pet_id)
    return jsonify(pet_to_dict(pet))


@bp.put("/pets/<int:pet_id>")
@token_required
def update_pet(pet_id):
    pet = pet_service.get_user_pet_or_404(g.api_user, pet_id)
    data, error = read_json()
    if error:
        return error
    cleaned, errors = validate_pet(data)
    if errors:
        return validation_error(errors)
    pet_service.update_pet(pet, cleaned)
    return jsonify(pet_to_dict(pet))


@bp.delete("/pets/<int:pet_id>")
@token_required
def delete_pet(pet_id):
    pet = pet_service.get_user_pet_or_404(g.api_user, pet_id)
    pet_service.delete_pet(pet)
    return "", 204