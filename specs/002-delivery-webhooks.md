# Spec 002 — Delivery Webhooks

**Status:** implemented (MVP)

## Goal
Accept provider delivery receipts and record them in an **append-only**
`delivery_log` so delivery history is auditable and idempotent.

## API contract

`POST /webhooks/{provider}`

Body:
```json
{
  "message_id": "provider-msg-123",
  "event_type": "delivered",
  "status": "delivered",
  "recipient": "ada@example.com"
}
```

Response `202 Accepted`:
```json
{"status": "recorded", "delivery_log_id": 42}
```

## Acceptance criteria
- [x] Each receipt appends a new `delivery_log` row (never updates prior rows).
- [x] Receipts are idempotent on `(provider, message_id, event_type)`; replays
      return `{"status": "duplicate"}` with the original log id.
- [x] When the originating notification is identifiable, its status is updated
      to the receipt status (`sent`, `delivered`, `failed`, `bounced`).
- [x] Unknown/unmatched `message_id` still records the receipt for auditing.

## Edge cases
- Duplicate webhook delivery from the provider.
- Out-of-order events (e.g. `delivered` before `sent`).
- Invalid status values are recorded but do not mutate notification status.
