import json
from datetime import date, timedelta

from pypdf import PdfReader

from tests.test_subscriptions import (
    PRODUCTS_URL,
    SIMULATIONS_URL,
    SUBSCRIPTIONS_URL,
    admin_headers,
    auth_headers,
    make_simulation,
    subscribe,
)

VERIFY_URL = "/api/v1/attestations/verify"


# --- Helpers ---

def make_simulation_dated(client, headers, registration_date):
    """Simulation Papillon avec une date de mise en circulation choisie."""
    products = client.get(PRODUCTS_URL, headers=headers).get_json()["products"]
    product_id = next(p["id"] for p in products if p["code"] == "PAPILLON")

    payload = {
        "productId": product_id,
        "vehicle": {
            "firstRegistrationDate": registration_date,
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


def validated_subscription(client, headers, admin, registration="2024-05-15"):
    simulation = make_simulation_dated(client, headers, registration)
    subscription = subscribe(client, headers, simulation["id"]).get_json()
    client.post(f"{SUBSCRIPTIONS_URL}/{subscription['id']}/validate", headers=admin)
    return subscription

def issue(client, admin, subscription_id):
    return client.post(
        f"{SUBSCRIPTIONS_URL}/{subscription_id}/attestation", headers=admin
    )


def full_flow(client, email="awa@test.ci"):
    headers = auth_headers(client, email)
    admin = admin_headers(client)
    subscription = validated_subscription(client, headers, admin)
    attestation = issue(client, admin, subscription["id"]).get_json()
    return headers, admin, subscription, attestation


def pdf_text(subscription_id):
    from app.models import Attestation
    from app.services.attestation_service import attestation_file_path

    attestation = Attestation.query.filter_by(subscription_id=subscription_id).first()
    return PdfReader(attestation_file_path(attestation)).pages[0].extract_text()

# --- Periode de couverture ---

def test_validation_definit_la_periode_de_couverture(client):
    headers = auth_headers(client)
    admin = admin_headers(client)
    simulation = make_simulation(client, headers)
    subscription = subscribe(client, headers, simulation["id"]).get_json()

    client.post(f"{SUBSCRIPTIONS_URL}/{subscription['id']}/validate", headers=admin)

    from app.extensions import db
    from app.models import Subscription

    en_base = db.session.get(Subscription, subscription["id"])
    attendu_fin = date.today().replace(year=date.today().year + 1) - timedelta(days=1)

    assert en_base.coverage_start_date == date.today()
    assert en_base.coverage_end_date == attendu_fin


def test_souscription_pending_sans_couverture(client):
    headers = auth_headers(client)
    simulation = make_simulation(client, headers)
    subscription = subscribe(client, headers, simulation["id"]).get_json()

    from app.extensions import db
    from app.models import Subscription

    en_base = db.session.get(Subscription, subscription["id"])
    assert en_base.coverage_start_date is None


def test_seconde_validation_ne_decale_pas_la_couverture(client):
    headers = auth_headers(client)
    admin = admin_headers(client)
    subscription = validated_subscription(client, headers, admin)

    from app.extensions import db
    from app.models import Subscription

    en_base = db.session.get(Subscription, subscription["id"])
    en_base.coverage_start_date = date(2026, 1, 1)
    en_base.coverage_end_date = date(2026, 12, 31)
    db.session.commit()

    client.post(f"{SUBSCRIPTIONS_URL}/{subscription['id']}/validate", headers=admin)

    en_base = db.session.get(Subscription, subscription["id"])
    assert en_base.coverage_start_date == date(2026, 1, 1)


# --- Emission ---

def test_emission_attestation(client):
    _, _, _, attestation = full_flow(client)

    assert attestation["attestationNumber"] == f"ATT-{date.today().year}-000001"
    assert attestation["qrToken"]


def test_emission_refusee_si_souscription_pending(client):
    headers = auth_headers(client)
    admin = admin_headers(client)
    simulation = make_simulation(client, headers)
    subscription = subscribe(client, headers, simulation["id"]).get_json()

    response = issue(client, admin, subscription["id"])

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "CONFLICT"


def test_emission_reservee_a_l_admin(client):
    headers = auth_headers(client)
    admin = admin_headers(client)
    subscription = validated_subscription(client, headers, admin)

    response = issue(client, headers, subscription["id"])
    assert response.status_code == 403


def test_emission_idempotente(client):
    headers = auth_headers(client)
    admin = admin_headers(client)
    subscription = validated_subscription(client, headers, admin)

    premiere = issue(client, admin, subscription["id"]).get_json()
    seconde = issue(client, admin, subscription["id"]).get_json()

    from app.models import Attestation

    assert premiere["attestationNumber"] == seconde["attestationNumber"]
    assert Attestation.query.count() == 1


def test_numeros_sequentiels(client):
    headers_a = auth_headers(client, "awa@test.ci")
    admin = admin_headers(client)
    sub_a = validated_subscription(client, headers_a, admin)
    att_a = issue(client, admin, sub_a["id"]).get_json()

    headers_b = auth_headers(client, "bintou@test.ci")
    sub_b = validated_subscription(client, headers_b, admin)
    att_b = issue(client, admin, sub_b["id"]).get_json()

    annee = date.today().year
    assert att_a["attestationNumber"] == f"ATT-{annee}-000001"
    assert att_b["attestationNumber"] == f"ATT-{annee}-000002"


def test_souscription_inexistante(client):
    admin = admin_headers(client)
    response = issue(client, admin, "00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


# --- Le fichier PDF ---

def test_fichier_pdf_cree_sur_disque(client):
    from app.models import Attestation
    from app.services.attestation_service import attestation_file_path

    _, _, subscription, _ = full_flow(client)

    attestation = Attestation.query.filter_by(
        subscription_id=subscription["id"]
    ).first()
    chemin = attestation_file_path(attestation)

    assert attestation.pdf_path == f"{attestation.attestation_number}.pdf"
    assert chemin.exists()
    assert chemin.read_bytes().startswith(b"%PDF")


def test_pdf_contient_les_informations_du_contrat(client):
    _, _, subscription, attestation = full_flow(client)
    texte = pdf_text(subscription["id"])

    assert attestation["attestationNumber"] in texte
    assert subscription["subscriptionReference"] in texte
    assert "1234 AB 01" in texte
    assert "451 981 FCFA" in texte
    assert "6 CV" in texte


def test_pdf_affiche_la_periode_de_validite(client):
    _, _, subscription, _ = full_flow(client)
    texte = pdf_text(subscription["id"])

    debut = date.today().strftime("%d/%m/%Y")
    fin = (date.today().replace(year=date.today().year + 1) - timedelta(days=1)).strftime(
        "%d/%m/%Y"
    )

    assert debut in texte
    assert fin in texte


def test_pdf_ne_liste_que_les_garanties_couvertes(client):
    """Un vehicule ancien perd la garantie Dommages : elle ne doit pas figurer."""
    from app.services.attestation_service import _included_guarantee_names
    from app.extensions import db
    from app.models import Subscription

    headers = auth_headers(client)
    admin = admin_headers(client)

    recent = validated_subscription(client, headers, admin)
    noms_recent = _included_guarantee_names(
        db.session.get(Subscription, recent["id"])
    )

    ancien = validated_subscription(client, headers, admin, registration="2015-01-01")
    noms_ancien = _included_guarantee_names(
        db.session.get(Subscription, ancien["id"])
    )

    assert len(noms_recent) == 3
    assert len(noms_ancien) == 2
    assert not any("ommage" in nom for nom in noms_ancien)


# --- Consultation et telechargement ---

def test_metadonnees_attestation(client):
    headers, _, subscription, _ = full_flow(client)

    response = client.get(
        f"{SUBSCRIPTIONS_URL}/{subscription['id']}/attestation", headers=headers
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["attestationNumber"].startswith("ATT-")
    assert "pdfPath" not in data


def test_attestation_absente_avant_emission(client):
    headers = auth_headers(client)
    admin = admin_headers(client)
    subscription = validated_subscription(client, headers, admin)

    response = client.get(
        f"{SUBSCRIPTIONS_URL}/{subscription['id']}/attestation", headers=headers
    )
    assert response.status_code == 404


def test_telechargement_pdf(client):
    headers, _, subscription, _ = full_flow(client)

    response = client.get(
        f"{SUBSCRIPTIONS_URL}/{subscription['id']}/attestation/pdf", headers=headers
    )

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF")


def test_telechargement_interdit_a_une_autre_amazone(client):
    _, _, subscription, _ = full_flow(client, "awa@test.ci")

    autre = auth_headers(client, "bintou@test.ci")
    response = client.get(
        f"{SUBSCRIPTIONS_URL}/{subscription['id']}/attestation/pdf", headers=autre
    )

    assert response.status_code == 403


# --- Verification publique ---

def test_verification_publique_sans_authentification(client):
    _, _, _, attestation = full_flow(client)

    response = client.get(f"{VERIFY_URL}/{attestation['qrToken']}")

    assert response.status_code == 200
    assert response.get_json()["valid"] is True


def test_verification_masque_le_nom_de_famille(client):
    _, _, _, attestation = full_flow(client)

    data = client.get(f"{VERIFY_URL}/{attestation['qrToken']}").get_json()

    assert data["insuredName"] == "Awa K."


def test_verification_ne_divulgue_pas_les_donnees_sensibles(client):
    _, _, _, attestation = full_flow(client)

    data = client.get(f"{VERIFY_URL}/{attestation['qrToken']}").get_json()

    assert "identityNumber" not in data
    assert "phone" not in data
    assert "price" not in data


def test_verification_token_inconnu(client):
    response = client.get(f"{VERIFY_URL}/jeton-qui-nexiste-pas")
    assert response.status_code == 404


def test_verification_couverture_expiree(client):
    """Une attestation authentique mais perimee repond valid=False."""
    from app.extensions import db
    from app.models import Subscription

    _, _, subscription, attestation = full_flow(client)

    en_base = db.session.get(Subscription, subscription["id"])
    en_base.coverage_start_date = date(2020, 1, 1)
    en_base.coverage_end_date = date(2021, 1, 1)
    db.session.commit()

    data = client.get(f"{VERIFY_URL}/{attestation['qrToken']}").get_json()

    assert data["valid"] is False
    assert data["attestationNumber"] == attestation["attestationNumber"]


def test_jetons_qr_imprevisibles(client):
    headers_a = auth_headers(client, "awa@test.ci")
    admin = admin_headers(client)
    sub_a = validated_subscription(client, headers_a, admin)
    token_a = issue(client, admin, sub_a["id"]).get_json()["qrToken"]

    headers_b = auth_headers(client, "bintou@test.ci")
    sub_b = validated_subscription(client, headers_b, admin)
    token_b = issue(client, admin, sub_b["id"]).get_json()["qrToken"]

    assert token_a != token_b
    assert len(token_a) >= 30