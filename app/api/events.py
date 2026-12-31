from flask import g, jsonify, request, url_for

from app.api import bp
from app.api.auth import token_required
from app.api.helpers import json_response, read_json, validation_error
from app.api.serializers import event_to_dict
from app.api.validation import validate_event
from app.services import event_service, pet_service


def resolve_pet(cleaned, errors):
    if "pet_id" not in cleaned:
        return None
    pet = pet_service.find_user_pet(g.api_user, cleaned.pop("pet_id"))
    if pet is None:
        errors["pet_id"] = "Nie znaleziono zwierzaka."
    return pet


@bp.get("/events")
@token_required
def list_events():
    events = event_service.list_user_events(g.api_user)
    pet_id = request.args.get("pet_id", type=int)
    done = request.args.get("done")
    if pet_id is not None:
        events = [event for event in events if event.pet_id == pet_id]
    if done in ("true", "false"):
        events = [event for event in events if event.done == (done == "true")]
    return jsonify([event_to_dict(event) for event in events])


@bp.post("/events")
@token_required
def create_event():
    data, error = read_json()
    if error:
        return error
    cleaned, errors = validate_event(data)
    pet = resolve_pet(cleaned, errors)
    if errors:
        return validation_error(errors)
    event = event_service.create_event(pet, cleaned)
    return json_response(
        event_to_dict(event), 201, url_for("api.get_event", event_id=event.id)
    )


@bp.get("/events/<int:event_id>")
@token_required
def get_event(event_id):
    event = event_service.get_user_event_or_404(g.api_user, event_id)
    return jsonify(event_to_dict(event))


@bp.put("/events/<int:event_id>")
@token_required
def update_event(event_id):
    event = event_service.get_user_event_or_404(g.api_user, event_id)
    data, error = read_json()
    if error:
        return error
    cleaned, errors = validate_event(data)
    pet = resolve_pet(cleaned, errors)
    if errors:
        return validation_error(errors)
    event_service.update_event(event, pet, cleaned)
    return jsonify(event_to_dict(event))


@bp.delete("/events/<int:event_id>")
@token_required
def delete_event(event_id):
    event = event_service.get_user_event_or_404(g.api_user, event_id)
    event_service.delete_event(event)
    return "", 204


@bp.post("/events/<int:event_id>/done")
@token_required
def complete_event(event_id):
    event = event_service.get_user_event_or_404(g.api_user, event_id)
    next_event = event_service.mark_done(event)
    return jsonify(
        event=event_to_dict(event),
        next_event=event_to_dict(next_event) if next_event else None,
    )