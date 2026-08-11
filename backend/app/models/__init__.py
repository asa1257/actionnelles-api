from app.models.base import UUIDMixin, TimestampMixin, UUID_TYPE, generate_uuid, utcnow
from app.models.user import User, UserRole
from app.models.product import Product, Guarantee, VehicleCategory, product_guarantees
from app.models.simulation import Simulation, SimulationStatus
from app.models.subscription import (
    Subscription,
    SubscriptionStatus,
    Vehicle,
    InsuredPerson,
)
from app.models.attestation import Attestation