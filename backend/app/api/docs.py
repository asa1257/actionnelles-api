from flask import Blueprint, current_app, jsonify
from flask_swagger_ui import get_swaggerui_blueprint

SPEC_ROUTE = "/openapi.json"
UI_ROUTE = "/docs"

docs_bp = Blueprint("docs", __name__)


@docs_bp.get(SPEC_ROUTE)
def openapi_spec():
    from app.openapi import build_spec

    return jsonify(build_spec(current_app).to_dict()), 200


def build_swagger_ui_blueprint(api_prefix: str):
    return get_swaggerui_blueprint(
        UI_ROUTE,
        f"{api_prefix}{SPEC_ROUTE}",
        config={"app_name": "Action'Elles API", "docExpansion": "list"},
    )