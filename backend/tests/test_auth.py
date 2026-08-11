import json

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"
ME_URL = "/api/v1/auth/me"

VALID_PAYLOAD = {
    "first_name": "Awa",
    "last_name": "Kone",
    "email": "awa@test.ci",
    "password": "Motdepasse1",
}


def post_json(client, url, payload, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return client.post(url, data=json.dumps(payload), headers=headers)


# --- Inscription ---

def test_register_cree_un_compte(client):
    response = post_json(client, REGISTER_URL, VALID_PAYLOAD)
    assert response.status_code == 201

    data = response.get_json()
    assert data["user"]["email"] == "awa@test.ci"
    assert data["user"]["role"] == "AMAZONE"
    assert "accessToken" in data
    assert "refreshToken" in data


def test_register_ne_renvoie_jamais_le_mot_de_passe(client):
    response = post_json(client, REGISTER_URL, VALID_PAYLOAD)
    body = response.get_data(as_text=True)
    assert "Motdepasse1" not in body
    assert "password" not in response.get_json()["user"]


def test_register_refuse_email_duplique(client):
    post_json(client, REGISTER_URL, VALID_PAYLOAD)
    response = post_json(client, REGISTER_URL, VALID_PAYLOAD)

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "CONFLICT"


def test_register_normalise_email_en_minuscules(client):
    payload = {**VALID_PAYLOAD, "email": "AWA@TEST.CI"}
    post_json(client, REGISTER_URL, payload)
    response = post_json(client, REGISTER_URL, VALID_PAYLOAD)
    assert response.status_code == 409


def test_register_refuse_mot_de_passe_faible(client):
    payload = {**VALID_PAYLOAD, "password": "abc"}
    response = post_json(client, REGISTER_URL, payload)

    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert "password" in error["details"]


def test_register_refuse_email_invalide(client):
    payload = {**VALID_PAYLOAD, "email": "pas-un-email"}
    response = post_json(client, REGISTER_URL, payload)
    assert response.status_code == 422


def test_register_refuse_un_champ_role_injecte(client):
    """Tenter une escalade de privileges doit echouer, pas creer un compte."""
    payload = {**VALID_PAYLOAD, "role": "ADMIN"}
    response = post_json(client, REGISTER_URL, payload)

    assert response.status_code == 422
    assert "role" in response.get_json()["error"]["details"]


def test_register_force_le_role_amazone(client):
    """Le role est toujours AMAZONE a l'inscription."""
    response = post_json(client, REGISTER_URL, VALID_PAYLOAD)
    assert response.get_json()["user"]["role"] == "AMAZONE"


# --- Connexion ---

def test_login_reussi(client):
    post_json(client, REGISTER_URL, VALID_PAYLOAD)
    response = post_json(
        client, LOGIN_URL, {"email": "awa@test.ci", "password": "Motdepasse1"}
    )

    assert response.status_code == 200
    assert "accessToken" in response.get_json()


def test_login_refuse_mauvais_mot_de_passe(client):
    post_json(client, REGISTER_URL, VALID_PAYLOAD)
    response = post_json(
        client, LOGIN_URL, {"email": "awa@test.ci", "password": "Mauvais1234"}
    )

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_login_message_identique_si_email_inconnu(client):
    post_json(client, REGISTER_URL, VALID_PAYLOAD)

    mauvais_mdp = post_json(
        client, LOGIN_URL, {"email": "awa@test.ci", "password": "Mauvais1234"}
    )
    email_inconnu = post_json(
        client, LOGIN_URL, {"email": "inconnu@test.ci", "password": "Motdepasse1"}
    )

    assert mauvais_mdp.get_json()["error"]["message"] == (
        email_inconnu.get_json()["error"]["message"]
    )


# --- Routes protegees ---

def test_me_avec_token_valide(client):
    tokens = post_json(client, REGISTER_URL, VALID_PAYLOAD).get_json()
    response = client.get(
        ME_URL, headers={"Authorization": f"Bearer {tokens['accessToken']}"}
    )

    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "awa@test.ci"


def test_me_sans_token(client):
    assert client.get(ME_URL).status_code == 401


def test_me_avec_token_invalide(client):
    response = client.get(ME_URL, headers={"Authorization": "Bearer nimportequoi"})
    assert response.status_code == 422


# --- Refresh ---

def test_refresh_renvoie_un_nouveau_access_token(client):
    tokens = post_json(client, REGISTER_URL, VALID_PAYLOAD).get_json()
    response = client.post(
        REFRESH_URL, headers={"Authorization": f"Bearer {tokens['refreshToken']}"}
    )

    assert response.status_code == 200
    assert "accessToken" in response.get_json()


def test_refresh_refuse_un_access_token(client):
    tokens = post_json(client, REGISTER_URL, VALID_PAYLOAD).get_json()
    response = client.post(
        REFRESH_URL, headers={"Authorization": f"Bearer {tokens['accessToken']}"}
    )
    assert response.status_code == 422