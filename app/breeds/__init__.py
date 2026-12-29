from flask import Blueprint

bp = Blueprint("breeds", __name__, url_prefix="/breeds")

from app.breeds import routes