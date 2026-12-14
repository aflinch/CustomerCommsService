"""Provider dispatch with retry/backoff and append-only audit logging."""

from __future__ import annotations

import logging
import time

from sqlalchemy.orm import Session

from app.models import DeliveryLog, Notification, NotificationStatus, utcnow
from app.providers import get_provider

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
BASE_BACKOFF_SECONDS = 0.1


def _record(
    db: Session,
    notification: Notification,
    *,
    provider: str,
    event_type: str,
    status: str,
    payload: dict,
    provider_message_id: str | None = None,
) -> None:
    """Append one delivery-audit row (never updated later)."""
    db.add(
        DeliveryLog(
            notification_id=notification.id,
            provider=provider,
            provider_message_id=provider_message_id,
            event_type=event_type,
            status=status,
            raw_payload=payload,
        )
    )


def dispatch(
    notification: Notification,
    *,
    body: str,
    subject: str | None,
    db: Session,
) -> Notification:
    """Send a rendered notification through its provider with retry + backoff.

    Each attempt is recorded in the append-only delivery log. On success the
    notification is marked ``sent``; after exhausting retries it is ``failed``.
    """
    provider = get_provider(notification.channel)
    delay = BASE_BACKOFF_SECONDS
    last_error: str | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        result = provider.send(to=notification.recipient, subject=subject, body=body)

        if result.ok:
            notification.status = NotificationStatus.sent.value
            notification.error = None
            notification.updated_at = utcnow()
            _record(
                db,
                notification,
                provider=result.provider,
                event_type="send",
                status=notification.status,
                payload={"attempt": attempt, "message_id": result.message_id},
                provider_message_id=result.message_id,
            )
            db.commit()
            db.refresh(notification)
            logger.info("notification %s sent via %s", notification.id, result.provider)
            return notification

        last_error = result.error
        _record(
            db,
            notification,
            provider=result.provider,
            event_type="send_failed",
            status="failed",
            payload={"attempt": attempt, "error": result.error},
        )
        db.commit()
        logger.warning(
            "notification %s attempt %s failed: %s", notification.id, attempt, result.error
        )
        if attempt < MAX_ATTEMPTS:
            time.sleep(delay)
            delay *= 2

    notification.status = NotificationStatus.failed.value
    notification.error = last_error
    notification.updated_at = utcnow()
    db.commit()
    db.refresh(notification)
    return notification
