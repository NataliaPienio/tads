from datetime import date

from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Length, Optional, Regexp, ValidationError

from app.constants import SPECIES_CHOICES

REQUIRED = "To pole jest wymagane."
FIELD_NAMES = (
    "name",
    "species",
    "breed",
    "birth_date",
    "chip_number",
    "allergies",
    "notes",
)
SPECIES_OPTIONS = [
    SelectChoice(value=value, label=label) for value, label in SPECIES_CHOICES
]

class PetForm(FlaskForm):
    name = StringField(
        "Imię",
        validators=[DataRequired(message=REQUIRED), Length(max=100)],
    )
    species = SelectField("Gatunek", choices=SPECIES_OPTIONS)
    breed = StringField("Rasa", validators=[Optional(), Length(max=100)])
    birth_date = DateField("Data urodzenia", validators=[Optional()])
    chip_number = StringField(
        "Numer chipa",
        validators=[
            Optional(),
            Regexp(r"^\d{9,15}$", message="Numer chipa to 9–15 cyfr."),
        ],
    )
    allergies = TextAreaField(
        "Alergie i leki", validators=[Optional(), Length(max=1000)]
    )
    notes = TextAreaField("Notatki", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Zapisz")

    def validate_birth_date(self, field):
        if field.data and field.data > date.today():
            raise ValidationError("Data urodzenia nie może być z przyszłości.")

    def to_dict(self):
        return {name: getattr(self, name).data for name in FIELD_NAMES}