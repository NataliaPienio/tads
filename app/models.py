from datetime import datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.constants import (
    EVENT_TYPE_LABELS,
    EXPENSE_CATEGORY_LABELS,
    REPEAT_LABELS,
    ROLE_ADMIN,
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
    is_active = db.Column(
        db.Boolean, nullable=False, default=True, server_default=db.true()
    )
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
    
    @property
    def is_admin(self):
        return self.role == ROLE_ADMIN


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
    food = db.relationship(
        "PetFood",
        back_populates="pet",
        uselist=False,
        cascade="all, delete-orphan",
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

class Breed(db.Model):
    __tablename__ = "breeds"
    __table_args__ = (
        db.UniqueConstraint("species", "external_id", name="uq_breed_species_external_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    species = db.Column(db.String(30), nullable=False, index=True)
    external_id = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(150), nullable=False, index=True)
    temperament = db.Column(db.Text)
    life_span = db.Column(db.String(50))
    weight_metric = db.Column(db.String(50))
    origin = db.Column(db.String(100))

class FoodProduct(db.Model):
    __tablename__ = "food_products"

    id = db.Column(db.Integer, primary_key=True)
    barcode = db.Column(db.String(32), nullable=False, unique=True, index=True)
    name = db.Column(db.String(200), nullable=False)
    brand = db.Column(db.String(200))
    quantity = db.Column(db.String(50))
    ingredients = db.Column(db.Text)
    fetched_at = db.Column(db.DateTime, nullable=False, default=utc_now)

class PetFood(db.Model):
    __tablename__ = "pet_foods"

    id = db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(
        db.Integer, db.ForeignKey("pets.id"), nullable=False, unique=True
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("food_products.id"), nullable=False
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    pet = db.relationship("Pet", back_populates="food")
    product = db.relationship("FoodProduct")

@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(User, int(user_id))
    if user is not None and not user.is_active:
        return None
    return user