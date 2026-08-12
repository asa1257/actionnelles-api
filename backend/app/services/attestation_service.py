from datetime import date
from decimal import Decimal
from pathlib import Path

from flask import current_app
from sqlalchemy import func

from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.domain.attestations.pdf import AttestationData, render_attestation_pdf
from app.domain.attestations.reference import (
    build_attestation_number,
    extract_sequence,
    generate_qr_token,
    number_prefix_for_year,
)
from app.extensions import db
from app.models import (
    Attestation,
    Subscription,
    SubscriptionStatus,
    User,
    UserRole,
)


def _is_admin(user_id: str) -> bool:
    user = db.session.get(User, user_id)
    return user is not None and user.role == UserRole.ADMIN.value


def _project_root() -> Path:
    """Racine de backend/ : app.root_path pointe sur backend/app."""
    return Path(current_app.root_path).parent


def _storage_dir() -> Path:
    configured = Path(current_app.config["ATTESTATION_STORAGE_DIR"])
    if not configured.is_absolute():
        configured = _project_root() / configured
    return configured


def _verification_url(token: str) -> str:
    base = current_app.config["PUBLIC_BASE_URL"].rstrip("/")
    prefix = current_app.config["API_PREFIX"]
    return f"{base}{prefix}/attestations/verify/{token}"


def _next_number(year: int) -> str:
    prefix = number_prefix_for_year(year)
    last = (
        db.session.query(func.max(Attestation.attestation_number))
        .filter(Attestation.attestation_number.like(f"{prefix}%"))
        .scalar()
    )
    sequence = extract_sequence(last) + 1 if last else 1
    return build_attestation_number(year, sequence)


def _included_guarantee_names(subscription: Subscription) -> list[str]:
    """Seules les garanties reellement couvertes figurent sur l'attestation."""
    breakdown = subscription.simulation.price_breakdown or {}
    return [
        line["name"] for line in breakdown.get("lines", []) if line.get("included")
    ]


def _full_address(insured) -> str | None:
    parts = [insured.address, insured.city]
    return ", ".join(part for part in parts if part) or None

def issue_attestation(subscription_id: str) -> Attestation:
    subscription = db.session.get(Subscription, subscription_id)

    if subscription is None:
        raise NotFoundError("Souscription introuvable.")

    if subscription.attestation is not None:
        return subscription.attestation

    if subscription.status != SubscriptionStatus.VALIDATED.value:
        raise ConflictError(
            "L'attestation ne peut etre emise que sur une souscription validee."
        )

    if subscription.coverage_start_date is None or subscription.coverage_end_date is None:
        raise ConflictError("La periode de couverture n'est pas definie.")

    insured = subscription.insured_person
    vehicle = subscription.vehicle
    simulation = subscription.simulation

    number = _next_number(date.today().year)
    token = generate_qr_token()

    data = AttestationData(
        attestation_number=number,
        subscription_reference=subscription.subscription_reference,
        product_name=simulation.product.name,
        insured_full_name=f"{insured.first_name} {insured.last_name.upper()}",
        insured_phone=insured.phone,
        insured_identity_number=insured.identity_number,
        insured_address=_full_address(insured),
        registration_number=vehicle.registration_number,
        category_code=vehicle.category_code,
        fiscal_power=simulation.fiscal_power,
        first_registration_date=vehicle.first_registration_date,
        coverage_start_date=subscription.coverage_start_date,
        coverage_end_date=subscription.coverage_end_date,
        price=Decimal(subscription.price),
        guarantees=_included_guarantee_names(subscription),
        verification_url=_verification_url(token),
        issued_on=date.today(),
    )

    file_name = f"{number}.pdf"
    file_path = _storage_dir() / file_name
    render_attestation_pdf(data, file_path)

    attestation = Attestation(
        subscription_id=subscription.id,
        attestation_number=number,
        pdf_path=file_name,
        qr_token=token,
    )
    db.session.add(attestation)

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        file_path.unlink(missing_ok=True)
        raise

    return attestation


def get_attestation(user_id: str, subscription_id: str) -> Attestation:
    subscription = db.session.get(Subscription, subscription_id)

    if subscription is None:
        raise NotFoundError("Souscription introuvable.")

    if subscription.user_id != user_id and not _is_admin(user_id):
        raise ForbiddenError("Vous n'avez pas acces a cette souscription.")

    if subscription.attestation is None:
        raise NotFoundError("Aucune attestation n'a encore ete emise.")

    return subscription.attestation


def attestation_file_path(attestation: Attestation) -> Path:
    stored = Path(attestation.pdf_path)

    if stored.is_absolute():
        path = stored
    elif stored.parent == Path("."):
        path = _storage_dir() / stored
    else:
        path = _project_root() / stored

    if not path.exists():
        raise NotFoundError("Le fichier de l'attestation est introuvable.")

    return path


def _masked_name(first_name: str, last_name: str) -> str:
    initial = f"{last_name[0].upper()}." if last_name else ""
    return f"{first_name} {initial}".strip()


def verify_attestation(token: str) -> dict:
    """Verification publique par QR code. Aucune authentification requise."""
    attestation = Attestation.query.filter_by(qr_token=token).first()

    if attestation is None:
        raise NotFoundError("Attestation introuvable.")

    subscription = attestation.subscription
    insured = subscription.insured_person
    today = date.today()

    is_valid = (
        subscription.status == SubscriptionStatus.VALIDATED.value
        and subscription.coverage_start_date is not None
        and subscription.coverage_start_date <= today <= subscription.coverage_end_date
    )

    return {
        "valid": is_valid,
        "attestationNumber": attestation.attestation_number,
        "subscriptionReference": subscription.subscription_reference,
        "insuredName": _masked_name(insured.first_name, insured.last_name),
        "registrationNumber": subscription.vehicle.registration_number,
        "productName": subscription.simulation.product.name,
        "coverageStartDate": subscription.coverage_start_date.isoformat(),
        "coverageEndDate": subscription.coverage_end_date.isoformat(),
    }