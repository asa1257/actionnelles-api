import os
from flask import Flask

from app.config import config_by_name
from app.extensions import db, migrate, jwt
from app.api import register_blueprints


def create_app(config_name=None):
    config_name = config_name or os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    from app import models # noqua: F401

    register_blueprints(app)

    return app