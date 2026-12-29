from datetime import date
from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import (
    DateField,
    DecimalField,
    SelectField,
    StringField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    InputRequired,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)

from app.choices import to_options
from app.constants import EXPENSE_CATEGORIES

REQUIRED = "To pole jest wymagane."
FIELD_NAMES = ("category", "amount", "spent_on", "description")


class ExpenseForm(FlaskForm):
    pet_id = SelectField("Zwierzak", choices=[])
    category = SelectField("Kategoria", choices=to_options(EXPENSE_CATEGORIES))
    amount = DecimalField(
        "Kwota (zł)",
        validators=[
            InputRequired(message=REQUIRED),
            NumberRange(
                min=Decimal("0.01"),
                max=Decimal("1000000"),
                message="Podaj kwotę z zakresu 0,01–1 000 000 zł.",
            ),
        ],
    )
    spent_on = DateField("Data wydatku", validators=[DataRequired(message=REQUIRED)])
    description = StringField(
        "Opis (opcjonalnie)", validators=[Optional(), Length(max=200)]
    )
    submit = SubmitField("Zapisz")

    def validate_spent_on(self, field):
        if field.data and field.data > date.today():
            raise ValidationError("Data nie może być z przyszłości.")

    def to_dict(self):
        return {name: getattr(self, name).data for name in FIELD_NAMES}