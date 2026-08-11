import secrets
import string
from datetime import timedelta

QUOTE_PREFIX = "QT"
QUOTE_BODY_LENGTH = 12
QUOTE_VALIDITY_DAYS = 14

ALPHABET = string.ascii_uppercase + string.digits


def generate_quote_reference() -> str:
    """Reference de devis au format QT + 12 caracteres alphanumeriques majuscules."""
    body = "".join(secrets.choice(ALPHABET) for _ in range(QUOTE_BODY_LENGTH))
    return f"{QUOTE_PREFIX}{body}"


def compute_expiry_date(created_at):
    """Un devis est valable deux semaines apres sa creation."""
    return created_at + timedelta(days=QUOTE_VALIDITY_DAYS)