from flask import Blueprint, jsonify

from app.services import attestation_service

attestations_bp = Blueprint("attestations", __name__)


@attestations_bp.get("/attestations/verify/<token>")
def verify_attestation(token):
    """Endpoint public : pas de @jwt_required, c'est volontaire."""
    return jsonify(attestation_service.verify_attestation(token)), 200