from app.extensions import db
from app.models.base import UUIDMixin, TimestampMixin

product_guarantees = db.Table(
    "product_guarantees",
    db.Column("product_id", db.ForeignKey("products.id"), primary_key=True),
    db.Column("guarantee_id", db.ForeignKey("guarantees.id"), primary_key=True),
)


class VehicleCategory(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "vehicle_categories"

    code = db.Column(db.String(10), unique=True, nullable=False)
    label = db.Column(db.String(255), nullable=False)

    def __repr__(self):
        return f"<VehicleCategory {self.code}>"


class Guarantee(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "guarantees"

    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    rate = db.Column(db.Numeric(6, 4), nullable=True)
    minimum_premium = db.Column(db.Numeric(15, 2), nullable=True)
    max_vehicle_age = db.Column(db.Integer, nullable=True)

    products = db.relationship(
        "Product", secondary=product_guarantees, back_populates="guarantees"
    )

    def __repr__(self):
        return f"<Guarantee {self.code}>"


class Product(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "products"

    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True)

    guarantees = db.relationship(
        "Guarantee", secondary=product_guarantees, back_populates="products"
    )
    simulations = db.relationship("Simulation", back_populates="product")

    def __repr__(self):
        return f"<Product {self.code}>"