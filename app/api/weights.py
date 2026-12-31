from flask import g, jsonify

from app.api import bp
from app.api.auth import token_required
from app.api.helpers import json_response, read_json, validation_error
from app.api.serializers import weight_to_dict
from app.api.validation import validate_weight
from app.services import pet_service, weight_service


@bp.get("/pets/<int:pet_id>/weights")
@token_required
def list_weights(pet_id):
    pet = pet_service.get_user_pet_or_404(g.api_user, pet_id)
    weights = weight_service.list_pet_weights(pet)
    return jsonify([weight_to_dict(weight) for weight in weights])


@bp.post("/pets/<int:pet_id>/weights")
@token_required
def create_weight(pet_id):
    pet = pet_service.get_user_pet_or_404(g.api_user, pet_id)
    data, error = read_json()
    if error:
        return error
    cleaned, errors = validate_weight(data)
    if errors:
        return validation_error(errors)
    weight = weight_service.add_weight(pet, cleaned)
    return json_response(weight_to_dict(weight), 201)


@bp.delete("/weights/<int:weight_id>")
@token_required
def delete_weight(weight_id):
    weight = weight_service.get_user_weight_or_404(g.api_user, weight_id)
    weight_service.delete_weight(weight)
    return "", 204