import uuid
from datetime import datetime, timezone

from sqlalchemy import Uuid

from app.extensions import db

UUID_TYPE = Uuid(as_uuid=False)


def generate_uuid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


class UUIDMixin:
    id = db.Column(UUID_TYPE, primary_key=True, default=generate_uuid)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )