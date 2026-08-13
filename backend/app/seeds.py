from decimal import Decimal

from app.extensions import db
from app.models import Product, Guarantee, VehicleCategory

VEHICLE_CATEGORIES = [
    ("201", "Promenade et Affaire - usage personnel"),
    ("202", "Vehicules motorises a 2 ou 3 roues"),
    ("203", "Transport public de voyage"),
    ("204", "Vehicule de transport avec taximetre"),
]

GUARANTEES = [
    {
        "code": "RC",
        "name": "Responsabilite Civile",
        "rate": None,
        "minimum_premium": None,
        "max_vehicle_age": None,
    },
    {
        "code": "DOMMAGES",
        "name": "Dommages",
        "rate": Decimal("0.0260"),
        "minimum_premium": None,
        "max_vehicle_age": 5,
    },
    {
        "code": "TIERCE_COLLISION",
        "name": "Tierce Collision",
        "rate": Decimal("0.0165"),
        "minimum_premium": None,
        "max_vehicle_age": 8,
    },
    {
        "code": "TIERCE_PLAFONNEE",
        "name": "Tierce Plafonnee",
        "rate": Decimal("0.0420"),
        "minimum_premium": Decimal("100000"),
        "max_vehicle_age": 10,
    },
    {
        "code": "VOL",
        "name": "Vol",
        "rate": Decimal("0.0014"),
        "minimum_premium": None,
        "max_vehicle_age": None,
    },
    {
        "code": "INCENDIE",
        "name": "Incendie",
        "rate": Decimal("0.0015"),
        "minimum_premium": None,
        "max_vehicle_age": None,
    },
]

PRODUCTS = [
    {
        "code": "PAPILLON",
        "name": "Papillon",
        "description": "RC + Dommages + Vol",
        "guarantees": ["RC", "DOMMAGES", "VOL"],
    },
    {
        "code": "DOUBY",
        "name": "Douby",
        "description": "RC + Dommages + Tierce Collision",
        "guarantees": ["RC", "DOMMAGES", "TIERCE_COLLISION"],
    },
    {
        "code": "DOUYOU",
        "name": "Douyou",
        "description": "RC + Dommages + Tierce Collision + Incendie",
        "guarantees": ["RC", "DOMMAGES", "TIERCE_COLLISION", "INCENDIE"],
    },
    {
        "code": "TOUTOURISQUOU",
        "name": "Toutourisquou",
        "description": "Toutes garanties",
        "guarantees": [
            "RC",
            "DOMMAGES",
            "TIERCE_COLLISION",
            "TIERCE_PLAFONNEE",
            "VOL",
            "INCENDIE",
        ],
    },
]


def seed_vehicle_categories():
    created = 0
    for code, label in VEHICLE_CATEGORIES:
        if not VehicleCategory.query.filter_by(code=code).first():
            db.session.add(VehicleCategory(code=code, label=label))
            created += 1
    return created


def seed_guarantees():
    created = 0
    for data in GUARANTEES:
        if not Guarantee.query.filter_by(code=data["code"]).first():
            db.session.add(Guarantee(**data))
            created += 1
    return created


def seed_products():
    created = 0
    for data in PRODUCTS:
        if Product.query.filter_by(code=data["code"]).first():
            continue

        product = Product(
            code=data["code"],
            name=data["name"],
            description=data["description"],
        )
        db.session.add(product)

        for guarantee_code in data["guarantees"]:
            guarantee = Guarantee.query.filter_by(code=guarantee_code).first()
            if guarantee is None:
                raise ValueError(f"Garantie introuvable : {guarantee_code}")
            product.guarantees.append(guarantee)

        created += 1
    return created


def run_seeds():
    categories = seed_vehicle_categories()
    guarantees = seed_guarantees()
    db.session.flush()
    products = seed_products()
    db.session.commit()
    return {
        "vehicle_categories": categories,
        "guarantees": guarantees,
        "products": products,
    }