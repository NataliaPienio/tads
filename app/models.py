from datetime import datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.constants import (
    EVENT_TYPE_LABELS,
    EXPENSE_CATEGORY_LABELS,
    REPEAT_LABELS,
    SPECIES_LABELS,
)
from app.extensions import db, login_manager


def utc_now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    city = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    pets = db.relationship(
        "Pet",
        back_populates="owner",
        cascade="all, delete-orphan",
        order_by="Pet.name",
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Pet(db.Model):
    __tablename__ = "pets"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    name = db.Column(db.String(100), nullable=False)
    species = db.Column(db.String(30), nullable=False)
    breed = db.Column(db.String(100))
    birth_date = db.Column(db.Date)
    chip_number = db.Column(db.String(30))
    allergies = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    owner = db.relationship("User", back_populates="pets")
    events = db.relationship(
        "Event",
        back_populates="pet",
        cascade="all, delete-orphan",
        order_by="Event.due_date",
    )
    weight_logs = db.relationship(
        "WeightLog",
        back_populates="pet",
        cascade="all, delete-orphan",
        order_by="WeightLog.measured_on",
    )
    expenses = db.relationship(
        "Expense",
        back_populates="pet",
        cascade="all, delete-orphan",
        order_by="Expense.spent_on",
    )

    @property
    def species_label(self):
        return SPECIES_LABELS.get(self.species, self.species)

class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(
        db.Integer, db.ForeignKey("pets.id"), nullable=False, index=True
    )
    type = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    due_date = db.Column(db.Date, nullable=False, index=True)
    repeat = db.Column(db.String(20), nullable=False, default="none")
    done = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    pet = db.relationship("Pet", back_populates="events")

    @property
    def type_label(self):
        return EVENT_TYPE_LABELS.get(self.type, self.type)

    @property
    def repeat_label(self):
        return REPEAT_LABELS.get(self.repeat, self.repeat)

class WeightLog(db.Model):
    __tablename__ = "weight_logs"

    id = db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(
        db.Integer, db.ForeignKey("pets.id"), nullable=False, index=True
    )
    measured_on = db.Column(db.Date, nullable=False)
    weight_kg = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    pet = db.relationship("Pet", back_populates="weight_logs")


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(
        db.Integer, db.ForeignKey("pets.id"), nullable=False, index=True
    )
    category = db.Column(db.String(30), nullable=False)
    amount_grosze = db.Column(db.Integer, nullable=False)
    spent_on = db.Column(db.Date, nullable=False, index=True)
    description = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    pet = db.relationship("Pet", back_populates="expenses")

    @property
    def amount(self):
        return Decimal(self.amount_grosze) / 100

    @property
    def category_label(self):
        return EXPENSE_CATEGORY_LABELS.get(self.category, self.category)

    
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))