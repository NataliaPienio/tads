from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User


def normalize_email(email):
    return email.strip().lower()


def get_user_by_email(email):
    query = db.select(User).filter_by(email=normalize_email(email))
    return db.session.execute(query).scalar_one_or_none()


def create_user(email, password, city=None):
    user = User(email=normalize_email(email), city=city or None)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    return user


def authenticate(email, password):
    user = get_user_by_email(email)
    if user is not None and user.check_password(password):
        return user
    return None