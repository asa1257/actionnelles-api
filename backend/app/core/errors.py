from datetime import datetime, timezone

from flask import jsonify
from marshmallow import ValidationError


class AppError(Exception):
    """Erreur metier avec un code stable et un statut HTTP."""

    status_code = 400
    error_code = "APP_ERROR"

    def __init__(self, message, details=None, status_code=None, error_code=None):
        super().__init__(message)
        self.message = message
        self.details = details
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code


class ValidationAppError(AppError):
    status_code = 422
    error_code = "VALIDATION_ERROR"


class UnauthorizedError(AppError):
    status_code = 401
    error_code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = 403
    error_code = "FORBIDDEN"


class NotFoundError(AppError):
    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = 409
    error_code = "CONFLICT"


def error_response(error_code, message, details=None, status_code=400):
    payload = {
        "error": {
            "code": error_code,
            "message": message,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    }
    return jsonify(payload), status_code


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(exc):
        return error_response(exc.error_code, exc.message, exc.details, exc.status_code)

    @app.errorhandler(ValidationError)
    def handle_marshmallow_error(exc):
        return error_response(
            "VALIDATION_ERROR",
            "Les donnees fournies sont invalides.",
            exc.messages,
            422,
        )

    @app.errorhandler(404)
    def handle_not_found(_):
        return error_response("NOT_FOUND", "Ressource inexistante.", None, 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(_):
        return error_response("METHOD_NOT_ALLOWED", "Methode non autorisee.", None, 405)

    @app.errorhandler(500)
    def handle_server_error(_):
        return error_response("INTERNAL_ERROR", "Erreur serveur.", None, 500)