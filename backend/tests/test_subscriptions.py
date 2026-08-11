import json
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"
PRODUCTS_URL = "/api/v1/products"
SIMULATIONS_URL = "/api/v1/simulations"
SUBSCRIPTIONS_URL = "/api/v1/subscriptions"

PASSWORD = "Motdepasse1"


# --- Helpers ---

def auth_headers(client, email="awa@test.ci"):
    payload = {
        "first_name": "Awa",
        "last_name": "Kone",
        "email": email,
        "password": PASSWORD,
    }
    response = client.post(
        REGISTER_URL, data=json.dumps(payload), headers={"Content-Type": "application/json"}
    )
    token = response.get_json()["accessToken"]
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def admin_headers(client, email="admin@nsiago.ci"):
    """Inscrit un compte, le promeut en base, puis se reconnecte.

    La promotion doit preceder le login : le role est un claim du JWT,
    un token emis avant la promotion resterait AMAZONE.
    """
    from app.extensions import db
    from app.models import User, UserRole

    client.post(
        REGISTER_URL,
        data=json.dumps(
            {
                "first_name": "Agent",
                "last_name": "Nsiago",
                "email": email,
                "password": PASSWORD,
            }
        ),
        headers={"Content-Type": "application/json"},
    )

    user = User.query.filter_by(email=email).first()
    user.role = UserRole.ADMIN.value
    db.session.commit()

    response = client.post(
        LOGIN_URL,
        data=json.dumps({"email": email, "password": PASSWORD}),
        headers={"Content-Type": "application/json"},
    )
    token = response.get_json()["accessToken"]
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def user_id_of(client, headers):
    return client.get(ME_URL, headers=headers).get_json()["user"]["id"]


def make_simulation(client, headers, product_code="PAPILLON"):
    products = client.get(PRODUCTS_URL, headers=headers).get_json()["products"]
    product_id = next(p["id"] for p in products if p["code"] == product_code)

    payload = {
        "productId": product_id,
        "vehicle": {
            "firstRegistrationDate": "2024-05-15",
            "registrationNumber": "1234 AB 01",
            "fiscalPower": 6,
            "categoryCode": "201",
            "newValue": "15000000",
            "marketValue": "12000000",
        },
    }
    return client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()


def insured_payload(**overrides):
    base = {
        "firstName": "Awa",
        "lastName": "Kone",
        "phone": "0700000000",
        "address": "Cocody Angre",
        "city": "Abidjan",
        "identityNumber": "CI00123456",
    }
    base.update(overrides)
    return base


def subscribe(client, headers, simulation_id, **overrides):
    payload = {
        "simulationId": simulation_id,
        "vehicle": {"color": "Gris", "seats": 5, "doors": 5},
        "insuredPerson": insured_payload(),
    }
    payload.update(overrides)
    return client.post(SUBSCRIPTIONS_URL, data=json.dumps(payload), headers=headers)


# --- Creation ---

