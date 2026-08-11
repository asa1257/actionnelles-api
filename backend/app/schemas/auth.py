import re

from marshmallow import Schema, fields, validate, ValidationError

PASSWORD_MIN_LENGTH = 8


def validate_password_strength(value):
    if len(value) < PASSWORD_MIN_LENGTH:
        raise ValidationError(
            f"Le mot de passe doit contenir au moins {PASSWORD_MIN_LENGTH} caracteres."
        )
    if not re.search(r"[A-Za-z]", value):
        raise ValidationError("Le mot de passe doit contenir au moins une lettre.")
    if not re.search(r"\d", value):
        raise ValidationError("Le mot de passe doit contenir au moins un chiffre.")


class RegisterSchema(Schema):
    first_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    last_name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    email = fields.Email(required=True)
    phone = fields.Str(required=False, load_default=None, allow_none=True)
    password = fields.Str(required=True, validate=validate_password_strength, load_only=True)


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)


class UserPublicSchema(Schema):
    id = fields.Str()
    first_name = fields.Str()
    last_name = fields.Str()
    email = fields.Str()
    phone = fields.Str(allow_none=True)
    role = fields.Str()
    is_active = fields.Bool()
    created_at = fields.DateTime()