import re
from datetime import date

from app.constants import EVENT_TYPE_LABELS, REPEAT_LABELS, SPECIES_LABELS

REQUIRED = "To pole jest wymagane."
CHIP_PATTERN = re.compile(r"^\d{9,15}$")


class Validator:
    def __init__(self, data):
        self.data = data
        self.cleaned = {}
        self.errors = {}

    @staticmethod
    def is_blank(value):
        return value is None or (isinstance(value, str) and not value.strip())

    def text(self, name, required=False, max_length=255, pattern=None, pattern_message=None):
        value = self.data.get(name)
        if self.is_blank(value):
            if required:
                self.errors[name] = REQUIRED
            else:
                self.cleaned[name] = None
            return
        if not isinstance(value, str):
            self.errors[name] = "Wartość musi być tekstem."
            return
        value = value.strip()
        if len(value) > max_length:
            self.errors[name] = f"Maksymalna długość to {max_length} znaków."
        elif pattern is not None and not pattern.match(value):
            self.errors[name] = pattern_message
        else:
            self.cleaned[name] = value

    def choice(self, name, choices, required=True, default=None):
        value = self.data.get(name)
        if self.is_blank(value):
            if required:
                self.errors[name] = REQUIRED
            else:
                self.cleaned[name] = default
            return
        if isinstance(value, str) and value in choices:
            self.cleaned[name] = value
        else:
            self.errors[name] = "Niedozwolona wartość. Dozwolone: " + ", ".join(choices) + "."

    def date_field(self, name, required=False, allow_future=True):
        value = self.data.get(name)
        if self.is_blank(value):
            if required:
                self.errors[name] = REQUIRED
            else:
                self.cleaned[name] = None
            return
        try:
            parsed = date.fromisoformat(value)
        except (TypeError, ValueError):
            self.errors[name] = "Podaj datę w formacie RRRR-MM-DD."
            return
        if not allow_future and parsed > date.today():
            self.errors[name] = "Data nie może być z przyszłości."
            return
        self.cleaned[name] = parsed

    def integer(self, name):
        value = self.data.get(name)
        if value is None:
            self.errors[name] = REQUIRED
        elif isinstance(value, bool) or not isinstance(value, int):
            self.errors[name] = "Wartość musi być liczbą całkowitą."
        else:
            self.cleaned[name] = value

    def number(self, name, minimum, maximum, message):
        value = self.data.get(name)
        if value is None:
            self.errors[name] = REQUIRED
        elif (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not minimum <= value <= maximum
        ):
            self.errors[name] = message
        else:
            self.cleaned[name] = float(value)

    def result(self):
        return self.cleaned, self.errors


def validate_pet(data):
    validator = Validator(data)
    validator.text("name", required=True, max_length=100)
    validator.choice("species", SPECIES_LABELS)
    validator.text("breed", max_length=100)
    validator.date_field("birth_date", allow_future=False)
    validator.text(
        "chip_number",
        max_length=30,
        pattern=CHIP_PATTERN,
        pattern_message="Numer chipa to 9–15 cyfr.",
    )
    validator.text("allergies", max_length=1000)
    validator.text("notes", max_length=2000)
    return validator.result()


def validate_event(data):
    validator = Validator(data)
    validator.integer("pet_id")
    validator.choice("type", EVENT_TYPE_LABELS)
    validator.text("title", required=True, max_length=150)
    validator.date_field("due_date", required=True)
    validator.choice("repeat", REPEAT_LABELS, required=False, default="none")
    validator.text("notes", max_length=2000)
    return validator.result()


def validate_weight(data):
    validator = Validator(data)
    validator.date_field("measured_on", required=True, allow_future=False)
    validator.number(
        "weight_kg", 0.01, 200, "Waga musi mieścić się w zakresie 0,01–200 kg."
    )
    return validator.result()