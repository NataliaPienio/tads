from flask import jsonify, render_template, request

from app.extensions import db


def is_api_request():
    return request.path.startswith("/api/")


def json_error(status, message):
    response = jsonify(error=message)
    response.status_code = status
    return response


def register_error_handlers(app):
    @app.errorhandler(403)
    def forbidden(error):
        if is_api_request():
            return json_error(403, "Brak dostępu do tego zasobu.")
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        if is_api_request():
            return json_error(404, "Nie znaleziono zasobu.")
        return render_template("errors/404.html"), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        if is_api_request():
            return json_error(405, "Metoda niedozwolona dla tego adresu.")
        return error

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        if is_api_request():
            return json_error(500, "Wystąpił błąd serwera.")
        return render_template("errors/500.html"), 500