from datetime import date
from decimal import Decimal

from app.core.errors import NotFoundError, ForbiddenError, ValidationAppError
from app.domain.pricing.engine import PricingEngine, VehicleData, GuaranteeRule
from app.domain.pricing.reference import generate_quote_reference, compute_expiry_date
from app.extensions import db
from app.models import Product, Simulation, SimulationStatus, User, UserRole, utcnow


def _to_guarantee_rules(product: Product) -> list[GuaranteeRule]:
    """Traduit les garanties stockees en base en regles pour le moteur."""
    return [
        GuaranteeRule(
            code=g.code,
            name=g.name,
            rate=Decimal(g.rate) if g.rate is not None else None,
            minimum_premium=(
                Decimal(g.minimum_premium) if g.minimum_premium is not None else None
            ),
            max_vehicle_age=g.max_vehicle_age,
        )
        for g in product.guarantees
    ]


def list_products():
    return Product.query.filter_by(active=True).order_by(Product.name).all()


def create_simulation(user_id: str, data: dict):
    product = Product.query.filter_by(id=data["productId"], active=True).first()
    if product is None:
        raise NotFoundError("Produit introuvable ou inactif.")

    vehicle_input = data["vehicle"]

    if vehicle_input["firstRegistrationDate"] > date.today():
        raise ValidationAppError(
            "Les donnees fournies sont invalides.",
            {"firstRegistrationDate": "La date ne peut pas etre future."},
        )

    vehicle = VehicleData(
        first_registration_date=vehicle_input["firstRegistrationDate"],
        fiscal_power=vehicle_input["fiscalPower"],
        category_code=vehicle_input["categoryCode"],
        new_value=vehicle_input.get("newValue"),
        market_value=vehicle_input.get("marketValue"),
    )

    rules = _to_guarantee_rules(product)
    result = PricingEngine().compute(vehicle, rules)

    created_at = utcnow()

    simulation = Simulation(
        user_id=user_id,
        product_id=product.id,
        quote_reference=generate_quote_reference(),
        first_registration_date=vehicle.first_registration_date,
        registration_number=vehicle_input["registrationNumber"],
        fiscal_power=vehicle.fiscal_power,
        category_code=vehicle.category_code,
        new_value=vehicle.new_value,
        market_value=vehicle.market_value,
        calculated_price=result.total,
        price_breakdown=result.to_dict(),
        status=SimulationStatus.VALID.value,
        created_at=created_at,
        expires_at=compute_expiry_date(created_at),
    )

    db.session.add(simulation)
    db.session.commit()

    return simulation


def get_simulation(user_id: str, simulation_id: str):
    simulation = db.session.get(Simulation, simulation_id)
    if simulation is None:
        raise NotFoundError("Simulation introuvable.")

    user = db.session.get(User, user_id)
    is_admin = user is not None and user.role == UserRole.ADMIN.value

    if simulation.user_id != user_id and not is_admin:
        raise ForbiddenError("Vous n'avez pas acces a cette simulation.")

    return simulation


def list_simulations(user_id: str, page: int = 1, per_page: int = 20):
    user = db.session.get(User, user_id)
    query = Simulation.query

    if user is None or user.role != UserRole.ADMIN.value:
        query = query.filter_by(user_id=user_id)

    return query.order_by(Simulation.created_at.desc()).paginate(
        page=page, per_page=min(per_page, 100), error_out=False
    )