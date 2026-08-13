from app.api.health import health_bp
from app.api.auth.routes import auth_bp
from app.api.products.routes import products_bp
from app.api.simulations.routes import simulations_bp
from app.api.subscriptions.routes import subscriptions_bp
from app.api.attestations.routes import attestations_bp
from app.api.docs import build_swagger_ui_blueprint, docs_bp


def register_blueprints(app):
    prefix = app.config["API_PREFIX"]
    app.register_blueprint(health_bp, url_prefix=prefix)
    app.register_blueprint(auth_bp, url_prefix=prefix)
    app.register_blueprint(products_bp, url_prefix=prefix)
    app.register_blueprint(simulations_bp, url_prefix=prefix)
    app.register_blueprint(subscriptions_bp, url_prefix=prefix)
    app.register_blueprint(attestations_bp, url_prefix=prefix)
    app.register_blueprint(docs_bp, url_prefix=prefix)
    app.register_blueprint(build_swagger_ui_blueprint(prefix))