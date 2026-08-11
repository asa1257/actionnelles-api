from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.schemas.simulation import SimulationCreateSchema, SimulationOutputSchema
from app.services import simulation_service

simulations_bp = Blueprint("simulations", __name__)

create_schema = SimulationCreateSchema()
output_schema = SimulationOutputSchema()
output_many_schema = SimulationOutputSchema(many=True)


@simulations_bp.post("/simulations")
@jwt_required()
def create_simulation():
    data = create_schema.load(request.get_json() or {})
    simulation = simulation_service.create_simulation(get_jwt_identity(), data)
    return jsonify(output_schema.dump(simulation)), 201


@simulations_bp.get("/simulations")
@jwt_required()
def list_simulations():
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
    simulation = simulation_service.get_simulation(get_jwt_identity(), simulation_id)
    return jsonify(output_schema.dump(simulation)), 200