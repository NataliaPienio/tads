from functools import wraps

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.api import bp
from app.api.helpers import read_json
from app.errors import json_error
from app.extensions import db
from app.models import User
from app.services.user_service import authenticate

TOKEN_MAX_AGE_SECONDS = 8 * 3600
TOKEN_SALT = "api-token"


def make_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=TOKEN_SALT)


def create_token(user):
    return make_serializer().dumps({"user_id": user.id})


def verify_token(token):
    try:
        data = make_serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
    except BadSignature:
        return None
    user = db.session.get(User, data["user_id"])
    if user is None or not user.is_active:
        return None
    return user


def unauthorized():
    response = json_error(401, "Wymagany poprawny token Bearer.")
    response.headers["WWW-Authenticate"] = "Bearer"
    return response


def token_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        user = None
        if scheme.lower() == "bearer" and token.strip():
            user = verify_token(token.strip())
        if user is None:
            return unauthorized()
        g.api_user = user
        return view(*args, **kwargs)

    return wrapper


@bp.post("/auth/token")
def issue_token():
    data, error = read_json()
    if error:
        return error
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return json_error(400, "Podaj e-mail i hasło.")
    user = authenticate(email, password)
    if user is None:
        return json_error(401, "Nieprawidłowy e-mail lub hasło.")
    if not user.is_active:
        return json_error(403, "Konto zostało zablokowane.")
    return jsonify(
        token=create_token(user),
        token_type="Bearer",
        expires_in=TOKEN_MAX_AGE_SECONDS,
    )


@bp.get("/me")
@token_required
def me():
    user = g.api_user
    return jsonify(id=user.id, email=user.email, city=user.city, role=user.role)