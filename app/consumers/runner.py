"""RabbitMQ consumer entrypoint for payment events."""
from __future__ import annotations

import logging

from app.consumers.payment_events import handle_payment_event
from app.db import SessionLocal
from app.queue.rabbitmq import PAYMENT_EVENTS_QUEUE, consume

logger = logging.getLogger(__name__)

def _handle(event:dict) -> None:
    # Process a single queue message using a short-lived DB session.
    with SessionLocal() as db:
        notification = handle_payment_event(event, db)
    # Log the resulting notification ID for traceability.
    logger.info("payment event handled: nitification=%s", getattr(notification, "id", None))

def run() -> None:
    # Start the blocking consumer loop for the payment events queue.
    logger.info("payment consumer listening on %s", PAYMENT_EVENTS_QUEUE)
    consume(PAYMENT_EVENTS_QUEUE, _handle)

if __name__ == "__main__":
    # Configure basic logging when running this module as a script.
    logging.basicConfig(level=logging.INFO)
    run()
