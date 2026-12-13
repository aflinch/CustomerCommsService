# Spec 003 — Daily Report

**Status:** implemented (MVP)

## Goal
Produce a daily delivery report summarizing `sent / delivered / failed /
bounced` counts by channel, both on demand and on a schedule.

## API contract

`POST /reports/daily` (requires `X-API-Key` when configured)

Response `200 OK`:
```json
{
  "generated_at": "2026-12-12T06:00:00Z",
  "by_channel": {
    "email": {"sent": 10, "delivered": 8, "failed": 1, "bounced": 1}
  },
  "totals": {"sent": 10, "delivered": 8, "failed": 1, "bounced": 1}
}
```

## Acceptance criteria
- [x] Counts notifications by channel and by status.
- [x] Includes zero-valued statuses for every channel that has activity.
- [x] Totals aggregate across channels.
- [x] A scheduled job runs on `DAILY_REPORT_CRON` when `ENABLE_SCHEDULER=true`.

## Edge cases
- No notifications yet → empty `by_channel`, empty `totals`.
- Channels with only non-reportable statuses (e.g. `queued`) → zero counts.
