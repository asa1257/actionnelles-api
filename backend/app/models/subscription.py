import enum

from app.extensions import db
from app.models.base import UUIDMixin, TimestampMixin, UUID_TYPE


class SubscriptionStatus(str, enum.Enum):
    PENDING = "PENDING"
    VALIDATED = "VALIDATED"
    CANCELLED = "CANCELLED"


class Subscription(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "subscriptions"

    simulation_id = db.Column(
        UUID_TYPE, db.ForeignKey("simulations.id"), unique=True, nullable=False
    )
    user_id = db.Column(UUID_TYPE, db.ForeignKey("users.id"), nullable=False, index=True)

    subscription_reference = db.Column(
        db.String(30), unique=True, nullable=False, index=True
    )
    status = db.Column(
        db.String(30), nullable=False, default=SubscriptionStatus.PENDING.value
    )
    price = db.Column(db.Numeric(15, 2), nullable=False)
    
    coverage_start_date = db.Column(db.Date, nullable=True)
    coverage_end_date = db.Column(db.Date, nullable=True)
    
    simulation = db.relationship("Simulation", back_populates="subscription")
    user = db.relationship("User", back_populates="subscriptions")
    vehicle = db.relationship(
        "Vehicle",
        back_populates="subscription",
        uselist=False,
        cascade="all, delete-orphan",
    )
    insured_person = db.relationship(
        "InsuredPerson",
        back_populates="subscription",
        uselist=False,
        cascade="all, delete-orphan",
    )
    attestation = db.relationship(
        "Attestation",
        back_populates="subscription",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<Subscription {self.subscription_reference}>"


class Vehicle(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "vehicles"

    subscription_id = db.Column(
        UUID_TYPE, db.ForeignKey("subscriptions.id"), unique=True, nullable=False
    )

    first_registration_date = db.Column(db.Date, nullable=False)
    registration_number = db.Column(db.String(30), nullable=False)
    category_code = db.Column(db.String(10), nullable=False)
    color = db.Column(db.String(50), nullable=True)
    seats = db.Column(db.Integer, nullable=True)
    doors = db.Column(db.Integer, nullable=True)

    subscription = db.relationship("Subscription", back_populates="vehicle")


class InsuredPerson(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "insured_persons"

    subscription_id = db.Column(
        UUID_TYPE, db.ForeignKey("subscriptions.id"), unique=True, nullable=False
    )

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    identity_number = db.Column(db.String(50), nullable=False)

    subscription = db.relationship("Subscription", back_populates="insured_person")