import os
from flask import Flask

from app.config import config_by_name
from app.extensions import db, migrate, jwt
from app.api import register_blueprints
from app.core.errors import register_error_handlers
from app.cli import register_cli

def create_app(config_name=None):
    config_name = config_name or os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    from app import models  # noqa: F401

    register_blueprints(app)
    register_error_handlers(app)
    register_cli(app)

    @app.cli.command("seed")
    def seed_command():
        """Insere les donnees de reference (categories, garanties, produits)."""
        from app.seeds import run_seeds

        result = run_seeds()
        for key, count in result.items():
            print(f"{key}: {count} cree(s)")

    return app