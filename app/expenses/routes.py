from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.choices import pet_options
from app.expenses import bp
from app.expenses.forms import ExpenseForm
from app.services import expense_service, pet_service, stats_service


@bp.get("/")
@login_required
def list_expenses():
    expenses = expense_service.list_user_expenses(current_user)
    summary = stats_service.expense_summary(current_user)
    return render_template("expenses/list.html", expenses=expenses, summary=summary)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    pets = pet_service.list_user_pets(current_user)
    if not pets:
        flash("Najpierw dodaj zwierzaka, aby zapisać wydatek.", "warning")
        return redirect(url_for("pets.create"))

    form = ExpenseForm(pet_id=request.args.get("pet_id"))
    form.pet_id.choices = pet_options(pets)
    if form.validate_on_submit():
        pet = pet_service.get_user_pet_or_404(current_user, int(form.pet_id.data))
        expense_service.create_expense(pet, form.to_dict())
        flash("Dodano wydatek.", "success")
        return redirect(url_for("expenses.list_expenses"))
    return render_template("expenses/form.html", form=form, title="Dodaj wydatek")


@bp.route("/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit(expense_id):
    expense = expense_service.get_user_expense_or_404(current_user, expense_id)
    pets = pet_service.list_user_pets(current_user)
    form = ExpenseForm(obj=expense)
    form.pet_id.choices = pet_options(pets)
    if form.validate_on_submit():
        pet = pet_service.get_user_pet_or_404(current_user, int(form.pet_id.data))
        expense_service.update_expense(expense, pet, form.to_dict())
        flash("Zapisano zmiany.", "success")
        return redirect(url_for("expenses.list_expenses"))
    return render_template("expenses/form.html", form=form, title="Edytuj wydatek")


@bp.post("/<int:expense_id>/delete")
@login_required
def delete(expense_id):
    expense = expense_service.get_user_expense_or_404(current_user, expense_id)
    expense_service.delete_expense(expense)
    flash("Usunięto wydatek.", "info")
    return redirect(url_for("expenses.list_expenses"))