def test_creation_souscription(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    response = subscribe(client, headers, simulation["id"])

    assert response.status_code == 201
    data = response.get_json()
    assert data["status"] == "PENDING"
    assert data["currency"] == "XOF"
    assert data["simulationId"] == simulation["id"]


def test_reference_au_format_sub_annee_sequence(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    reference = subscribe(client, headers, simulation["id"]).get_json()[
        "subscriptionReference"
    ]

    assert reference == f"SUB-{date.today().year}-000001"


def test_references_sequentielles(client):
    headers_a = auth_headers(client, "awa@test.ci")
    headers_b = auth_headers(client, "bintou@test.ci")

    ref_a = subscribe(
        client, headers_a, make_simulation(client, headers_a)["id"]
    ).get_json()["subscriptionReference"]
    ref_b = subscribe(
        client, headers_b, make_simulation(client, headers_b)["id"]
    ).get_json()["subscriptionReference"]

    annee = date.today().year
    assert ref_a == f"SUB-{annee}-000001"
    assert ref_b == f"SUB-{annee}-000002"


def test_prix_recopie_du_devis(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    data = subscribe(client, headers, simulation["id"]).get_json()

    assert data["price"] == simulation["price"]
    assert data["price"] == "451981.00"


def test_donnees_vehicule_reprises_du_devis(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    vehicle = subscribe(client, headers, simulation["id"]).get_json()["vehicle"]

    assert vehicle["registrationNumber"] == "1234 AB 01"
    assert vehicle["categoryCode"] == "201"
    assert vehicle["firstRegistrationDate"] == "2024-05-15"
    assert vehicle["color"] == "Gris"


def test_assure_enregistre(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    insured = subscribe(client, headers, simulation["id"]).get_json()["insuredPerson"]

    assert insured["identityNumber"] == "CI00123456"
    assert insured["city"] == "Abidjan"


def test_devis_passe_en_converted(client, app):
    from app.extensions import db
    from app.models import Simulation, SimulationStatus

    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    subscribe(client, headers, simulation["id"])

    en_base = db.session.get(Simulation, simulation["id"])
    assert en_base.status == SimulationStatus.CONVERTED.value


# --- Regles de refus ---

def test_double_souscription_refusee(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    assert subscribe(client, headers, simulation["id"]).status_code == 201

    seconde = subscribe(client, headers, simulation["id"])
    assert seconde.status_code == 409
    assert seconde.get_json()["error"]["code"] == "CONFLICT"


def test_devis_expire_refuse_et_marque_expired(client, app):
    from app.extensions import db
    from app.models import Simulation, SimulationStatus

    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    en_base = db.session.get(Simulation, simulation["id"])
    en_base.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db.session.commit()

    response = subscribe(client, headers, simulation["id"])

    assert response.status_code == 409
    assert db.session.get(Simulation, simulation["id"]).status == (
        SimulationStatus.EXPIRED.value
    )


def test_devis_d_une_autre_amazone_refuse(client):
    headers_a = auth_headers(client, "awa@test.ci")
    simulation = make_simulation(client, headers_a)

    headers_b = auth_headers(client, "bintou@test.ci")
    response = subscribe(client, headers_b, simulation["id"])

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "FORBIDDEN"


def test_devis_inexistant(client):
    headers = auth_headers(client)
    response = subscribe(client, headers, "00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


def test_assure_obligatoire(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    response = client.post(
        SUBSCRIPTIONS_URL,
        data=json.dumps({"simulationId": simulation["id"]}),
        headers=headers,
    )

    assert response.status_code == 422
    assert "insuredPerson" in response.get_json()["error"]["details"]


def test_client_ne_peut_pas_imposer_le_prix(client):
    """Un champ inconnu est rejete : pas de contrat a 1000 FCFA."""
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)

    payload = {
        "simulationId": simulation["id"],
        "insuredPerson": insured_payload(),
        "price": "1000",
    }
    response = client.post(SUBSCRIPTIONS_URL, data=json.dumps(payload), headers=headers)

    assert response.status_code == 422


def test_creation_exige_un_token(client):
    response = client.post(
        SUBSCRIPTIONS_URL,
        data=json.dumps({"simulationId": "x", "insuredPerson": insured_payload()}),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401


# --- Transaction atomique ---

def test_rollback_si_l_enregistrement_de_l_assure_echoue(client, app, monkeypatch):
    """Le coeur de la section 3.7 : aucune souscription partielle en base."""
    from app.extensions import db
    from app.models import (
        InsuredPerson,
        Simulation,
        SimulationStatus,
        Subscription,
        Vehicle,
    )
    from app.services import subscription_service

    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    user_id = user_id_of(client, headers)

    def assure_invalide(**kwargs):
        kwargs["identity_number"] = None  # viole NOT NULL en base
        return InsuredPerson(**kwargs)

    monkeypatch.setattr(subscription_service, "InsuredPerson", assure_invalide)

    with pytest.raises(IntegrityError):
        subscription_service.create_subscription(
            user_id,
            {
                "simulationId": simulation["id"],
                "vehicle": {},
                "insuredPerson": insured_payload(),
            },
        )

    assert Subscription.query.count() == 0
    assert Vehicle.query.count() == 0
    assert InsuredPerson.query.count() == 0
    assert db.session.get(Simulation, simulation["id"]).status == (
        SimulationStatus.VALID.value
    )


# --- Consultation ---

def test_consultation_par_id(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    created = subscribe(client, headers, simulation["id"]).get_json()

    response = client.get(f"{SUBSCRIPTIONS_URL}/{created['id']}", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["subscriptionReference"] == (
        created["subscriptionReference"]
    )


def test_endpoint_status_allege(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    created = subscribe(client, headers, simulation["id"]).get_json()

    response = client.get(
        f"{SUBSCRIPTIONS_URL}/status/{created['id']}", headers=headers
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "PENDING"
    assert "insuredPerson" not in data


def test_souscription_d_une_autre_amazone_interdite(client):
    headers_a = auth_headers(client, "awa@test.ci")
    simulation = make_simulation(client, headers_a)
    created = subscribe(client, headers_a, simulation["id"]).get_json()

    headers_b = auth_headers(client, "bintou@test.ci")
    response = client.get(f"{SUBSCRIPTIONS_URL}/{created['id']}", headers=headers_b)

    assert response.status_code == 403


def test_historique_ne_liste_que_ses_souscriptions(client):
    headers_a = auth_headers(client, "awa@test.ci")
    subscribe(client, headers_a, make_simulation(client, headers_a)["id"])

    headers_b = auth_headers(client, "bintou@test.ci")
    subscribe(client, headers_b, make_simulation(client, headers_b)["id"])

    liste = client.get(SUBSCRIPTIONS_URL, headers=headers_b).get_json()
    assert liste["total"] == 1


def test_souscription_introuvable(client):
    headers = auth_headers(client)
    response = client.get(
        f"{SUBSCRIPTIONS_URL}/00000000-0000-0000-0000-000000000000", headers=headers
    )
    assert response.status_code == 404


# --- Validation par l'administrateur ---

def test_admin_valide_une_souscription(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    created = subscribe(client, headers, simulation["id"]).get_json()

    admin = admin_headers(client)
    response = client.post(
        f"{SUBSCRIPTIONS_URL}/{created['id']}/validate", headers=admin
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "VALIDATED"


def test_validation_idempotente(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    created = subscribe(client, headers, simulation["id"]).get_json()

    admin = admin_headers(client)
    url = f"{SUBSCRIPTIONS_URL}/{created['id']}/validate"

    client.post(url, headers=admin)
    seconde = client.post(url, headers=admin)

    assert seconde.status_code == 200
    assert seconde.get_json()["status"] == "VALIDATED"


def test_amazone_ne_peut_pas_valider(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    created = subscribe(client, headers, simulation["id"]).get_json()

    response = client.post(
        f"{SUBSCRIPTIONS_URL}/{created['id']}/validate", headers=headers
    )

    assert response.status_code == 403


def test_admin_voit_toutes_les_souscriptions(client):
    headers = auth_headers(client)
    subscribe(client, headers, make_simulation(client, headers)["id"])

    admin = admin_headers(client)
    liste = client.get(SUBSCRIPTIONS_URL, headers=admin).get_json()

    assert liste["total"] == 1