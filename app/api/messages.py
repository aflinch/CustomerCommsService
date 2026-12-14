"""Message send and notification history endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select

from app.auth import require_api_key
from app.db import DbSession
from app.models import Notification, Template
from app.queue.database import enqueue
from app.schemas import MessageCreate, NotificationRead
from app.services.renderer import MissingVariableError, render

router = APIRouter(
    prefix="/messages",
    tags=["messages"],
    dependencies=[Depends(require_api_key)],
)

notifications_router = APIRouter(
    prefix="/notifications",
    tags=["notifications"],
    dependencies=[Depends(require_api_key)],
)


@router.post("", response_model=NotificationRead, status_code=status.HTTP_201_CREATED)
def send_message(
    payload: MessageCreate,
    db: DbSession,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Notification:
    """Validate + render a message, then enqueue it for async delivery.

    Returns the notification in ``queued`` status. Reusing the same
    ``Idempotency-Key`` returns the original notification (no duplicate send).
    """
    if idempotency_key:
        existing = db.scalar(
            select(Notification).where(Notification.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return existing

    template = db.scalar(select(Template).where(Template.name == payload.template))
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    if template.channel != payload.channel.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Channel does not match template channel",
        )

    try:
        render(template.body, payload.vars)
    except MissingVariableError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    notification = Notification(
        idempotency_key=idempotency_key,
        template_id=template.id,
        channel=payload.channel.value,
        recipient=payload.to,
        variables=payload.vars,
    )
    db.add(notification)
    db.flush()
    enqueue(db, notification)
    db.commit()
    db.refresh(notification)
    return notification


@notifications_router.get("", response_model=list[NotificationRead])
def notification_history(
    db: DbSession,
    client_id: Annotated[str, Query(description="Recipient/client identifier")],
) -> list[Notification]:
    stmt = (
        select(Notification)
        .where(Notification.recipient == client_id)
        .order_by(Notification.created_at.desc())
    )
    return list(db.scalars(stmt).all())
