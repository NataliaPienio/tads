from app.extensions import db
from app.models import Pet, WeightLog
from app.services.pet_service import commit_or_rollback


def get_user_weight_or_404(user, weight_id):
    query = (
        db.select(WeightLog)
        .join(Pet, WeightLog.pet_id == Pet.id)
        .where(Pet.owner_id == user.id, WeightLog.id == weight_id)
    )
    return db.first_or_404(query)


def add_weight(pet, fields):
    weight = WeightLog(
        pet_id=pet.id,
        measured_on=fields["measured_on"],
        weight_kg=round(float(fields["weight_kg"]), 2),
    )
    db.session.add(weight)
    commit_or_rollback()
    return weight


def delete_weight(weight):
    db.session.delete(weight)
    commit_or_rollback()


def weight_series(pet):
    query = (
        db.select(WeightLog)
        .where(WeightLog.pet_id == pet.id)
        .order_by(WeightLog.measured_on, WeightLog.id)
    )
    logs = db.session.scalars(query).all()
    return {
        "labels": [log.measured_on.isoformat() for log in logs],
        "values": [log.weight_kg for log in logs],
    }

def list_pet_weights(pet):
    query = (
        db.select(WeightLog)
        .where(WeightLog.pet_id == pet.id)
        .order_by(WeightLog.measured_on, WeightLog.id)
    )
    return db.session.scalars(query).all()