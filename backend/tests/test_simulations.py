import json
from datetime import date, timedelta

REGISTER_URL = "/api/v1/auth/register"
PRODUCTS_URL = "/api/v1/products"
SIMULATIONS_URL = "/api/v1/simulations"


def auth_headers(client, email="awa@test.ci"):
    payload = {
        "first_name": "Awa",
        "last_name": "Kone",
        "email": email,
        "password": "Motdepasse1",
    }
    response = client.post(
        REGISTER_URL, data=json.dumps(payload), headers={"Content-Type": "application/json"}
    )
    token = response.get_json()["accessToken"]
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def get_product_id(client, headers, code="PAPILLON"):
    products = client.get(PRODUCTS_URL, headers=headers).get_json()["products"]
    return next(p["id"] for p in products if p["code"] == code)


def vehicle_payload(**overrides):
    base = {
        "firstRegistrationDate": "2024-05-15",
        "registrationNumber": "1234 AB 01",
        "fiscalPower": 6,
        "categoryCode": "201",
        "newValue": "15000000",
        "marketValue": "12000000",
    }
    base.update(overrides)
    return base


# --- Produits ---

def test_liste_produits(client):
    headers = auth_headers(client)
    response = client.get(PRODUCTS_URL, headers=headers)

    assert response.status_code == 200
    products = response.get_json()["products"]
    assert len(products) == 4

    codes = {p["code"] for p in products}
    assert codes == {"PAPILLON", "DOUBY", "DOUYOU", "TOUTOURISQUOU"}


def test_liste_produits_exige_un_token(client):
    assert client.get(PRODUCTS_URL).status_code == 401


def test_produit_expose_ses_garanties(client):
    headers = auth_headers(client)
    products = client.get(PRODUCTS_URL, headers=headers).get_json()["products"]
    papillon = next(p for p in products if p["code"] == "PAPILLON")

    codes = {g["code"] for g in papillon["guarantees"]}
    assert codes == {"RC", "DOMMAGES", "VOL"}


# --- Creation de simulation ---

def test_creation_simulation(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    response = client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)

    assert response.status_code == 201
    data = response.get_json()
    assert data["currency"] == "XOF"
    assert data["status"] == "VALID"
    assert data["price"] is not None


def test_reference_devis_au_bon_format(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    reference = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()["quoteReference"]

    assert reference.startswith("QT")
    assert len(reference) == 14
    assert reference[2:].isalnum()
    assert reference[2:].upper() == reference[2:]


def test_references_uniques(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)
    payload = {"productId": product_id, "vehicle": vehicle_payload()}

    references = set()
    for _ in range(5):
        response = client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)
        references.add(response.get_json()["quoteReference"])

    assert len(references) == 5


def test_expiration_a_14_jours(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    data = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()

    created = date.fromisoformat(data["createdAt"][:10])
    expires = date.fromisoformat(data["expiresAt"][:10])
    assert expires - created == timedelta(days=14)


def test_papillon_calcule_rc_dommages_vol(client):
    """6 CV = 45181, Dommages = 2.6% de 15M = 390000, Vol = 0.14% de 12M = 16800."""
    headers = auth_headers(client)
    product_id = get_product_id(client, headers, "PAPILLON")

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    data = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()

    assert data["price"] == "451981.00"


def test_breakdown_present_et_detaille(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers, "PAPILLON")

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    breakdown = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()["priceBreakdown"]

    assert breakdown["currency"] == "XOF"
    assert len(breakdown["lines"]) == 3
    assert breakdown["vehicleAge"] == 2


def test_vehicule_ancien_exclut_dommages(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers, "PAPILLON")

    payload = {
        "productId": product_id,
        "vehicle": vehicle_payload(firstRegistrationDate="2015-01-01"),
    }
    breakdown = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()["priceBreakdown"]

    dommages = next(line for line in breakdown["lines"] if line["code"] == "DOMMAGES")
    assert dommages["included"] is False
    assert dommages["reason"] is not None


# --- Validation ---

def test_refuse_produit_inexistant(client):
    headers = auth_headers(client)
    payload = {
        "productId": "00000000-0000-0000-0000-000000000000",
        "vehicle": vehicle_payload(),
    }
    response = client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "NOT_FOUND"


def test_refuse_categorie_invalide(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)

    payload = {"productId": product_id, "vehicle": vehicle_payload(categoryCode="999")}
    response = client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)

    assert response.status_code == 422
    assert "categoryCode" in response.get_json()["error"]["details"]["vehicle"]


def test_refuse_date_future(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)
    demain = (date.today() + timedelta(days=1)).isoformat()

    payload = {
        "productId": product_id,
        "vehicle": vehicle_payload(firstRegistrationDate=demain),
    }
    response = client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)
    assert response.status_code == 422


def test_refuse_puissance_fiscale_hors_bornes(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)

    payload = {"productId": product_id, "vehicle": vehicle_payload(fiscalPower=1)}
    response = client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)
    assert response.status_code == 422


def test_creation_exige_un_token(client):
    payload = {"productId": "x", "vehicle": vehicle_payload()}
    response = client.post(
        SIMULATIONS_URL,
        data=json.dumps(payload),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401


# --- Consultation et historique ---

def test_consultation_par_id(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    created = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers
    ).get_json()

    response = client.get(f"{SIMULATIONS_URL}/{created['id']}", headers=headers)
    assert response.status_code == 200
    assert response.get_json()["quoteReference"] == created["quoteReference"]


def test_amazone_ne_voit_pas_le_devis_d_une_autre(client):
    """Controle d'acces horizontal : le devis d'autrui est interdit."""
    headers_a = auth_headers(client, "awa@test.ci")
    product_id = get_product_id(client, headers_a)

    payload = {"productId": product_id, "vehicle": vehicle_payload()}
    devis_a = client.post(
        SIMULATIONS_URL, data=json.dumps(payload), headers=headers_a
    ).get_json()

    headers_b = auth_headers(client, "bintou@test.ci")
    response = client.get(f"{SIMULATIONS_URL}/{devis_a['id']}", headers=headers_b)

    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "FORBIDDEN"


def test_historique_ne_liste_que_ses_propres_devis(client):
    headers_a = auth_headers(client, "awa@test.ci")
    product_id = get_product_id(client, headers_a)
    payload = {"productId": product_id, "vehicle": vehicle_payload()}

    client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers_a)
    client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers_a)

    headers_b = auth_headers(client, "bintou@test.ci")
    client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers_b)

    liste_b = client.get(SIMULATIONS_URL, headers=headers_b).get_json()
    assert liste_b["total"] == 1


def test_historique_pagine(client):
    headers = auth_headers(client)
    product_id = get_product_id(client, headers)
    payload = {"productId": product_id, "vehicle": vehicle_payload()}

    for _ in range(5):
        client.post(SIMULATIONS_URL, data=json.dumps(payload), headers=headers)

    response = client.get(f"{SIMULATIONS_URL}?page=1&perPage=2", headers=headers)
    data = response.get_json()

    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["totalPages"] == 3


def test_simulation_introuvable(client):
    headers = auth_headers(client)
    response = client.get(
        f"{SIMULATIONS_URL}/00000000-0000-0000-0000-000000000000", headers=headers
    )
    assert response.status_code == 404