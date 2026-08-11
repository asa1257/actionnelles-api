from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.schemas.auth import RegisterSchema, LoginSchema, UserPublicSchema
from app.services import auth_service

auth_bp = Blueprint("auth", __name__)

register_schema = RegisterSchema()
login_schema = LoginSchema()
user_schema = UserPublicSchema()


@auth_bp.post("/auth/register")
def register():
    data = register_schema.load(request.get_json() or {})
    user, tokens = auth_service.register_user(data)
    return jsonify({"user": user_schema.dump(user), **tokens}), 201


@auth_bp.post("/auth/login")
def login():
    data = login_schema.load(request.get_json() or {})
    user, tokens = auth_service.authenticate_user(data)
    return jsonify({"user": user_schema.dump(user), **tokens}), 200


@auth_bp.post("/auth/refresh")
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    return jsonify(auth_service.refresh_access_token(user_id)), 200


@auth_bp.get("/auth/me")
@jwt_required()
def me():
    from app.models import User

    user = User.query.get(get_jwt_identity())
    return jsonify({"user": user_schema.dump(user)}), 200