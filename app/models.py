"""SQLAlchemy ORM models: templates, notifications, and the delivery audit log."""

from __future__ import annotations

import enum
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Channel(enum.StrEnum):
    email = "email"
    sms = "sms"
    push = "push"


class NotificationStatus(enum.StrEnum):
    queued = "queued"
    sent = "sent"
    delivered = "delivered"
    failed = "failed"
    bounced = "bounced"


class Template(Base):
    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    channel: Mapped[str] = mapped_column(String(16), index=True)
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    notifications: Mapped[list[Notification]] = relationship(back_populates="template")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    idempotency_key: Mapped[str | None] = mapped_column(
        String(255), unique=True, index=True, nullable=True
    )
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id"), index=True)
    channel: Mapped[str] = mapped_column(String(16), index=True)
    recipient: Mapped[str] = mapped_column(String(255), index=True)
    status: Mapped[str] = mapped_column(
        String(16), default=NotificationStatus.queued.value, index=True
    )
    variables: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    template: Mapped[Template] = relationship(back_populates="notifications")
    delivery_logs: Mapped[list[DeliveryLog]] = relationship(back_populates="notification")


class DeliveryLog(Base):
    """Append-only delivery audit trail.

    Rows are never updated or deleted; each provider event (send attempt,
    webhook receipt) adds a new row so history is fully auditable.
    """

    __tablename__ = "delivery_log"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "provider_message_id",
            "event_type",
            name="uq_delivery_event",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    notification_id: Mapped[int | None] = mapped_column(
        ForeignKey("notifications.id"), index=True, nullable=True
    )
    provider: Mapped[str] = mapped_column(String(64), index=True)
    provider_message_id: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    event_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), index=True)
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )

    notification: Mapped[Notification | None] = relationship(back_populates="delivery_logs")

class JobStatus(enum.StrEnum):
    """Lifecycle of a queued send job (separate from the notification's delivery status)."""

    queued = "queued"
    in_progress = "in_progress"
    done = "done"
    dead = "dead"

class SendJob(Base):
    """Durable unit of work claimed by the send worker.

    One job per notification reinforces idempotent sends (enforced by the
    enqueue path; a unique constraint can be added via a follow-up migration).
    """

    __tablename__ = "send_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    notification_id: Mapped[int] = mapped_column(
        ForeignKey("notifications.id"), index=True, nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default=JobStatus.queued.value, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
