from flask import jsonify

from app.main import bp


@bp.get("/health")
def health():
    return jsonify(status="ok")