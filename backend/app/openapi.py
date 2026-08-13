from apispec import APISpec
from apispec.ext.marshmallow import MarshmallowPlugin
from apispec_webframeworks.flask import FlaskPlugin

from app.schemas.attestation import AttestationOutputSchema
from app.schemas.auth import LoginSchema, RegisterSchema, UserPublicSchema
from app.schemas.simulation import (
    ProductSchema,
    SimulationCreateSchema,
    SimulationOutputSchema,
)
from app.schemas.subscription import (
    SubscriptionCreateSchema,
    SubscriptionOutputSchema,
    SubscriptionStatusSchema,
)

TITLE = "Action'Elles API"
VERSION = "1.0.0"

DESCRIPTION = """
API d'assurance automobile de la plateforme Action'Elles, pour NSIAGO'ASSUR.

**Parcours type**

1. `POST /auth/register` puis conserver le champ `accessToken`
2. `GET /products` pour lister les formules
3. `POST /simulations` pour obtenir un devis, valable 14 jours
4. `POST /subscriptions` pour souscrire a partir du devis
5. `POST /subscriptions/{id}/validate` cote administrateur
6. `POST /subscriptions/{id}/attestation` puis telechargement du PDF

**Authentification**

Cliquer sur *Authorize* et coller l'`accessToken` obtenu a l'inscription
ou a la connexion. Le jeton expire au bout de 15 minutes.
"""

TAGS = [
    {"name": "Sante", "description": "Disponibilite du service"},
    {"name": "Authentification", "description": "Inscription, connexion, jetons"},
    {"name": "Produits", "description": "Formules et garanties"},
    {"name": "Simulations", "description": "Devis tarifaires"},
    {"name": "Souscriptions", "description": "Contrats et validation"},
    {"name": "Attestations", "description": "Emission et verification publique"},
]


def build_spec(app) -> APISpec:
    spec = APISpec(
        title=TITLE,
        version=VERSION,
        openapi_version="3.0.3",
        info={"description": DESCRIPTION},
        plugins=[FlaskPlugin(), MarshmallowPlugin()],
    )

    for tag in TAGS:
        spec.tag(tag)

    spec.components.security_scheme(
        "bearerAuth",
        {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
    )

    # Schemas sans route dediee, references manuellement
    spec.components.schema(
        "Error",
        {
            "type": "object",
            "properties": {
                "error": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string", "example": "NOT_FOUND"},
                        "message": {"type": "string"},
                        "details": {"type": "object"},
                        "timestamp": {"type": "string", "format": "date-time"},
                    },
                }
            },
        },
    )

    # Les schemas marshmallow decrivent eux-memes leurs champs
    for name, schema in [
        ("Register", RegisterSchema),
        ("Login", LoginSchema),
        ("UserPublic", UserPublicSchema),
        ("Product", ProductSchema),
        ("SimulationCreate", SimulationCreateSchema),
        ("SimulationOutput", SimulationOutputSchema),
        ("SubscriptionCreate", SubscriptionCreateSchema),
        ("SubscriptionOutput", SubscriptionOutputSchema),
        ("SubscriptionStatus", SubscriptionStatusSchema),
        ("AttestationOutput", AttestationOutputSchema),
    ]:
        if name not in spec.components.schemas:
            spec.components.schema(name, schema=schema)

    with app.test_request_context():
        documented = set()
        for rule in app.url_map.iter_rules():
            view = app.view_functions[rule.endpoint]
            if rule.endpoint in documented:
                continue
            if view.__doc__ and "---" in view.__doc__:
                spec.path(view=view, app=app)
                documented.add(rule.endpoint)

    return spec