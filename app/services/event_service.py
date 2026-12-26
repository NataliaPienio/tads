import calendar
from datetime import date, timedelta

from app.constants import REPEAT_MONTHS
from app.extensions import db
from app.models import Event, Pet
from app.services.pet_service import blank_to_none, commit_or_rollback


def add_months(start, months):
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def clean_fields(fields):
    cleaned = dict(fields)
    cleaned["title"] = cleaned["title"].strip()
    cleaned["notes"] = blank_to_none(cleaned.get("notes"))
    return cleaned


def user_events_query(user):
    return db.select(Event).join(Pet).filter(Pet.owner_id == user.id)


def list_user_events(user):
    query = user_events_query(user).order_by(Event.due_date, Event.id)
    return db.session.scalars(query).all()


def get_user_event_or_404(user, event_id):
    query = user_events_query(user).filter(Event.id == event_id)
    return db.first_or_404(query)


def create_event(pet, fields):
    event = Event(pet_id=pet.id, **clean_fields(fields))
    db.session.add(event)
    commit_or_rollback()
    return event


def update_event(event, pet, fields):
    event.pet_id = pet.id
    for field_name, value in clean_fields(fields).items():
        setattr(event, field_name, value)
    commit_or_rollback()
    return event


def delete_event(event):
    db.session.delete(event)
    commit_or_rollback()


def next_occurrence(due_date, months, today):
    step = 1
    candidate = add_months(due_date, months * step)
    while candidate <= today:
        step += 1
        candidate = add_months(due_date, months * step)
    return candidate


def mark_done(event, today=None):
    if event.done:
        return None
    today = today or date.today()
    event.done = True
    next_event = None
    months = REPEAT_MONTHS.get(event.repeat, 0)
    if months:
        next_event = Event(
            pet_id=event.pet_id,
            type=event.type,
            title=event.title,
            due_date=next_occurrence(event.due_date, months, today),
            repeat=event.repeat,
            notes=event.notes,
        )
        db.session.add(next_event)
    commit_or_rollback()
    return next_event


def group_events(events, today=None, soon_days=14):
    today = today or date.today()
    horizon = today + timedelta(days=soon_days)
    groups = {"overdue": [], "upcoming": [], "later": [], "done": []}
    for event in events:
        if event.done:
            groups["done"].append(event)
        elif event.due_date < today:
            groups["overdue"].append(event)
        elif event.due_date <= horizon:
            groups["upcoming"].append(event)
        else:
            groups["later"].append(event)
    groups["done"].reverse()
    return groups


def get_reminders(user, today=None, soon_days=14):
    today = today or date.today()
    horizon = today + timedelta(days=soon_days)
    query = (
        user_events_query(user)
        .filter(Event.done.is_(False), Event.due_date <= horizon)
        .order_by(Event.due_date, Event.id)
    )
    events = db.session.scalars(query).all()
    return group_events(events, today, soon_days)