from flask import (
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required
from wtforms.fields.choices import SelectChoice

from app.events import bp
from app.events.forms import EventForm
from app.services import event_service, ics_service, pet_service


def pet_options(pets):
    return [SelectChoice(value=str(pet.id), label=pet.name) for pet in pets]


@bp.get("/")
@login_required
def list_events():
    events = event_service.list_user_events(current_user)
    groups = event_service.group_events(events)
    return render_template("events/list.html", groups=groups, has_events=bool(events))


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    pets = pet_service.list_user_pets(current_user)
    if not pets:
        flash("Najpierw dodaj zwierzaka, aby zaplanować wydarzenie.", "warning")
        return redirect(url_for("pets.create"))

    form = EventForm(pet_id=request.args.get("pet_id"))
    form.pet_id.choices = pet_options(pets)
    if form.validate_on_submit():
        pet = pet_service.get_user_pet_or_404(current_user, int(form.pet_id.data))
        event_service.create_event(pet, form.to_dict())
        flash("Dodano wydarzenie.", "success")
        return redirect(url_for("events.list_events"))
    return render_template("events/form.html", form=form, title="Dodaj wydarzenie")


@bp.route("/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit(event_id):
    event = event_service.get_user_event_or_404(current_user, event_id)
    pets = pet_service.list_user_pets(current_user)
    form = EventForm(obj=event)
    form.pet_id.choices = pet_options(pets)
    if form.validate_on_submit():
        pet = pet_service.get_user_pet_or_404(current_user, int(form.pet_id.data))
        event_service.update_event(event, pet, form.to_dict())
        flash("Zapisano zmiany.", "success")
        return redirect(url_for("events.list_events"))
    return render_template("events/form.html", form=form, title="Edytuj wydarzenie")


@bp.post("/<int:event_id>/done")
@login_required
def complete(event_id):
    event = event_service.get_user_event_or_404(current_user, event_id)
    next_event = event_service.mark_done(event)
    if next_event is None:
        flash("Oznaczono jako zrobione.", "success")
    else:
        flash(
            f"Zrobione. Kolejny termin: {next_event.due_date.strftime('%d.%m.%Y')}.",
            "success",
        )
    return redirect(url_for("events.list_events"))


@bp.post("/<int:event_id>/delete")
@login_required
def delete(event_id):
    event = event_service.get_user_event_or_404(current_user, event_id)
    event_service.delete_event(event)
    flash("Usunięto wydarzenie.", "info")
    return redirect(url_for("events.list_events"))


@bp.get("/export.ics")
@login_required
def export_ics():
    events = [
        event
        for event in event_service.list_user_events(current_user)
        if not event.done
    ]
    content = ics_service.build_ics(events, current_app.config["APP_NAME"])
    return Response(
        content,
        mimetype="text/calendar",
        headers={"Content-Disposition": "attachment; filename=petplanner.ics"},
    )