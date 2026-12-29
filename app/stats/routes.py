from flask import jsonify, render_template
from flask_login import current_user, login_required

from app.services import stats_service
from app.stats import bp


@bp.get("/")
@login_required
def index():
    summary = stats_service.expense_summary(current_user)
    return render_template("stats/index.html", summary=summary)


@bp.get("/by-category")
@login_required
def by_category():
    return jsonify(stats_service.expenses_by_category(current_user))


@bp.get("/by-month")
@login_required
def by_month():
    return jsonify(stats_service.expenses_by_month(current_user))