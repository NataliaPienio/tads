from flask import Blueprint

bp = Blueprint("weights", __name__, url_prefix="/weights")

from app.weights import routes