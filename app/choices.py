from wtforms.fields.choices import SelectChoice


def to_options(choices):
    return [SelectChoice(value=value, label=label) for value, label in choices]


def pet_options(pets):
    return [SelectChoice(value=str(pet.id), label=pet.name) for pet in pets]