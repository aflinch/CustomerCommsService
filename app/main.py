"""FastAPI application factory, router wiring, and startup/shutdown."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health, messages, reports, templates, webhooks
from app.config import get_settings
from app.db import Base, engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dev convenience: create tables on boot. Use Alembic for real migrations.
    Base.metadata.create_all(bind=engine)

    scheduler = None
    settings = get_settings()
    if settings.enable_scheduler:
        from app.jobs.daily_report import build_scheduler

        scheduler = build_scheduler()
        scheduler.start()
        logger.info("daily report scheduler started (%s)", settings.daily_report_cron)

    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    app = FastAPI(
        title="Customer Comms Service",
        version="0.1.0",
        description=(
            "Templated email/SMS/push messaging with idempotent sends, "
            "provider adapters, webhook receipts, and daily reporting."
        ),
        lifespan=lifespan,
    )

    app.include_router(health.router)
    app.include_router(templates.router)
    app.include_router(messages.router)
    app.include_router(messages.notifications_router)
    app.include_router(webhooks.router)
    app.include_router(reports.router)
    return app


app = create_app()
