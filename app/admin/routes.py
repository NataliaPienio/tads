from flask import flash, jsonify, redirect, render_template, url_for
from flask_login import current_user

from app.admin import bp
from app.auth.decorators import admin_required
from app.services import admin_service
from app.services.admin_service import AdminActionError


def run_action(user_id, action, success_message):
    target = admin_service.get_user_or_404(user_id)
    try:
        action(target)
    except AdminActionError as error:
        flash(str(error), "danger")
    else:
        flash(success_message.format(email=target.email), "success")
    return redirect(url_for("admin.users"))


@bp.get("/")
@admin_required
def dashboard():
    return render_template("admin/dashboard.html", overview=admin_service.overview())


@bp.get("/stats/pets-by-species")
@admin_required
def pets_by_species():
    return jsonify(admin_service.pets_by_species())


@bp.get("/stats/signups")
@admin_required
def signups():
    return jsonify(admin_service.signups_by_month())


@bp.get("/users")
@admin_required
def users():
    rows = admin_service.list_users_with_pet_counts()
    return render_template("admin/users.html", rows=rows)


@bp.post("/users/<int:user_id>/block")
@admin_required
def block(user_id):
    return run_action(
        user_id,
        lambda target: admin_service.block_user(current_user, target),
        "Zablokowano konto: {email}.",
    )


@bp.post("/users/<int:user_id>/unblock")
@admin_required
def unblock(user_id):
    return run_action(user_id, admin_service.unblock_user, "Odblokowano konto: {email}.")


@bp.post("/users/<int:user_id>/promote")
@admin_required
def promote(user_id):
    return run_action(
        user_id, admin_service.promote_user, "Nadano rolę administratora: {email}."
    )


@bp.post("/users/<int:user_id>/demote")
@admin_required
def demote(user_id):
    return run_action(
        user_id,
        lambda target: admin_service.demote_user(current_user, target),
        "Odebrano rolę administratora: {email}.",
    )