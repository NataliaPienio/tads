from collections import defaultdict
from datetime import date, datetime, time

from sqlalchemy import func

from app.constants import ROLE_ADMIN, ROLE_USER, SPECIES_LABELS
from app.extensions import db
from app.models import Event, Expense, Pet, User
from app.services.event_service import add_months
from app.services.pet_service import commit_or_rollback
from app.services.stats_service import month_key
from app.services.user_service import create_user, get_user_by_email


class AdminActionError(Exception):
    pass


def get_user_or_404(user_id):
    return db.get_or_404(User, user_id)


def list_users_with_pet_counts():
    pet_count = func.count(Pet.id)
    query = (
        db.select(User, pet_count)
        .outerjoin(Pet, Pet.owner_id == User.id)
        .group_by(User.id)
        .order_by(User.created_at)
    )
    return db.session.execute(query).all()


def block_user(actor, target):
    if target.id == actor.id:
        raise AdminActionError("Nie możesz zablokować własnego konta.")
    target.is_active = False
    commit_or_rollback()


def unblock_user(target):
    target.is_active = True
    commit_or_rollback()


def promote_user(target):
    target.role = ROLE_ADMIN
    commit_or_rollback()


def demote_user(actor, target):
    if target.id == actor.id:
        raise AdminActionError("Nie możesz odebrać sobie roli administratora.")
    target.role = ROLE_USER
    commit_or_rollback()


def ensure_admin(email, password):
    if "@" not in email or len(email.strip()) < 3:
        raise AdminActionError("Podaj poprawny adres e-mail.")
    if len(password) < 8:
        raise AdminActionError("Hasło musi mieć co najmniej 8 znaków.")
    user = get_user_by_email(email)
    created = user is None
    if created:
        user = create_user(email, password)
    user.role = ROLE_ADMIN
    user.is_active = True
    commit_or_rollback()
    return user, created


def overview(today=None):
    today = today or date.today()
    users = db.select(func.count()).select_from(User)
    events = db.select(func.count()).select_from(Event).where(Event.done.is_(False))
    total_users = db.session.scalar(users)
    active_users = db.session.scalar(users.where(User.is_active.is_(True)))
    expenses_total = db.session.scalar(
        db.select(func.coalesce(func.sum(Expense.amount_grosze), 0))
    )
    return {
        "users": total_users,
        "active_users": active_users,
        "blocked_users": total_users - active_users,
        "admins": db.session.scalar(users.where(User.role == ROLE_ADMIN)),
        "pets": db.session.scalar(db.select(func.count()).select_from(Pet)),
        "open_events": db.session.scalar(events),
        "overdue_events": db.session.scalar(events.where(Event.due_date < today)),
        "expenses_total_grosze": expenses_total,
    }


def pets_by_species():
    count = func.count(Pet.id)
    query = db.select(Pet.species, count).group_by(Pet.species).order_by(count.desc())
    rows = db.session.execute(query).all()
    return {
        "labels": [SPECIES_LABELS.get(species, species) for species, _ in rows],
        "values": [total for _, total in rows],
    }


def signups_by_month(months=12, today=None):
    today = today or date.today()
    first_month = add_months(today.replace(day=1), -(months - 1))
    query = db.select(User.created_at).where(
        User.created_at >= datetime.combine(first_month, time.min)
    )
    totals = defaultdict(int)
    for (created_at,) in db.session.execute(query):
        totals[month_key(created_at)] += 1
    keys = [month_key(add_months(first_month, offset)) for offset in range(months)]
    return {"labels": keys, "values": [totals[key] for key in keys]}