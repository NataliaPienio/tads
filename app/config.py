import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"