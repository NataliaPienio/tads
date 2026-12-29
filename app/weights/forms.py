from datetime import date
from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, SelectField, SubmitField
from wtforms.validators import DataRequired, InputRequired, NumberRange, ValidationError

REQUIRED = "To pole jest wymagane."


class WeightForm(FlaskForm):
    pet_id = SelectField("Zwierzak", choices=[])
    measured_on = DateField("Data pomiaru", validators=[DataRequired(message=REQUIRED)])
    weight_kg = DecimalField(
        "Waga (kg)",
        validators=[
            InputRequired(message=REQUIRED),
            NumberRange(
                min=Decimal("0.01"),
                max=Decimal("200"),
                message="Waga musi mieścić się w zakresie 0,01–200 kg.",
            ),
        ],
    )
    submit = SubmitField("Zapisz")

    def validate_measured_on(self, field):
        if field.data and field.data > date.today():
            raise ValidationError("Data nie może być z przyszłości.")

    def to_dict(self):
        return {"measured_on": self.measured_on.data, "weight_kg": self.weight_kg.data}