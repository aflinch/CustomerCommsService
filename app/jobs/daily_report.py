"""Daily delivery report: sent / delivered / failed / bounced by channel."""

from __future__ import annotations

import logging
from collections import Counter
from datetime import UTC, datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import Notification

logger = logging.getLogger(__name__)

REPORTED_STATUSES = ("sent", "delivered", "failed", "bounced")


def build_daily_report(db: Session) -> dict:
    """Aggregate notification statuses into per-channel and total counts."""
    by_channel: dict[str, dict[str, int]] = {}
    for notification in db.scalars(select(Notification)).all():
        counts = by_channel.setdefault(notification.channel, {s: 0 for s in REPORTED_STATUSES})
        if notification.status in counts:
            counts[notification.status] += 1

    totals: Counter[str] = Counter()
    for counts in by_channel.values():
        totals.update(counts)

    return {
        "generated_at": datetime.now(UTC),
        "by_channel": by_channel,
        "totals": dict(totals),
    }


def run_daily_report() -> dict:
    """Job entrypoint: build the report and log a summary."""
    with SessionLocal() as db:
        report = build_daily_report(db)
    logger.info("daily report: %s", report["totals"])
    return report


def build_scheduler() -> BackgroundScheduler:
    """Create (but do not start) a scheduler with the daily-report cron job."""
    settings = get_settings()
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_daily_report,
        CronTrigger.from_crontab(settings.daily_report_cron),
        id="daily_report",
        replace_existing=True,
    )
    return scheduler
