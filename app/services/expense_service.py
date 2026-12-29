from decimal import ROUND_HALF_UP, Decimal

from app.extensions import db
from app.models import Expense, Pet
from app.services.pet_service import blank_to_none, commit_or_rollback


def to_grosze(amount):
    return int((Decimal(amount) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def prepare_fields(fields):
    prepared = dict(fields)
    prepared["amount_grosze"] = to_grosze(prepared.pop("amount"))
    prepared["description"] = blank_to_none(prepared.get("description"))
    return prepared


def user_expenses_query(user):
    return (
        db.select(Expense)
        .join(Pet, Expense.pet_id == Pet.id)
        .where(Pet.owner_id == user.id)
    )


def list_user_expenses(user):
    query = user_expenses_query(user).order_by(
        Expense.spent_on.desc(), Expense.id.desc()
    )
    return db.session.scalars(query).all()


def get_user_expense_or_404(user, expense_id):
    query = user_expenses_query(user).where(Expense.id == expense_id)
    return db.first_or_404(query)


def create_expense(pet, fields):
    expense = Expense(pet_id=pet.id, **prepare_fields(fields))
    db.session.add(expense)
    commit_or_rollback()
    return expense


def update_expense(expense, pet, fields):
    expense.pet_id = pet.id
    for field_name, value in prepare_fields(fields).items():
        setattr(expense, field_name, value)
    commit_or_rollback()
    return expense


def delete_expense(expense):
    db.session.delete(expense)
    commit_or_rollback()