from app.extensions import db
from app.models.base import UUIDMixin, TimestampMixin, UUID_TYPE


class Attestation(UUIDMixin, TimestampMixin, db.Model):
    __tablename__ = "attestations"

    subscription_id = db.Column(
        UUID_TYPE, db.ForeignKey("subscriptions.id"), unique=True, nullable=False
    )

    attestation_number = db.Column(db.String(50), unique=True, nullable=False)
    pdf_path = db.Column(db.String(500), nullable=True)
    qr_token = db.Column(db.String(100), unique=True, nullable=True)

    subscription = db.relationship("Subscription", back_populates="attestation")