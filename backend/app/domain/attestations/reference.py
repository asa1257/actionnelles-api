import secrets

NUMBER_PREFIX = "ATT"
SEQUENCE_LENGTH = 6
QR_TOKEN_BYTES = 24


def build_attestation_number(year: int, sequence: int) -> str:
    """Numero d'attestation au format ATT-2026-000001."""
    if sequence < 1:
        raise ValueError("Le numero de sequence doit etre positif.")
    if sequence >= 10**SEQUENCE_LENGTH:
        raise ValueError(f"Sequence saturee pour l'annee {year}.")
    return f"{NUMBER_PREFIX}-{year}-{sequence:0{SEQUENCE_LENGTH}d}"


def number_prefix_for_year(year: int) -> str:
    return f"{NUMBER_PREFIX}-{year}-"


def extract_sequence(number: str) -> int:
    return int(number.rsplit("-", 1)[1])


def generate_qr_token() -> str:
    """Jeton public de verification, imprevisible."""
    return secrets.token_urlsafe(QR_TOKEN_BYTES)