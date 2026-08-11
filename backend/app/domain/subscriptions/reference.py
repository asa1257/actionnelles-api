REFERENCE_PREFIX = "SUB"
SEQUENCE_LENGTH = 6


def build_subscription_reference(year: int, sequence: int) -> str:
    """Reference de souscription au format SUB-2026-000001."""
    if sequence < 1:
        raise ValueError("Le numero de sequence doit etre positif.")
    if sequence >= 10**SEQUENCE_LENGTH:
        raise ValueError(
            f"Sequence saturee : plus de {10 ** SEQUENCE_LENGTH - 1} souscriptions pour {year}."
        )
    return f"{REFERENCE_PREFIX}-{year}-{sequence:0{SEQUENCE_LENGTH}d}"


def reference_prefix_for_year(year: int) -> str:
    return f"{REFERENCE_PREFIX}-{year}-"


def extract_sequence(reference: str) -> int:
    return int(reference.rsplit("-", 1)[1])