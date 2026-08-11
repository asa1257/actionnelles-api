import enum

from app.extensions import db
from app.models.base import UUIDMixin, TimestampMixin


class UserRole(str, enum.Enum):
    AMAZONE = "AMAZONE"
    ADMIN = "ADMIN"


class User(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=UserRole.AMAZONE.value)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    simulations = db.relationship("Simulation", back_populates="user", lazy="select")
    subscriptions = db.relationship("Subscription", back_populates="user", lazy="select")

    def __repr__(self):
        return f"<User {self.email}>"