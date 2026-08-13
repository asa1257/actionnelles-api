from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    """Verifier la disponibilite du service
    ---
    get:
      tags: [Sante]
      responses:
        200:
          description: Le service repond
          content:
            application/json:
              schema:
                type: object
                properties:
                  status:
                    type: string
                    example: ok
    """
    return jsonify({"status": "ok"}), 200