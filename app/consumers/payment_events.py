"""Payment-events consumer.

Consumes ``payment.succeeded`` events from the queue and sends a receipt
notification. The transport (Kafka/RabbitMQ) is wired in a later iteration;
this module exposes the pure handler so it can be unit tested today.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification, Template
from app.services.dispatch import dispatch
from app.services.renderer import MissingVariableError, render

logger = logging.getLogger(__name__)

RECEIPT_TEMPLATE = "payment_receipt"


def handle_payment_event(event: dict, db: Session) -> Notification | None:
    """Handle a single payment event, returning the created notification (if any)."""
    if event.get("type") != "payment.succeeded":
        return None

    template = db.scalar(select(Template).where(Template.name == RECEIPT_TEMPLATE))
    if template is None:
        logger.warning("receipt template %r not found; skipping event", RECEIPT_TEMPLATE)
        return None

    recipient = event.get("customer_email")
    if not recipient:
        logger.warning("payment event missing customer_email; skipping")
        return None

    variables = {
        "name": event.get("customer_name", "customer"),
        "amount": str(event.get("amount", "")),
        "currency": event.get("currency", "USD"),
    }

    try:
        body = render(template.body, variables)
    except MissingVariableError as exc:
        logger.error("receipt template missing variable: %s", exc)
        return None

    notification = Notification(
        template_id=template.id,
        channel=template.channel,
        recipient=recipient,
        variables=variables,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)

    return dispatch(notification, body=body, subject=template.subject, db=db)
