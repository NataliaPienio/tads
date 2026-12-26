from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Length, Optional

from app.constants import EVENT_TYPES, REPEAT_CHOICES

REQUIRED = "To pole jest wymagane."
FIELD_NAMES = ("type", "title", "due_date", "repeat", "notes")


def to_options(choices):
    return [SelectChoice(value=value, label=label) for value, label in choices]


class EventForm(FlaskForm):
    pet_id = SelectField("Zwierzak", choices=[])
    type = SelectField("Rodzaj", choices=to_options(EVENT_TYPES))
    title = StringField(
        "Tytuł",
        validators=[DataRequired(message=REQUIRED), Length(max=150)],
    )
    due_date = DateField("Data", validators=[DataRequired(message=REQUIRED)])
    repeat = SelectField("Powtarzanie", choices=to_options(REPEAT_CHOICES))
    notes = TextAreaField("Notatki", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Zapisz")

    def to_dict(self):
        return {name: getattr(self, name).data for name in FIELD_NAMES}