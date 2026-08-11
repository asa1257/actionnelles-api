from datetime import date
from decimal import Decimal

import pytest

from app.domain.pricing.engine import (
    PricingEngine,
    VehicleData,
    GuaranteeRule,
)
from app.domain.pricing.vehicle_age import compute_vehicle_age

REFERENCE = date(2026, 8, 11)


def rule(code, name, rate=None, minimum=None, max_age=None):
    return GuaranteeRule(
        code=code,
        name=name,
        rate=Decimal(rate) if rate else None,
        minimum_premium=Decimal(minimum) if minimum else None,
        max_vehicle_age=max_age,
    )


RC = rule("RC", "Responsabilite Civile")
DOMMAGES = rule("DOMMAGES", "Dommages", rate="0.0260", max_age=5)
TIERCE_COLLISION = rule("TIERCE_COLLISION", "Tierce Collision", rate="0.0165", max_age=8)
TIERCE_PLAFONNEE = rule(
    "TIERCE_PLAFONNEE", "Tierce Plafonnee", rate="0.0420", minimum="100000", max_age=10
)
VOL = rule("VOL", "Vol", rate="0.0014")
INCENDIE = rule("INCENDIE", "Incendie", rate="0.0015")


# --- Age du vehicule ---

@pytest.mark.parametrize(
    "registration,expected",
    [
        (date(2026, 8, 11), 0),
        (date(2025, 8, 11), 1),
        (date(2025, 8, 12), 0),
        (date(2021, 8, 11), 5),
        (date(2021, 8, 12), 4),
    ],
)
def test_age_vehicule(registration, expected):
    assert compute_vehicle_age(registration, REFERENCE) == expected


def test_age_refuse_date_du_lendemain():
    with pytest.raises(ValueError):
        compute_vehicle_age(date(2026, 8, 12), REFERENCE)


def test_age_refuse_date_future():
    with pytest.raises(ValueError):
        compute_vehicle_age(date(2027, 1, 1), REFERENCE)


# --- Garanties individuelles ---

def test_dommages_260_pourcent():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 5, 15),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("15000000"),
    )
    result = engine.compute(vehicle, [DOMMAGES], REFERENCE)
    assert result.total == Decimal("390000")


def test_dommages_exclu_au_dela_de_5_ans():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2019, 1, 1),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("15000000"),
    )
    result = engine.compute(vehicle, [DOMMAGES], REFERENCE)
    assert result.total == Decimal("0")
    assert result.lines[0].included is False
    assert "limite" in result.lines[0].reason


def test_tierce_plafonnee_applique_le_minimum():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 1, 1),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("1000000"),
    )
    result = engine.compute(vehicle, [TIERCE_PLAFONNEE], REFERENCE)
    assert result.total == Decimal("100000")


def test_tierce_plafonnee_sans_minimum():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 1, 1),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("10000000"),
    )
    result = engine.compute(vehicle, [TIERCE_PLAFONNEE], REFERENCE)
    assert result.total == Decimal("420000")


def test_vol_sur_valeur_venale():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 1, 1),
        fiscal_power=6,
        category_code="201",
        market_value=Decimal("12000000"),
    )
    result = engine.compute(vehicle, [VOL], REFERENCE)
    assert result.total == Decimal("16800")


def test_garantie_exclue_si_valeur_manquante():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 1, 1),
        fiscal_power=6,
        category_code="201",
    )
    result = engine.compute(vehicle, [DOMMAGES], REFERENCE)
    assert result.lines[0].included is False
    assert "manquante" in result.lines[0].reason


# --- Produit complet ---

def test_produit_papillon():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 5, 15),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("15000000"),
        market_value=Decimal("12000000"),
    )
    result = engine.compute(vehicle, [RC, DOMMAGES, VOL], REFERENCE)

    assert result.total == Decimal("45181") + Decimal("390000") + Decimal("16800")
    assert result.total == Decimal("451981")
    assert all(line.included for line in result.lines)

def test_tierce_collision_165_pourcent():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 1, 1),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("10000000"),
    )
    result = engine.compute(vehicle, [TIERCE_COLLISION], REFERENCE)
    assert result.total == Decimal("165000")


def test_tierce_collision_exclue_au_dela_de_8_ans():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2017, 1, 1),
        fiscal_power=6,
        category_code="201",
        new_value=Decimal("10000000"),
    )
    result = engine.compute(vehicle, [TIERCE_COLLISION], REFERENCE)
    assert result.total == Decimal("0")
    assert result.lines[0].included is False


def test_incendie_sur_valeur_venale():
    engine = PricingEngine()
    vehicle = VehicleData(
        first_registration_date=date(2024, 1, 1),
        fiscal_power=6,
        category_code="201",
        market_value=Decimal("12000000"),
    )
    result = engine.compute(vehicle, [INCENDIE], REFERENCE)
    assert result.total == Decimal("18000")