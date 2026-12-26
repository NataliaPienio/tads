from flask import jsonify, render_template
from flask_login import current_user

from app.main import bp
from app.services import event_service


@bp.get("/")
def index():
    reminders = None
    if current_user.is_authenticated:
        reminders = event_service.get_reminders(current_user)
    return render_template("index.html", reminders=reminders)


@bp.get("/health")
def health():
    return jsonify(status="ok")