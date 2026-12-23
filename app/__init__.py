from flask import Flask

from app.config import Config
from app.errors import register_error_handlers
from app.extensions import db, migrate
from app.filters import register_filters


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from app import models

    from app.main import bp as main_bp

    app.register_blueprint(main_bp)

    register_error_handlers(app)
    register_filters(app)

    return app