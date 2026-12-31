def iso(value):
    return value.isoformat() if value is not None else None


def pet_to_dict(pet):
    return {
        "id": pet.id,
        "name": pet.name,
        "species": pet.species,
        "breed": pet.breed,
        "birth_date": iso(pet.birth_date),
        "chip_number": pet.chip_number,
        "allergies": pet.allergies,
        "notes": pet.notes,
        "created_at": iso(pet.created_at),
    }


def event_to_dict(event):
    return {
        "id": event.id,
        "pet_id": event.pet_id,
        "type": event.type,
        "title": event.title,
        "due_date": iso(event.due_date),
        "repeat": event.repeat,
        "done": event.done,
        "notes": event.notes,
    }


def weight_to_dict(weight):
    return {
        "id": weight.id,
        "pet_id": weight.pet_id,
        "measured_on": iso(weight.measured_on),
        "weight_kg": weight.weight_kg,
    }