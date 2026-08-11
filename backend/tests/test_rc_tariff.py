from decimal import Decimal

import pytest

from app.domain.pricing.rc_tariff import get_rc_premium


@pytest.mark.parametrize(
    "fiscal_power,expected",
    [
        (2, "37601"),
        (3, "45181"),
        (6, "45181"),
        (7, "51078"),
        (10, "51078"),
        (11, "65677"),
        (14, "65677"),
        (15, "86456"),
        (23, "86456"),
        (24, "104143"),
        (25, "104143"),
        (40, "104143"),
    ],
)
def test_rc_premium_par_tranche(fiscal_power, expected):
    assert get_rc_premium(fiscal_power) == Decimal(expected)


def test_rc_refuse_puissance_invalide():
    with pytest.raises(ValueError):
        get_rc_premium(1)