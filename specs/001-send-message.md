# Spec 001 — Send Message

**Status:** implemented (MVP)

## Goal
Send a templated message to a recipient through a channel, idempotently, and
record the attempt in the delivery audit trail.

## API contract

`POST /messages`

Headers:
- `Content-Type: application/json`
- `Idempotency-Key: <string>` (optional but recommended)
- `X-API-Key: <string>` (required when `API_KEY` is configured)

Body:
```json
{
  "template": "welcome",
  "channel": "email",
  "to": "ada@example.com",
  "vars": {"name": "Ada"}
}
```

Response `201 Created`:
```json
{
  "id": 1,
  "template_id": 1,
  "channel": "email",
  "recipient": "ada@example.com",
  "status": "sent",
  "error": null,
  "created_at": "...",
  "updated_at": "..."
}
```

## Acceptance criteria
- [x] Template is looked up by `name`; unknown template returns `404`.
- [x] `channel` must match the template's channel; mismatch returns `400`.
- [x] `{{ var }}` placeholders are rendered from `vars`.
- [x] Missing placeholder variable returns `422` with a descriptive message.
- [x] Reusing an `Idempotency-Key` returns the original notification, not a new send.
- [x] Successful send sets status `sent` and appends a `send` row to `delivery_log`.
- [x] Failed provider calls retry with exponential backoff, then set status `failed`.

## Edge cases
- Concurrent requests with the same idempotency key (unique constraint guards).
- Provider raises/returns failure on every attempt (exhausts retries).
- Unknown channel (handled by request validation; `422` for invalid enum).
