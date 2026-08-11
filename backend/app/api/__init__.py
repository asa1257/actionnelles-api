from app.api.health import health_bp


def register_blueprints(app):
    prefix = app.config["API_PREFIX"]
    app.register_blueprint(health_bp, url_prefix=prefix)