"""Provider delivery-receipt webhook endpoint."""

from fastapi import APIRouter, status
from sqlalchemy import select

from app.db import DbSession
from app.models import DeliveryLog, Notification
from app.schemas import WebhookEvent

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

_VALID_STATUSES = {"sent", "delivered", "failed", "bounced"}


@router.post("/{provider}", status_code=status.HTTP_202_ACCEPTED)
def receive_webhook(provider: str, event: WebhookEvent, db: DbSession) -> dict:
    """Record a provider delivery receipt into the append-only delivery log.

    Idempotent: replaying the same (provider, message_id, event_type) is a no-op.
    """
    existing = db.scalar(
        select(DeliveryLog).where(
            DeliveryLog.provider == provider,
            DeliveryLog.provider_message_id == event.message_id,
            DeliveryLog.event_type == event.event_type,
        )
    )
    if existing is not None:
        return {"status": "duplicate", "delivery_log_id": existing.id}

    notification = db.scalar(
        select(Notification)
        .join(DeliveryLog, DeliveryLog.notification_id == Notification.id)
        .where(DeliveryLog.provider_message_id == event.message_id)
        .limit(1)
    )

    log = DeliveryLog(
        notification_id=notification.id if notification else None,
        provider=provider,
        provider_message_id=event.message_id,
        event_type=event.event_type,
        status=event.status,
        raw_payload=event.model_dump(),
    )
    db.add(log)

    if notification is not None and event.status in _VALID_STATUSES:
        notification.status = event.status

    db.commit()
    db.refresh(log)
    return {"status": "recorded", "delivery_log_id": log.id}
