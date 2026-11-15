import os

from flask import Flask

from .config import BASE_DIR, Config
from .errors import register_error_handlers
from .extensions import db, migrate


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)
    app.json.ensure_ascii = False

    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db, directory=str(BASE_DIR / "migrations"))

    from . import models  # noqa: F401  (enregistre les modèles pour les migrations)
    from .cli import register_cli
    from .routes import api

    app.register_blueprint(api, url_prefix="/api")
    register_error_handlers(app)
    register_cli(app)
    return app
