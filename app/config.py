import os


def normalize_database_url(url):
    if not url:
        return url
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


class Config:
    APP_NAME = os.environ.get("APP_NAME", "PetPlanner")
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = (
        normalize_database_url(os.environ.get("DATABASE_URL"))
        or "sqlite:///petplanner.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DOG_API_KEY = os.environ.get("DOG_API_KEY")
    CAT_API_KEY = os.environ.get("CAT_API_KEY")


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    DOG_API_KEY = None
    CAT_API_KEY = None