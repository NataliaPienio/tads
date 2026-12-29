from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, ValidationError

from app.services.food_service import BARCODE_PATTERN, normalize_barcode

REQUIRED = "To pole jest wymagane."


class FoodForm(FlaskForm):
    barcode = StringField("Kod kreskowy karmy", validators=[DataRequired(message=REQUIRED)])
    submit = SubmitField("Wyszukaj i przypisz")

    def validate_barcode(self, field):
        if not BARCODE_PATTERN.match(normalize_barcode(field.data)):
            raise ValidationError("Kod kreskowy to 8–14 cyfr.")