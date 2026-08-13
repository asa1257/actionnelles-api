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


@subscriptions_bp.post("/subscriptions")
@jwt_required()
def create_subscription():
    """Souscrire a partir d'un devis
    ---
    post:
      tags: [Souscriptions]
      security:
        - bearerAuth: []
      description: >
        Cree en une seule transaction la souscription, le vehicule et l'assure.
        Le prix et les caracteristiques du vehicule sont reprises du devis et ne
        peuvent pas etre imposees par le client. Le devis passe en `CONVERTED`,
        ce qui interdit une seconde souscription.
      requestBody:
        required: true
        content:
          application/json:
            schema: SubscriptionCreateSchema
      responses:
        201:
          description: Souscription creee au statut PENDING
          content:
            application/json:
              schema: SubscriptionOutputSchema
        403:
          description: Ce devis appartient a une autre amazone
        404:
          description: Devis introuvable
        409:
          description: Devis expire ou deja converti
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
        422:
          description: Donnees de l'assure invalides
    """
    data = create_schema.load(request.get_json() or {})
    subscription = subscription_service.create_subscription(get_jwt_identity(), data)
    return jsonify(output_schema.dump(subscription)), 201


@subscriptions_bp.get("/subscriptions")
@jwt_required()
def list_subscriptions():
    """Lister ses souscriptions
    ---
    get:
      tags: [Souscriptions]
      security:
        - bearerAuth: []
      description: Un administrateur voit toutes les souscriptions.
      parameters:
        - in: query
          name: page
          schema: {type: integer, default: 1}
        - in: query
          name: perPage
          schema: {type: integer, default: 20, maximum: 100}
      responses:
        200:
          description: Historique pagine
          content:
            application/json:
              schema:
                type: object
                properties:
                  items:
                    type: array
                    items: {$ref: '#/components/schemas/SubscriptionOutput'}
                  page: {type: integer}
                  perPage: {type: integer}
                  total: {type: integer}
                  totalPages: {type: integer}
    """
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
    """Consulter le statut d'une souscription
    ---
    get:
      tags: [Souscriptions]
      security:
        - bearerAuth: []
      description: Reponse allegee, sans donnees personnelles.
      parameters:
        - in: path
          name: subscription_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        200:
          description: Statut courant
          content:
            application/json:
              schema: SubscriptionStatusSchema
        403:
          description: Souscription d'une autre amazone
        404:
          description: Souscription introuvable
    """
    subscription = subscription_service.get_subscription(
        get_jwt_identity(), subscription_id
    )
    return jsonify(status_schema.dump(subscription)), 200


@subscriptions_bp.post("/subscriptions/<subscription_id>/validate")
@role_required("ADMIN")
def validate_subscription(subscription_id):
    """Valider une souscription (administrateur)
    ---
    post:
      tags: [Souscriptions]
      security:
        - bearerAuth: []
      description: >
        Passe la souscription en `VALIDATED` et fixe la periode de couverture
        de 12 mois a compter du jour de la validation. Operation idempotente.
      parameters:
        - in: path
          name: subscription_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        200:
          description: Souscription validee
          content:
            application/json:
              schema: SubscriptionOutputSchema
        403:
          description: Reserve au role ADMIN
        404:
          description: Souscription introuvable
        409:
          description: Souscription annulee
    """
    subscription = subscription_service.validate_subscription(subscription_id)
    return jsonify(output_schema.dump(subscription)), 200


@subscriptions_bp.post("/subscriptions/<subscription_id>/attestation")
@role_required("ADMIN")
def issue_attestation(subscription_id):
    """Emettre l'attestation (administrateur)
    ---
    post:
      tags: [Attestations]
      security:
        - bearerAuth: []
      description: >
        Genere le PDF et le jeton de verification. Operation idempotente :
        un second appel renvoie l'attestation existante sans regenerer le fichier.
      parameters:
        - in: path
          name: subscription_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        201:
          description: Attestation emise
          content:
            application/json:
              schema: AttestationOutputSchema
        403:
          description: Reserve au role ADMIN
        404:
          description: Souscription introuvable
        409:
          description: La souscription n'est pas validee
          content:
            application/json:
              schema: {$ref: '#/components/schemas/Error'}
    """
    attestation = attestation_service.issue_attestation(subscription_id)
    return jsonify(attestation_schema.dump(attestation)), 201


@subscriptions_bp.get("/subscriptions/<subscription_id>/attestation")
@jwt_required()
def get_attestation(subscription_id):
    """Consulter les metadonnees de l'attestation
    ---
    get:
      tags: [Attestations]
      security:
        - bearerAuth: []
      parameters:
        - in: path
          name: subscription_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        200:
          description: Numero et jeton de verification
          content:
            application/json:
              schema: AttestationOutputSchema
        403:
          description: Souscription d'une autre amazone
        404:
          description: Aucune attestation emise
    """
    attestation = attestation_service.get_attestation(
        get_jwt_identity(), subscription_id
    )
    return jsonify(attestation_schema.dump(attestation)), 200


@subscriptions_bp.get("/subscriptions/<subscription_id>/attestation/pdf")
@jwt_required()
def download_attestation(subscription_id):
    """Telecharger l'attestation au format PDF
    ---
    get:
      tags: [Attestations]
      security:
        - bearerAuth: []
      parameters:
        - in: path
          name: subscription_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        200:
          description: Le fichier PDF
          content:
            application/pdf:
              schema: {type: string, format: binary}
        403:
          description: Souscription d'une autre amazone
        404:
          description: Attestation ou fichier introuvable
    """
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
    """Consulter une souscription
    ---
    get:
      tags: [Souscriptions]
      security:
        - bearerAuth: []
      parameters:
        - in: path
          name: subscription_id
          required: true
          schema: {type: string, format: uuid}
      responses:
        200:
          description: Le contrat complet
          content:
            application/json:
              schema: SubscriptionOutputSchema
        403:
          description: Souscription d'une autre amazone
        404:
          description: Souscription introuvable
    """
    subscription = subscription_service.get_subscription(
        get_jwt_identity(), subscription_id
    )
    return jsonify(output_schema.dump(subscription)), 200