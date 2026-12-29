from flask import flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.choices import pet_options
from app.services import pet_service, weight_service
from app.weights import bp
from app.weights.forms import WeightForm


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    pets = pet_service.list_user_pets(current_user)
    if not pets:
        flash("Najpierw dodaj zwierzaka, aby zapisać jego wagę.", "warning")
        return redirect(url_for("pets.create"))

    form = WeightForm(pet_id=request.args.get("pet_id"))
    form.pet_id.choices = pet_options(pets)
    if form.validate_on_submit():
        pet = pet_service.get_user_pet_or_404(current_user, int(form.pet_id.data))
        weight_service.add_weight(pet, form.to_dict())
        flash("Dodano pomiar wagi.", "success")
        return redirect(url_for("pets.detail", pet_id=pet.id))
    return render_template("weights/form.html", form=form, title="Dodaj pomiar wagi")


@bp.post("/<int:weight_id>/delete")
@login_required
def delete(weight_id):
    weight = weight_service.get_user_weight_or_404(current_user, weight_id)
    pet_id = weight.pet_id
    weight_service.delete_weight(weight)
    flash("Usunięto pomiar wagi.", "info")
    return redirect(url_for("pets.detail", pet_id=pet_id))


@bp.get("/pet/<int:pet_id>/data")
@login_required
def data(pet_id):
    pet = pet_service.get_user_pet_or_404(current_user, pet_id)
    return jsonify(weight_service.weight_series(pet))