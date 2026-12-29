from flask import Blueprint

bp = Blueprint("food", __name__, url_prefix="/food")

from app.food import routes