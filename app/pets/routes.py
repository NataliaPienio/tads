from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.pets import bp
from app.pets.forms import PetForm
from app.services import breed_service, pet_service


@bp.get("/")
@login_required
def list_pets():
    pets = pet_service.list_user_pets(current_user)
    return render_template("pets/list.html", pets=pets)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = PetForm()
    if form.validate_on_submit():
        pet = pet_service.create_pet(current_user, form.to_dict())
        flash(f"Dodano zwierzaka: {pet.name}.", "success")
        return redirect(url_for("pets.detail", pet_id=pet.id))
    return render_template("pets/form.html", form=form, title="Dodaj zwierzaka")


@bp.get("/<int:pet_id>")
@login_required
def detail(pet_id):
    pet = pet_service.get_user_pet_or_404(current_user, pet_id)
    breed_info = breed_service.find_breed(pet.species, pet.breed)
    return render_template("pets/detail.html", pet=pet, breed_info=breed_info)


@bp.route("/<int:pet_id>/edit", methods=["GET", "POST"])
@login_required
def edit(pet_id):
    pet = pet_service.get_user_pet_or_404(current_user, pet_id)
    form = PetForm(obj=pet)
    if form.validate_on_submit():
        pet_service.update_pet(pet, form.to_dict())
        flash("Zapisano zmiany.", "success")
        return redirect(url_for("pets.detail", pet_id=pet.id))
    return render_template("pets/form.html", form=form, title=f"Edytuj: {pet.name}")


@bp.post("/<int:pet_id>/delete")
@login_required
def delete(pet_id):
    pet = pet_service.get_user_pet_or_404(current_user, pet_id)
    name = pet.name
    pet_service.delete_pet(pet)
    flash(f"Usunięto zwierzaka: {name}.", "info")
    return redirect(url_for("pets.list_pets"))