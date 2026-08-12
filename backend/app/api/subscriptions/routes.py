from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.core.decorators import role_required
from app.schemas.attestation import AttestationOutputSchema
from app.schemas.subscription import (
    SubscriptionCreateSchema,
    SubscriptionOutputSchema,
    SubscriptionStatusSchema,
)
from app.services import attestation_service, subscription_service

subscriptions_bp = Blueprint("subscriptions", __name__)

create_schema = SubscriptionCreateSchema()
output_schema = SubscriptionOutputSchema()
output_many_schema = SubscriptionOutputSchema(many=True)
status_schema = SubscriptionStatusSchema()
attestation_schema = AttestationOutputSchema()


# --- Souscriptions ---

@subscriptions_bp.post("/subscriptions")
@jwt_required()
def create_subscription():
    data = create_schema.load(request.get_json() or {})
    subscription = subscription_service.create_subscription(get_jwt_identity(), data)
    return jsonify(output_schema.dump(subscription)), 201


@subscriptions_bp.get("/subscriptions")
@jwt_required()
def list_subscriptions():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("perPage", 20, type=int)

    pagination = subscription_service.list_subscriptions(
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


@subscriptions_bp.get("/subscriptions/status/<subscription_id>")
@jwt_required()
def get_subscription_status(subscription_id):
    subscription = subscription_service.get_subscription(
        get_jwt_identity(), subscription_id
    )
    return jsonify(status_schema.dump(subscription)), 200


@subscriptions_bp.post("/subscriptions/<subscription_id>/validate")
@role_required("ADMIN")
def validate_subscription(subscription_id):
    subscription = subscription_service.validate_subscription(subscription_id)
    return jsonify(output_schema.dump(subscription)), 200


# --- Attestations ---

@subscriptions_bp.post("/subscriptions/<subscription_id>/attestation")
@role_required("ADMIN")
def issue_attestation(subscription_id):
    attestation = attestation_service.issue_attestation(subscription_id)
    return jsonify(attestation_schema.dump(attestation)), 201


@subscriptions_bp.get("/subscriptions/<subscription_id>/attestation")
@jwt_required()
def get_attestation(subscription_id):
    attestation = attestation_service.get_attestation(
        get_jwt_identity(), subscription_id
    )
    return jsonify(attestation_schema.dump(attestation)), 200


@subscriptions_bp.get("/subscriptions/<subscription_id>/attestation/pdf")
@jwt_required()
def download_attestation(subscription_id):
    attestation = attestation_service.get_attestation(
        get_jwt_identity(), subscription_id
    )
    path = attestation_service.attestation_file_path(attestation)

    return send_file(
        path,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{attestation.attestation_number}.pdf",
    )


# --- Route generique en dernier ---

@subscriptions_bp.get("/subscriptions/<subscription_id>")
@jwt_required()
def get_subscription(subscription_id):
    subscription = subscription_service.get_subscription(
        get_jwt_identity(), subscription_id
    )
    return jsonify(output_schema.dump(subscription)), 200