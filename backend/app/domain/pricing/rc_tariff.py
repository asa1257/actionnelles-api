from decimal import Decimal

RC_TARIFF_BRACKETS = [
    (2, 2, Decimal("37601")),
    (3, 6, Decimal("45181")),
    (7, 10, Decimal("51078")),
    (11, 14, Decimal("65677")),
    (15, 23, Decimal("86456")),
    (24, None, Decimal("104143")),
]


def get_rc_premium(fiscal_power: int) -> Decimal:
    """Retourne la prime RC annuelle en FCFA pour une puissance fiscale donnee."""
    if fiscal_power < 2:
        raise ValueError("La puissance fiscale doit etre au minimum de 2 CV.")

    for minimum, maximum, premium in RC_TARIFF_BRACKETS:
        if maximum is None:
            if fiscal_power >= minimum:
                return premium
        elif minimum <= fiscal_power <= maximum:
            return premium

    raise ValueError(f"Aucune tranche RC trouvee pour {fiscal_power} CV.")