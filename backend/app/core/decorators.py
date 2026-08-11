from functools import wraps

from flask_jwt_extended import verify_jwt_in_request, get_jwt

from app.core.errors import ForbiddenError


def role_required(*allowed_roles):
    """Exige un JWT valide et un role parmi ceux autorises."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get("role") not in allowed_roles:
                raise ForbiddenError("Vous n'avez pas les droits pour cette action.")
            return fn(*args, **kwargs)

        return wrapper

    return decorator