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
    """Inscrire une amazone
    ---
    post:
      tags: [Authentification]
      requestBody:
        required: true
        content:
          application/json:
            schema: RegisterSchema
      responses:
        201:
          description: Compte cree, jetons emis
          content:
            application/json:
              schema:
                type: object
                properties:
                  user: {$ref: '#/components/schemas/UserPublic'}
                  accessToken: {type: string}
                  refreshToken: {type: string}
        409:
          description: Cette adresse est deja utilisee
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
        422:
          description: Donnees invalides ou mot de passe trop faible
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
    """
    data = register_schema.load(request.get_json() or {})
    user, tokens = auth_service.register_user(data)
    return jsonify({"user": user_schema.dump(user), **tokens}), 201


@auth_bp.post("/auth/login")
def login():
    """Se connecter
    ---
    post:
      tags: [Authentification]
      requestBody:
        required: true
        content:
          application/json:
            schema: LoginSchema
      responses:
        200:
          description: Connexion reussie
          content:
            application/json:
              schema:
                type: object
                properties:
                  user: {$ref: '#/components/schemas/UserPublic'}
                  accessToken: {type: string}
                  refreshToken: {type: string}
        401:
          description: Identifiants incorrects
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
    """
    data = login_schema.load(request.get_json() or {})
    user, tokens = auth_service.authenticate_user(data)
    return jsonify({"user": user_schema.dump(user), **tokens}), 200


@auth_bp.post("/auth/refresh")
@jwt_required(refresh=True)
def refresh():
    """Renouveler l'access token
    ---
    post:
      tags: [Authentification]
      security:
        - bearerAuth: []
      description: >
        Attend le **refreshToken** dans l'en-tete Authorization, pas l'accessToken.
        Valable 30 jours.
      responses:
        200:
          description: Nouvel access token
          content:
            application/json:
              schema:
                type: object
                properties:
                  accessToken: {type: string}
        401:
          description: Jeton de rafraichissement absent, invalide ou expire
    """
    user_id = get_jwt_identity()
    return jsonify(auth_service.refresh_access_token(user_id)), 200


@auth_bp.get("/auth/me")
@jwt_required()
def me():
    """Consulter son propre profil
    ---
    get:
      tags: [Authentification]
      security:
        - bearerAuth: []
      responses:
        200:
          description: Profil de l'utilisatrice connectee
          content:
            application/json:
              schema:
                type: object
                properties:
                  user: {$ref: '#/components/schemas/UserPublic'}
        401:
          description: Jeton absent ou expire
    """
    from app.extensions import db
    from app.models import User

    user = db.session.get(User, get_jwt_identity())
    
    return jsonify({"user": user_schema.dump(user)}), 200