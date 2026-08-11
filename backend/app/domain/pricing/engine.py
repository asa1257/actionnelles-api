from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from app.domain.pricing.rc_tariff import get_rc_premium
from app.domain.pricing.vehicle_age import compute_vehicle_age, is_eligible


@dataclass
class VehicleData:
    first_registration_date: date
    fiscal_power: int
    category_code: str
    new_value: Decimal | None = None
    market_value: Decimal | None = None


@dataclass
class GuaranteeRule:
    code: str
    name: str
    rate: Decimal | None
    minimum_premium: Decimal | None
    max_vehicle_age: int | None


@dataclass
class GuaranteeLine:
    code: str
    name: str
    premium: Decimal
    included: bool
    reason: str | None = None


@dataclass
class PricingResult:
    total: Decimal
    vehicle_age: int
    lines: list[GuaranteeLine] = field(default_factory=list)

    def to_dict(self):
        return {
            "total": str(self.total),
            "currency": "XOF",
            "vehicleAge": self.vehicle_age,
            "lines": [
                {
                    "code": line.code,
                    "name": line.name,
                    "premium": str(line.premium),
                    "included": line.included,
                    "reason": line.reason,
                }
                for line in self.lines
            ],
        }


BASE_VALUE_GUARANTEES = {
    "DOMMAGES": "new_value",
    "TIERCE_COLLISION": "new_value",
    "TIERCE_PLAFONNEE": "new_value",
    "VOL": "market_value",
    "INCENDIE": "market_value",
}


def round_fcfa(amount: Decimal) -> Decimal:
    """Le FCFA n'a pas de subdivision : on arrondit a l'unite."""
    return amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


class PricingEngine:
    def compute(
        self,
        vehicle: VehicleData,
        guarantees: list[GuaranteeRule],
        reference_date: date | None = None,
    ) -> PricingResult:
        vehicle_age = compute_vehicle_age(vehicle.first_registration_date, reference_date)

        lines: list[GuaranteeLine] = []
        total = Decimal("0")

        for rule in guarantees:
            line = self._compute_line(vehicle, rule, vehicle_age)
            lines.append(line)
            if line.included:
                total += line.premium

        return PricingResult(total=round_fcfa(total), vehicle_age=vehicle_age, lines=lines)

    def _compute_line(
        self, vehicle: VehicleData, rule: GuaranteeRule, vehicle_age: int
    ) -> GuaranteeLine:
        if not is_eligible(vehicle_age, rule.max_vehicle_age):
            return GuaranteeLine(
                code=rule.code,
                name=rule.name,
                premium=Decimal("0"),
                included=False,
                reason=(
                    f"Vehicule de {vehicle_age} ans : limite de "
                    f"{rule.max_vehicle_age} ans depassee."
                ),
            )

        if rule.code == "RC":
            premium = get_rc_premium(vehicle.fiscal_power)
            return GuaranteeLine(
                code=rule.code, name=rule.name, premium=round_fcfa(premium), included=True
            )

        base_field = BASE_VALUE_GUARANTEES.get(rule.code)
        if base_field is None or rule.rate is None:
            return GuaranteeLine(
                code=rule.code,
                name=rule.name,
                premium=Decimal("0"),
                included=False,
                reason="Regle de calcul non definie pour cette garantie.",
            )

        base_value = getattr(vehicle, base_field)
        if base_value is None:
            return GuaranteeLine(
                code=rule.code,
                name=rule.name,
                premium=Decimal("0"),
                included=False,
                reason=f"Valeur requise manquante : {base_field}.",
            )

        premium = Decimal(base_value) * rule.rate

        if rule.minimum_premium is not None and premium < rule.minimum_premium:
            premium = rule.minimum_premium

        return GuaranteeLine(
            code=rule.code, name=rule.name, premium=round_fcfa(premium), included=True
        )