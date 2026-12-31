from flask import jsonify, request

from app.errors import json_error


def read_json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, json_error(400, "Oczekiwano obiektu JSON w treści żądania.")
    return data, None


def validation_error(errors):
    response = jsonify(error="Błąd walidacji.", details=errors)
    response.status_code = 422
    return response


def json_response(payload, status=200, location=None):
    response = jsonify(payload)
    response.status_code = status
    if location:
        response.headers["Location"] = location
    return response