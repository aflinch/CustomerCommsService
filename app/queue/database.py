"""DB-backed send-job queue: enqueue, claim, and finish operations."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import JobStatus, Notification, SendJob, utcnow


def enqueue(db: Session, notification: Notification) -> SendJob:
    """Persist a send job (called in the same transaction as the notification)."""
    job = SendJob(notification_id=notification.id, status=JobStatus.queued.value)
    db.add(job)
    return job


def claim_next(db: Session) -> SendJob | None:
    """Claim the oldest queued job and mark it in_progress."""
    job = db.scalar(
        select(SendJob)
        .where(SendJob.status == JobStatus.queued.value)
        .order_by(SendJob.id)
        .limit(1)
    )
    if job is None:
        return None
    job.status = JobStatus.in_progress.value
    job.attempts += 1
    job.updated_at = utcnow()
    db.commit()
    db.refresh(job)
    return job


def finish(db: Session, job: SendJob, *, succeeded: bool, error: str | None = None) -> None:
    """Mark the job as done or dead."""
    job.status = JobStatus.done.value if succeeded else JobStatus.dead.value
    job.last_error = error
    job.updated_at = utcnow()
    db.commit()
