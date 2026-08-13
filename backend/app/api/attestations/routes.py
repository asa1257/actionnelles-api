from flask import Blueprint, jsonify

from app.services import attestation_service

attestations_bp = Blueprint("attestations", __name__)


@attestations_bp.get("/attestations/verify/<token>")
def verify_attestation(token):
    """Verifier une attestation (public)
    ---
    get:
      tags: [Attestations]
      description: >
        Endpoint public, sans authentification, cible par le QR code imprime sur
        l'attestation. Le champ `valid` indique si la couverture est active
        aujourd'hui, ce qui est distinct de l'authenticite du document. Le nom de
        famille est masque et aucune donnee sensible n'est exposee.
      parameters:
        - in: path
          name: token
          required: true
          schema: {type: string}
      responses:
        200:
          description: Resultat de la verification
          content:
            application/json:
              schema:
                type: object
                properties:
                  valid: {type: boolean}
                  attestationNumber: {type: string, example: ATT-2026-000001}
                  subscriptionReference: {type: string, example: SUB-2026-000001}
                  insuredName: {type: string, example: Awa K.}
                  registrationNumber: {type: string}
                  productName: {type: string}
                  coverageStartDate: {type: string, format: date}
                  coverageEndDate: {type: string, format: date}
        404:
          description: Jeton inconnu
    """
    return jsonify(attestation_service.verify_attestation(token)), 200