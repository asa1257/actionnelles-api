from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.schemas.simulation import ProductSchema
from app.services import simulation_service

products_bp = Blueprint("products", __name__)
product_schema = ProductSchema(many=True)


@products_bp.get("/products")
@jwt_required()
def list_products():
    products = simulation_service.list_products()
    return jsonify({"products": product_schema.dump(products)}), 200