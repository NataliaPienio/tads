from flask import Flask

from app.config import Config
from app.errors import register_error_handlers
from app.extensions import csrf, db, login_manager, migrate
from app.filters import register_filters


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models

    from app.auth import bp as auth_bp
    from app.events import bp as events_bp
    from app.main import bp as main_bp
    from app.pets import bp as pets_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(pets_bp)
    app.register_blueprint(events_bp)

    register_error_handlers(app)
    register_filters(app)

    @app.context_processor
    def inject_app_name():
        return {"app_name": app.config["APP_NAME"]}

    return app