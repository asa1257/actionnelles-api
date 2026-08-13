from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.schemas.simulation import ProductSchema
from app.services import simulation_service

products_bp = Blueprint("products", __name__)

product_many_schema = ProductSchema(many=True)


@products_bp.get("/products")
@jwt_required()
def list_products():
    """Lister les formules disponibles
    ---
    get:
      tags: [Produits]
      security:
        - bearerAuth: []
      responses:
        200:
          description: Les quatre formules et leurs garanties
          content:
            application/json:
              schema:
                type: object
                properties:
                  products:
                    type: array
                    items: {$ref: '#/components/schemas/Product'}
        401:
          description: Jeton absent ou expire
    """
    products = simulation_service.list_products()
    return jsonify({"products": product_many_schema.dump(products)}), 200