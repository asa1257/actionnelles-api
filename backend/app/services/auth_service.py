from flask_jwt_extended import create_access_token, create_refresh_token

from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import hash_password, verify_password
from app.extensions import db
from app.models import User, UserRole


def _build_tokens(user):
    identity = str(user.id)
    additional_claims = {"role": user.role}
    return {
        "accessToken": create_access_token(
            identity=identity, additional_claims=additional_claims
        ),
        "refreshToken": create_refresh_token(
            identity=identity, additional_claims=additional_claims
        ),
    }


def register_user(data):
    email = data["email"].strip().lower()

    if User.query.filter_by(email=email).first():
        raise ConflictError("Un compte existe deja avec cette adresse email.")

    user = User(
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
        email=email,
        phone=data.get("phone"),
        password_hash=hash_password(data["password"]),
        role=UserRole.AMAZONE.value,
    )

    db.session.add(user)
    db.session.commit()

    return user, _build_tokens(user)


def authenticate_user(data):
    email = data["email"].strip().lower()
    user = User.query.filter_by(email=email).first()

    if user is None or not verify_password(user.password_hash, data["password"]):
        raise UnauthorizedError("Email ou mot de passe incorrect.")

    if not user.is_active:
        raise UnauthorizedError("Ce compte est desactive.")

    return user, _build_tokens(user)


def refresh_access_token(user_id):
    user = db.session.get(User, user_id)

    if user is None or not user.is_active:
        raise UnauthorizedError("Compte invalide ou desactive.")

    from flask_jwt_extended import create_access_token

    return {
        "accessToken": create_access_token(
            identity=str(user.id), additional_claims={"role": user.role}
        )
    }