from datetime import date ,timezone

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from app.domain.subscriptions.coverage import compute_coverage_period

from app.core.errors import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.domain.subscriptions.reference import (
    build_subscription_reference,
    extract_sequence,
    reference_prefix_for_year,
)
from app.extensions import db
from app.models import (
    InsuredPerson,
    Simulation,
    SimulationStatus,
    Subscription,
    SubscriptionStatus,
    User,
    UserRole,
    Vehicle,
    utcnow,
)

MAX_REFERENCE_ATTEMPTS = 5


def _as_aware(value):
    """SQLite renvoie des datetimes naifs : on les considere comme UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _is_admin(user_id: str) -> bool:
    user = db.session.get(User, user_id)
    return user is not None and user.role == UserRole.ADMIN.value


def _next_reference(year: int) -> str:
    prefix = reference_prefix_for_year(year)
    last = (
        db.session.query(func.max(Subscription.subscription_reference))
        .filter(Subscription.subscription_reference.like(f"{prefix}%"))
        .scalar()
    )
    sequence = extract_sequence(last) + 1 if last else 1
    return build_subscription_reference(year, sequence)


def _is_reference_conflict(exc: IntegrityError) -> bool:
    return "subscription_reference" in str(exc.orig)


def create_subscription(user_id: str, data: dict) -> Subscription:
    simulation = db.session.get(Simulation, data["simulationId"])

    if simulation is None:
        raise NotFoundError("Devis introuvable.")

    if simulation.user_id != user_id:
        raise ForbiddenError("Ce devis ne vous appartient pas.")

    if simulation.status == SimulationStatus.CONVERTED.value:
        raise ConflictError("Ce devis a deja fait l'objet d'une souscription.")

    if _as_aware(simulation.expires_at) <= utcnow():
        simulation.status = SimulationStatus.EXPIRED.value
        db.session.commit()
        raise ConflictError("Ce devis a expire. Relancez une simulation.")

    if simulation.status != SimulationStatus.VALID.value:
        raise ConflictError("Ce devis n'est plus utilisable.")

    vehicle_input = data.get("vehicle") or {}
    insured_input = data["insuredPerson"]

    for attempt in range(MAX_REFERENCE_ATTEMPTS):
        subscription = Subscription(
            simulation_id=simulation.id,
            user_id=user_id,
            subscription_reference=_next_reference(utcnow().year),
            status=SubscriptionStatus.PENDING.value,
            price=simulation.calculated_price,
        )

        subscription.vehicle = Vehicle(
            first_registration_date=simulation.first_registration_date,
            registration_number=simulation.registration_number,
            category_code=simulation.category_code,
            color=vehicle_input.get("color"),
            seats=vehicle_input.get("seats"),
            doors=vehicle_input.get("doors"),
        )

        subscription.insured_person = InsuredPerson(
            first_name=insured_input["firstName"].strip(),
            last_name=insured_input["lastName"].strip(),
            phone=insured_input["phone"].strip(),
            address=insured_input.get("address"),
            city=insured_input.get("city"),
            identity_number=insured_input["identityNumber"].strip(),
        )

        simulation.status = SimulationStatus.CONVERTED.value

        db.session.add(subscription)

        try:
            db.session.commit()
            return subscription
        except IntegrityError as exc:
            db.session.rollback()
            if not _is_reference_conflict(exc):
                raise
            if attempt == MAX_REFERENCE_ATTEMPTS - 1:
                raise ConflictError(
                    "Impossible d'attribuer une reference de souscription. Reessayez."
                )

    raise ConflictError("Impossible d'enregistrer la souscription.")


def get_subscription(user_id: str, subscription_id: str) -> Subscription:
    subscription = db.session.get(Subscription, subscription_id)

    if subscription is None:
        raise NotFoundError("Souscription introuvable.")

    if subscription.user_id != user_id and not _is_admin(user_id):
        raise ForbiddenError("Vous n'avez pas acces a cette souscription.")

    return subscription


def list_subscriptions(user_id: str, page: int = 1, per_page: int = 20):
    query = Subscription.query

    if not _is_admin(user_id):
        query = query.filter_by(user_id=user_id)

    return query.order_by(Subscription.created_at.desc()).paginate(
        page=page, per_page=min(per_page, 100), error_out=False
    )


def validate_subscription(subscription_id: str) -> Subscription:
    """Reservee aux administrateurs : passe la souscription en VALIDATED."""
    subscription = db.session.get(Subscription, subscription_id)

    if subscription is None:
        raise NotFoundError("Souscription introuvable.")

    if subscription.status == SubscriptionStatus.CANCELLED.value:
        raise ConflictError("Une souscription annulee ne peut pas etre validee.")

    if subscription.status == SubscriptionStatus.VALIDATED.value:
        return subscription

    if subscription.coverage_start_date is None:
        start, end = compute_coverage_period(date.today())
        subscription.coverage_start_date = start
        subscription.coverage_end_date = end

    subscription.status = SubscriptionStatus.VALIDATED.value
    db.session.commit()

    return subscription