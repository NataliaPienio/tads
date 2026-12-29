from collections import defaultdict
from datetime import date

from sqlalchemy import func

from app.constants import EXPENSE_CATEGORY_LABELS
from app.extensions import db
from app.models import Expense, Pet
from app.services.event_service import add_months


def month_key(day):
    return f"{day.year}-{day.month:02d}"


def expenses_by_category(user):
    total = func.sum(Expense.amount_grosze)
    query = (
        db.select(Expense.category, total)
        .join(Pet, Expense.pet_id == Pet.id)
        .where(Pet.owner_id == user.id)
        .group_by(Expense.category)
        .order_by(total.desc())
    )
    rows = db.session.execute(query).all()
    return {
        "labels": [EXPENSE_CATEGORY_LABELS.get(category, category) for category, _ in rows],
        "values": [amount / 100 for _, amount in rows],
    }


def expenses_by_month(user, months=12, today=None):
    today = today or date.today()
    first_month = add_months(today.replace(day=1), -(months - 1))
    query = (
        db.select(Expense.spent_on, Expense.amount_grosze)
        .join(Pet, Expense.pet_id == Pet.id)
        .where(Pet.owner_id == user.id, Expense.spent_on >= first_month)
    )
    totals = defaultdict(int)
    for spent_on, amount in db.session.execute(query):
        totals[month_key(spent_on)] += amount
    keys = [month_key(add_months(first_month, offset)) for offset in range(months)]
    return {"labels": keys, "values": [totals[key] / 100 for key in keys]}


def expense_summary(user, today=None):
    today = today or date.today()
    base = (
        db.select(func.coalesce(func.sum(Expense.amount_grosze), 0))
        .select_from(Expense)
        .join(Pet, Expense.pet_id == Pet.id)
        .where(Pet.owner_id == user.id)
    )
    total = db.session.scalar(base)
    this_month = db.session.scalar(base.where(Expense.spent_on >= today.replace(day=1)))
    return {"total_grosze": total, "month_grosze": this_month}