from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Optional,
    ValidationError,
)

from app.services.user_service import get_user_by_email

REQUIRED = "To pole jest wymagane."


class RegistrationForm(FlaskForm):
    email = StringField(
        "Adres e-mail",
        validators=[
            DataRequired(message=REQUIRED),
            Email(message="Podaj poprawny adres e-mail."),
            Length(max=255),
        ],
    )
    city = StringField("Miasto (opcjonalnie)", validators=[Optional(), Length(max=100)])
    password = PasswordField(
        "Hasło",
        validators=[
            DataRequired(message=REQUIRED),
            Length(min=8, message="Hasło musi mieć co najmniej 8 znaków."),
        ],
    )
    confirm_password = PasswordField(
        "Powtórz hasło",
        validators=[
            DataRequired(message=REQUIRED),
            EqualTo("password", message="Hasła muszą być takie same."),
        ],
    )
    submit = SubmitField("Załóż konto")

    def validate_email(self, field):
        if get_user_by_email(field.data) is not None:
            raise ValidationError("Konto z tym adresem już istnieje.")


class LoginForm(FlaskForm):
    email = StringField("Adres e-mail", validators=[DataRequired(message=REQUIRED)])
    password = PasswordField("Hasło", validators=[DataRequired(message=REQUIRED)])
    submit = SubmitField("Zaloguj się")