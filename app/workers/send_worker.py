"""Background worker that drains the send-job queue."""

from __future__ import annotations

import logging
import time

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import Notification, NotificationStatus, Template, utcnow
from app.queue.database import claim_next, finish
from app.services.dispatch import dispatch
from app.services.renderer import MissingVariableError, render

logger = logging.getLogger(__name__)

def process_one(db: Session) -> bool:
    """Claim and process one queued send job.

    Returns True when a job was handled (so the caller can poll again
    immediately) and False when the queue was empty.
    """
    job = claim_next(db)
    if job is None:
        return False

    try:
        notification =  db.get(Notification, job.notification_id)
        if notification is None:
            finish(db, job, succeeded=False, error="notification not found")
            return True

        template = db.get(Template, notification.template_id)
        if template is None:
            notification.status = NotificationStatus.failed.value
            notification.error = "template not found"
            notification.updated_at = utcnow()
            db.commit()
            finish(db, job, succeeded=False, error="template not found")
            return True

        try:
            body = render(template.body, notification.variables or {})
        except MissingVariableError as exc:
            notification.status = NotificationStatus.failed.value
            notification.error = str(exc)
            notification.updated_at = utcnow()
            db.commit()
            finish(db, job, succeeded=False, error=str(exc))
            return True

        notification = dispatch(notification, body=body, subject=template.subject, db=db)
        succeeded = notification.status == NotificationStatus.sent.value
        finish(db, job, succeeded=succeeded, error=notification.error)
        return True
    except Exception as exc:
        logger.exception("Error processing send job %s", job.id)
        db.rollback()
        finish(db, job, succeeded=False, error=str(exc))
        return True

def run_forever(poll_interval: float = 1.0) -> None:
    """Poll the DB queue and process jobs until interrupted."""
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger.info("send worker started (poll_interval=%ss)", poll_interval)

    while True:
        with SessionLocal() as db:
            processed = process_one(db)
        if not processed:
            time.sleep(poll_interval)

if __name__ == "__main__":
    run_forever()
