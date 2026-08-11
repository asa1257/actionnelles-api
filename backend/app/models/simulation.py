import enum

from app.extensions import db
from app.models.base import UUIDMixin, TimestampMixin, UUID_TYPE


class SimulationStatus(str, enum.Enum):
    VALID = "VALID"
    EXPIRED = "EXPIRED"
    CONVERTED = "CONVERTED"


class Simulation(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "simulations"

    user_id = db.Column(UUID_TYPE, db.ForeignKey("users.id"), nullable=False, index=True)
    product_id = db.Column(UUID_TYPE, db.ForeignKey("products.id"), nullable=False)

    quote_reference = db.Column(db.String(14), unique=True, nullable=False, index=True)

    first_registration_date = db.Column(db.Date, nullable=False)
    registration_number = db.Column(db.String(30), nullable=False)
    fiscal_power = db.Column(db.Integer, nullable=False)
    category_code = db.Column(db.String(10), nullable=False)
    new_value = db.Column(db.Numeric(15, 2), nullable=True)
    market_value = db.Column(db.Numeric(15, 2), nullable=True)

    calculated_price = db.Column(db.Numeric(15, 2), nullable=False)
    price_breakdown = db.Column(db.JSON, nullable=True)

    status = db.Column(db.String(30), nullable=False, default=SimulationStatus.VALID.value)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)

    user = db.relationship("User", back_populates="simulations")
    product = db.relationship("Product", back_populates="simulations")
    subscription = db.relationship(
        "Subscription", back_populates="simulation", uselist=False
    )

    def __repr__(self):
        return f"<Simulation {self.quote_reference}>"