from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.schemas.simulation import SimulationCreateSchema, SimulationOutputSchema
from app.services import simulation_service

simulations_bp = Blueprint("simulations", __name__)

create_schema = SimulationCreateSchema()
output_schema = SimulationOutputSchema()
output_many_schema = SimulationOutputSchema(many=True)


@simulations_bp.post("/simulations")
@jwt_required()
def create_simulation():
    """Calculer un devis
    ---
    post:
      tags: [Simulations]
      security:
        - bearerAuth: []
      description: >
        Applique le bareme RC par puissance fiscale et les taux de garanties
        selon l'age du vehicule. Le devis est valable 14 jours et son prix est
        fige : le detail du calcul est conserve dans `priceBreakdown`.
      requestBody:
        required: true
        content:
          application/json:
            schema: SimulationCreateSchema
      responses:
        201:
          description: Devis calcule
          content:
            application/json:
              schema: SimulationOutputSchema
        404:
          description: Produit inconnu
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
        422:
          description: Donnees vehicule invalides
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
    """
    data = create_schema.load(request.get_json() or {})
    simulation = simulation_service.create_simulation(get_jwt_identity(), data)
    return jsonify(output_schema.dump(simulation)), 201


@simulations_bp.get("/simulations")
@jwt_required()
def list_simulations():
    """Lister ses devis
    ---
    get:
      tags: [Simulations]
      security:
        - bearerAuth: []
      parameters:
        - in: query
          name: page
          schema: {type: integer, default: 1}
        - in: query
          name: perPage
          schema: {type: integer, default: 20, maximum: 100}
      responses:
        200:
          description: Historique pagine, limite a ses propres devis
          content:
            application/json:
              schema:
                type: object
                properties:
                  items:
                    type: array
                    items: {$ref: '#/components/schemas/SimulationOutput'}
                  page: {type: integer}
                  perPage: {type: integer}
                  total: {type: integer}
                  totalPages: {type: integer}
        401:
          description: Jeton absent ou expire
    """
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("perPage", 20, type=int)

    pagination = simulation_service.list_simulations(
        get_jwt_identity(), page=page, per_page=per_page
    )

    return jsonify(
        {
            "items": output_many_schema.dump(pagination.items),
            "page": pagination.page,
            "perPage": pagination.per_page,
            "total": pagination.total,
            "totalPages": pagination.pages,
        }
    ), 200


@simulations_bp.get("/simulations/<simulation_id>")
@jwt_required()
def get_simulation(simulation_id):
    """Consulter un devis
    ---
    get:
      tags: [Simulations]
      security:
        - bearerAuth: []
      parameters:
        - in: path
          name: simulation_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        200:
          description: Le devis
          content:
            application/json:
              schema: SimulationOutputSchema
        403:
          description: Ce devis appartient a une autre amazone
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
        404:
          description: Devis introuvable
    """
    simulation = simulation_service.get_simulation(get_jwt_identity(), simulation_id)
    return jsonify(output_schema.dump(simulation)), 200