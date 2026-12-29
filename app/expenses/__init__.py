from flask import Blueprint

bp = Blueprint("expenses", __name__, url_prefix="/expenses")

from app.expenses import routes