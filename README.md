# Action'Elles — API d'assurance automobile

Backend de la plateforme d'assurance automobile Action'Elles, pour NSIAGO'ASSUR.

L'API permet à une souscriptrice de simuler une prime d'assurance à partir des caractéristiques
de son véhicule, d'obtenir un devis ferme valable 14 jours, de souscrire un contrat, puis de
recevoir une attestation d'assurance au format PDF portant un code de vérification consultable
publiquement.

**Flask 3 · PostgreSQL 16 · SQLAlchemy 2 · JWT · 18 endpoints · 113 tests**

---

## Sommaire

- [Démarrage rapide](#démarrage-rapide)
- [Documentation interactive](#documentation-interactive)
- [Parcours complet en 6 appels](#parcours-complet-en-6-appels)
- [Architecture](#architecture)
- [Le moteur tarifaire](#le-moteur-tarifaire)
- [Tests](#tests)
- [Hypothèses retenues](#hypothèses-retenues)
- [Limites connues et perspectives](#limites-connues-et-perspectives)

---

## Démarrage rapide

### Prérequis

- Python 3.13 ou supérieur
- Docker et Docker Compose
- Git

### Installation

```bash
git clone <url-du-depot>
cd actionelles/backend

python -m venv venv
# Windows
.\venv\Scripts\Activate.ps1
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### Configuration

Copier le fichier d'exemple et générer les secrets :

```bash
cp .env.example .env
```

```bash
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))"
```

Reporter les deux valeurs dans `.env`. Elles doivent être **différentes** : si l'une est
compromise, l'autre reste valable.

```
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/actionelles
SECRET_KEY=...
JWT_SECRET_KEY=...
JWT_ACCESS_TOKEN_EXPIRES=900
JWT_REFRESH_TOKEN_EXPIRES=2592000
ATTESTATION_STORAGE_DIR=instance/attestations
PUBLIC_BASE_URL=http://localhost:5000
```

> Le port **5433** est volontaire : il évite le conflit avec une installation PostgreSQL locale
> occupant déjà le port 5432.

### Base de données

```bash
docker compose up -d --wait
flask --app run.py db upgrade
flask --app run.py seed
```

La commande `seed` est idempotente : elle insère les catégories de véhicules, les six garanties
et les quatre formules, sans doublon si elle est relancée.

### Compte administrateur

```bash
flask --app run.py create-admin
```

La commande demande l'adresse, le nom et le mot de passe (saisi masqué, avec confirmation). Si le
compte existe déjà, il est promu au rôle `ADMIN` au lieu d'échouer.

```bash
flask --app run.py list-admins
```

### Lancer

```bash
python run.py
```

L'API répond sur `http://127.0.0.1:5000/api/v1`. Vérification :

```bash
curl http://127.0.0.1:5000/api/v1/health
```

---

## Documentation interactive

**Swagger UI : http://127.0.0.1:5000/docs**

Spécification OpenAPI 3.0 brute : `/api/v1/openapi.json`

La spécification est **générée depuis les schémas marshmallow de validation**, et non rédigée à
la main. Un champ renommé dans un schéma se reflète immédiatement dans la documentation : le
contrat d'interface publié ne peut pas diverger du contrat réellement appliqué.

Pour essayer l'API depuis l'interface :

1. Exécuter `POST /auth/register` et copier le champ `accessToken` de la réponse
2. Cliquer sur **Authorize** en haut à droite, coller le jeton
3. Tous les endpoints protégés deviennent utilisables

> Si le navigateur propose de traduire la page, refuser : la traduction automatique renomme les
> champs techniques (`attestationNumber` devient « Numéro d'attestation ») et rend la
> documentation trompeuse.

---

## Parcours complet en 6 appels

| Étape | Endpoint | Rôle |
|---|---|---|
| 1 | `POST /auth/register` | Public |
| 2 | `GET /products` | Souscriptrice |
| 3 | `POST /simulations` | Souscriptrice |
| 4 | `POST /subscriptions` | Souscriptrice |
| 5 | `POST /subscriptions/{id}/validate` | Administrateur |
| 6 | `POST /subscriptions/{id}/attestation` | Administrateur |

Le PDF se télécharge ensuite via `GET /subscriptions/{id}/attestation/pdf`, et le code imprimé
sur l'attestation pointe vers `GET /attestations/verify/{token}`, accessible **sans
authentification**.

### Les 18 endpoints

| Méthode | Chemin | Accès |
|---|---|---|
| GET | `/health` | Public |
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |
| POST | `/auth/refresh` | Refresh token |
| GET | `/auth/me` | Authentifié |
| GET | `/products` | Authentifié |
| POST | `/simulations` | Authentifié |
| GET | `/simulations` | Authentifié |
| GET | `/simulations/{id}` | Propriétaire |
| POST | `/subscriptions` | Authentifié |
| GET | `/subscriptions` | Propriétaire ou admin |
| GET | `/subscriptions/{id}` | Propriétaire ou admin |
| GET | `/subscriptions/status/{id}` | Propriétaire ou admin |
| POST | `/subscriptions/{id}/validate` | **Admin** |
| POST | `/subscriptions/{id}/attestation` | **Admin** |
| GET | `/subscriptions/{id}/attestation` | Propriétaire ou admin |
| GET | `/subscriptions/{id}/attestation/pdf` | Propriétaire ou admin |
| GET | `/attestations/verify/{token}` | **Public** |

---

## Architecture

```
backend/
├── app/
│   ├── api/              Routes HTTP — validation, délégation, sérialisation
│   │   ├── auth/         Inscription, connexion, jetons
│   │   ├── products/     Formules
│   │   ├── simulations/  Devis
│   │   ├── subscriptions/ Contrats et attestations
│   │   ├── attestations/ Vérification publique
│   │   ├── docs.py       Swagger UI et spécification
│   │   └── health.py
│   ├── core/             Erreurs, hachage Argon2, décorateur RBAC
│   ├── domain/           Règles métier pures — sans Flask ni SQLAlchemy
│   │   ├── pricing/      Barème RC, âge du véhicule, moteur de calcul
│   │   ├── subscriptions/ Références, période de couverture
│   │   └── attestations/  Numérotation, jeton QR, rendu PDF
│   ├── models/           9 modèles SQLAlchemy
│   ├── schemas/          Validation marshmallow (entrées et sorties)
│   ├── services/         Orchestration, transactions, contrôles d'accès
│   ├── cli.py            Commandes create-admin, list-admins
│   ├── config.py         Configurations dev / test
│   ├── openapi.py        Génération de la spécification
│   └── seeds.py          Données de référence
├── migrations/           Alembic
├── tests/                113 tests
└── docker-compose.yml    PostgreSQL 16
```

### Le principe directeur

Les règles métier vivent dans `app/domain/`, qui **n'importe ni Flask ni SQLAlchemy**. Le moteur
tarifaire reçoit des dataclasses et retourne des dataclasses ; le générateur PDF reçoit une
dataclass et écrit un fichier. Conséquences concrètes :

- le calcul de prime est testable sans base de données ni serveur ;
- une modification du barème n'oblige à toucher aucune route ;
- le moteur est réutilisable dans un script de traitement par lots.

Les routes ne contiennent **aucune** règle métier : elles valident l'entrée, appellent un service,
sérialisent la sortie.

### Choix techniques notables

**Décimales, jamais de flottants.** Tous les montants sont manipulés en `Decimal` et arrondis en
`ROUND_HALF_UP`. Un flottant introduirait des écarts d'un franc sur des sommes qui doivent être
exactes.

**Le prix du devis est figé.** Le détail du calcul, garantie par garantie, est stocké en JSON
dans `price_breakdown` à la création du devis. La souscription **recopie** ce prix, elle ne le
recalcule pas : si un taux change entre la simulation et la souscription, la souscriptrice paie
le prix qui lui a été annoncé.

**Une seule transaction pour la souscription.** La souscription, le véhicule et la personne
assurée sont écrits dans une transaction unique, avec passage simultané du devis en `CONVERTED`.
Si une étape échoue, rien n'est écrit : ni contrat orphelin, ni devis converti sans contrat. Un
test dédié provoque volontairement l'échec et vérifie qu'aucune ligne ne subsiste.

**Deux systèmes d'identifiants, pour deux usages.** Les références de devis sont **aléatoires**
(`QT` + 12 caractères tirés par `secrets`) pour être imprévisibles ; les références de contrat et
les numéros d'attestation sont **séquentiels** (`SUB-2026-000001`, `ATT-2026-000001`) pour être
auditables. Le jeton du code de vérification est aléatoire sur 24 octets : sans cela, un tiers
pourrait énumérer toutes les attestations émises en incrémentant un compteur.

**Le fichier est écrit avant la ligne en base.** Une transaction SQL ne peut pas englober une
écriture disque. L'attestation est donc générée d'abord, puis enregistrée ; si l'enregistrement
échoue, le fichier est supprimé. L'ordre inverse produirait une ligne en base pointant vers un
fichier inexistant — un document que l'API prétend posséder sans pouvoir le fournir.

**Seul le nom de fichier est stocké**, pas le chemin complet. Le stockage peut ainsi être déplacé
(conteneur, autre machine) sans rendre illisibles les attestations déjà émises.

### Sécurité

| Mesure | Mise en œuvre |
|---|---|
| Mots de passe | Argon2 (`argon2-cffi`), jamais en clair ni réversible |
| Jetons | JWT HS256, clé de 32 octets ; access 15 min, refresh 30 jours |
| Rôles | `AMAZONE` / `ADMIN`, décorateur `@role_required` |
| Élévation de privilège | Le rôle est **forcé** à `AMAZONE` à l'inscription, jamais lu depuis la requête |
| Énumération de comptes | Message d'erreur identique que l'adresse soit inconnue ou le mot de passe faux |
| Accès horizontal | Chaque lecture vérifie la propriété de la ressource ; testé explicitement |
| Injection de données | Les champs inconnus sont rejetés (422) — un `price` envoyé par le client échoue |
| Fuite par sérialisation | Les mots de passe sont `load_only` ; le chemin des PDF n'est jamais exposé |
| Vérification publique | Nom de famille masqué (« Awa K. »), ni téléphone ni numéro de pièce d'identité |

---

## Le moteur tarifaire

### Responsabilité civile — barème par puissance fiscale

| Puissance fiscale | Prime annuelle (FCFA) |
|---|---|
| 2 CV | 37 601 |
| 3 à 6 CV | 45 181 |
| 7 à 10 CV | 51 078 |
| 11 à 14 CV | 65 677 |
| 15 à 23 CV | 86 456 |
| 24 CV et plus | 104 143 |

### Garanties optionnelles

| Garantie | Calcul | Âge maximum du véhicule |
|---|---|---|
| Dommages | 2,60 % de la valeur neuve | 5 ans |
| Tierce collision | 1,65 % de la valeur neuve | 8 ans |
| Tierce plafonnée | max(4,20 % de la valeur, 100 000) | 10 ans |
| Vol | 0,14 % de la valeur vénale | — |
| Incendie | 0,15 % de la valeur vénale | — |

Une garantie dont la limite d'âge est dépassée est **exclue du calcul**, et le motif de
l'exclusion est conservé dans `price_breakdown`. Elle ne figure pas sur l'attestation : mentionner
une garantie non couverte sur un document opposable serait une fausse déclaration.

### Formules

| Formule | Garanties |
|---|---|
| Papillon | RC + Dommages + Vol |
| Douby | RC + Dommages + Tierce collision |
| Douyou | RC + Dommages + Tierce collision + Incendie |
| Toutourisquou | Les six garanties |

### Exemple vérifiable

Véhicule de 6 CV, catégorie 201, première mise en circulation en mai 2024, valeur neuve
15 000 000 FCFA, valeur vénale 12 000 000 FCFA, formule Papillon :

| Ligne | Calcul | Montant |
|---|---|---|
| Responsabilité civile | barème 3-6 CV | 45 181 |
| Dommages | 2,60 % × 15 000 000 | 390 000 |
| Vol | 0,14 % × 12 000 000 | 16 800 |
| **Total** | | **451 981** |

Ce calcul est couvert par un test automatisé (`test_papillon_calcule_rc_dommages_vol`), ce qui
garantit qu'il ne peut pas dériver silencieusement.

---

## Tests

```bash
pytest              # 113 tests
pytest -v           # détail test par test
pytest --cov=app    # couverture, si pytest-cov est installé
```

Les tests utilisent une base SQLite en mémoire, recréée et alimentée pour chaque test. Aucune
dépendance à PostgreSQL, aucun état partagé : l'ordre d'exécution n'a pas d'incidence.

### Ce qui est couvert

| Fichier | Objet |
|---|---|
| `test_rc_tariff.py` | Les six tranches du barème, y compris les bornes, et le refus des puissances hors barème |
| `test_pricing_engine.py` | Calcul de l'âge du véhicule aux dates limites, refus des dates futures, les six garanties, exclusions par ancienneté |
| `test_auth.py` | Inscription, doublon d'adresse, force du mot de passe, normalisation de l'adresse, **refus de l'injection de rôle**, message de connexion indifférencié, renouvellement de jeton |
| `test_simulations.py` | Format et unicité des références, expiration à J+14, exactitude du calcul de bout en bout, **contrôle d'accès horizontal**, pagination |
| `test_subscriptions.py` | Références séquentielles, recopie du prix, refus de double souscription et de devis expiré, **rollback vérifié**, RBAC de la validation |
| `test_attestations.py` | Période de couverture, refus d'émission sur un contrat non validé, idempotence, **contenu réel du PDF extrait et vérifié**, masquage des données à la vérification publique, attestation authentique mais périmée |

Les tests mis en évidence sont ceux qui protègent une propriété critique : un contrôle d'accès,
une transaction atomique, ou l'absence d'une fuite de données.

Aucun avertissement n'est émis à l'exécution. C'est délibéré : une sortie propre rend visible la
première régression, ce qu'une sortie bruitée ne permet pas.

---

## Hypothèses retenues

Certaines règles n'étaient pas précisées dans le document de spécification. Elles ont été
tranchées pour permettre l'avancement, et sont documentées ici plutôt que dissimulées. Chacune est
isolée dans un module dédié, donc modifiable sans effet de bord.

| Sujet | Hypothèse retenue | Où la modifier |
|---|---|---|
| Durée du contrat | 12 mois fermes ; pas de fractionnement | `domain/subscriptions/coverage.py` |
| Date d'effet | Le jour de la validation par l'administrateur, considérant qu'un dossier non contrôlé n'engage pas l'assureur | `services/subscription_service.py` |
| Validité du devis | 14 jours | `domain/pricing/reference.py` |
| Barème RC | Le barème par puissance fiscale s'applique aux quatre catégories, faute de barème différencié fourni | `domain/pricing/rc_tariff.py` |
| Nature des montants | Les montants du barème sont traités comme le montant final payé, sans taxes ni frais additionnels | `domain/pricing/engine.py` |
| Cumul de garanties | Les compositions de formules sont appliquées telles que spécifiées, y compris Dommages avec Tierce collision | `seeds.py` |
| Paiement | Hors périmètre ; le statut `VALIDATED` traduit un contrôle de dossier, non un encaissement | — |
| Unicité du véhicule | Une même immatriculation peut faire l'objet de plusieurs contrats ; le contrôle est laissé à l'agent | — |
| Éligibilité | L'inscription est ouverte ; l'appartenance au programme n'est pas vérifiée | — |
| Modèle d'attestation | Gabarit conçu par déduction, en l'absence de modèle imposé | `domain/attestations/pdf.py` |

### Un écart relevé dans la spécification

Le document de référence indique **390 601 FCFA** pour un véhicule de 6 CV d'une valeur neuve de
15 000 000 FCFA sur 12 mois. En appliquant le barème fourni, le calcul donne **451 981 FCFA** pour
la formule Papillon.

Toutes les combinaisons de garanties ont été vérifiées : **aucune ne produit 390 601**. Le montant
est proche de 390 000 (garantie Dommages seule) avec un écart de 601 FCFA que le barème
n'explique pas — ni la RC (45 181), ni le Vol (16 800), ni l'Incendie (18 000).

L'implémentation applique donc le barème, chaque ligne du calcul étant justifiable et conservée
dans `price_breakdown`. Une demande de clarification a été adressée sur ce point, ainsi que sur
la question des taxes et frais, qui pourrait expliquer un montant non arrondi.

---

## Limites connues et perspectives

Ces limites sont assumées. Pour chacune, la solution qui serait retenue en production.

| Limite | Conséquence | Solution en production |
|---|---|---|
| Stockage des PDF sur disque local | Ne fonctionne pas sur plusieurs instances : l'instance recevant la requête n'a pas nécessairement le fichier | Stockage objet (S3, MinIO). Seul le nom de fichier étant en base, la migration est transparente |
| Références séquentielles calculées par `MAX() + 1` | Deux souscriptions simultanées peuvent viser le même numéro ; la contrainte d'unicité l'attrape et le code réessaie | Séquence PostgreSQL. Écartée ici car indisponible sur le SQLite des tests |
| Aucune révocation de jeton | Retirer un rôle ne prend effet qu'à l'expiration de l'access token, soit jusqu'à 15 minutes | Liste de révocation en Redis, vérifiée à chaque requête |
| Pas de limitation de débit | Les tentatives de connexion ne sont pas plafonnées ; Argon2 en limite le rendement sans l'empêcher | `Flask-Limiter`, plafond par adresse IP et par compte |
| Pas de journal d'audit | L'auteur d'une validation n'est pas enregistré | Table d'événements horodatés avec l'identité de l'auteur |
| Gabarit PDF sur une page | Au-delà de huit garanties, la mise en page déborderait | Pagination automatique, ou passage à un gabarit HTML |
| CORS non configuré | Un client web hébergé sur un autre domaine serait bloqué | `Flask-CORS`, liste blanche d'origines |
| Expiration des devis | Un devis n'est marqué `EXPIRED` qu'à la tentative de souscription | Tâche planifiée quotidienne |

### Suites fonctionnelles

Non implémentées, par choix de périmètre :

- **Paiement de la prime** — dépend du moyen retenu (Mobile Money, agence)
- **Résiliation et avenants** — le statut `CANCELLED` existe en base, sans endpoint associé
- **Renouvellement** à l'échéance
- **Notifications** par SMS ou courriel à la validation
- **Réémission ou révocation** d'attestation
- **Application mobile** React Native, consommant cette API

### Environnement

Le développement a été mené sous Python 3.14 en version bêta, les dépendances disposant de
paquets pré-compilés pour cette version. Un déploiement en production s'appuierait sur Python
3.13, dernière version stable ; aucune fonctionnalité spécifique à la 3.14 n'est utilisée.

---

## Commandes utiles

```bash
# Migrations
flask --app run.py db migrate -m "description"
flask --app run.py db upgrade

# Lister toutes les routes
flask --app run.py routes

# Données de référence
flask --app run.py seed

# Administration
flask --app run.py create-admin
flask --app run.py list-admins

# Base de données
docker compose up -d --wait
docker compose stop
docker exec -it actionelles_db psql -U postgres -d actionelles
```
