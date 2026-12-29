from flask import jsonify, request
from flask_login import login_required

from app.breeds import bp
from app.services import breed_service


@bp.get("/search")
@login_required
def search():
    species = request.args.get("species", "")
    query = request.args.get("q", "").strip()
    if not breed_service.supports_species(species):
        return jsonify([])
    return jsonify(breed_service.search_breeds(species, query))