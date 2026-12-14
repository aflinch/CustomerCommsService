"""Reporting endpoints (daily delivery report)."""

from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.db import DbSession
from app.jobs.daily_report import build_daily_report
from app.schemas import DailyReport

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    dependencies=[Depends(require_api_key)],
)


@router.post("/daily", response_model=DailyReport)
def daily_report(db: DbSession) -> dict:
    """Build the on-demand daily delivery report by channel."""
    return build_daily_report(db)
