from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.food import bp
from app.food.forms import FoodForm
from app.services import food_service, pet_service
from app.services.http_client import ExternalServiceError


@bp.route("/pet/<int:pet_id>", methods=["GET", "POST"])
@login_required
def assign(pet_id):
    pet = pet_service.get_user_pet_or_404(current_user, pet_id)
    form = FoodForm()
    if form.validate_on_submit():
        barcode = food_service.normalize_barcode(form.barcode.data)
        try:
            product = food_service.get_or_fetch_product(barcode)
        except ExternalServiceError:
            flash(
                "Nie udało się połączyć z bazą Open Pet Food Facts. Spróbuj ponownie później.",
                "danger",
            )
        else:
            if product is None:
                flash("Nie znaleziono karmy o tym kodzie kreskowym.", "warning")
            else:
                food_service.assign_food(pet, product)
                flash(f"Przypisano karmę: {product.name}.", "success")
                return redirect(url_for("pets.detail", pet_id=pet.id))
    return render_template("food/form.html", form=form, pet=pet)


@bp.post("/pet/<int:pet_id>/remove")
@login_required
def remove(pet_id):
    pet = pet_service.get_user_pet_or_404(current_user, pet_id)
    food_service.remove_food(pet)
    flash("Usunięto przypisaną karmę.", "info")
    return redirect(url_for("pets.detail", pet_id=pet.id))