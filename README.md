# Customer Comms Service (Python + FastAPI)

A small, doable **Python/FastAPI** project built to exercise the requirements of
the **Self Financial "Platform Teams"** role: reliable backend services and APIs
for payments, reporting, and customer messaging, with heavy **third-party
integration**, auditable data-driven workflows, and scheduled reporting.

The service manages notification templates, sends **email / SMS / push**
messages through pluggable provider adapters, records an **append-only delivery
audit trail**, consumes **payment events** to send receipts, and runs a **daily
reporting job**. It is scoped so one engineer can ship a working MVP in a few
weekends while touching every relevant technology in the posting.

---

## Why this project (maps to the job)

| Posting requirement | Where it shows up here |
|---|---|
| Python, Flask/FastAPI | FastAPI app with typed routes + Pydantic |
| REST APIs | Template + send + history endpoints |
| PostgreSQL/MySQL + SQL design | Schema, indexes, append-only audit table |
| Third-party integrations | Provider adapters (SES/Twilio/SendGrid), retries, webhooks |
| Data-driven workflows (accuracy/auditability) | Idempotent sends + delivery ledger |
| Payments / reporting / messaging | Payment-event receipts + daily delivery report |
| Batch jobs / scheduled processes | Scheduled daily report job |
| Data pipelines | Event → send → delivery-receipt pipeline |
| Testing, security, performance | Pytest, API-key auth, indexes, integration tests |
| AWS / Docker / queues | Dockerized; queue/worker; AWS deploy path (stretch) |
| Agentic engineering tools | `AGENTS.md` + `/specs` spec-driven workflow |

---

## Architecture

```
        ┌──────────────────────────────────────────────┐
 Client→│  FastAPI REST API                             │
 (JSON) │  /templates  /messages  /notifications        │
        │  /webhooks/{provider}  /reports/daily         │
        └───────────────┬──────────────────────────────┘
                        │  persist Notification(queued)
                        │  + enqueue SendJob
             ┌──────────▼───────────┐
             │  PostgreSQL / SQLite  │
             │  templates,           │
             │  notifications,       │
             │  delivery_log,        │
             │  send_jobs            │
             └──────────┬───────────┘
                        │ claim next queued job
               ┌────────▼──────────┐
               │  send_worker       │  idempotency keys,
               │  (poll loop)       │  render + retries/backoff
               └────────┬──────────┘
                        │
               ┌────────▼──────────┐
               │ Provider adapters  │
               │ email / sms / push │ → external APIs (console mock in dev)
               └────────┬──────────┘
                        │ receipts
               ┌────────▼──────────┐
               │ /webhooks/{provider}│  append-only delivery_log
               └───────────────────┘

  payment events ──▶ consumer (handler) ──▶ notification + dispatch
  daily schedule  ──▶ APScheduler job  ──▶ sent/failed/bounced by channel
```

### Core flows
1. `POST /messages` (with an `Idempotency-Key`) validates/renders the template,
   saves a `queued` notification and a `send_jobs` row, and returns immediately.
   The **send worker** claims the job and dispatches through the provider with
   retries + exponential backoff.
2. Provider adapters call the external API; `POST /webhooks/{provider}` records
   delivery receipts into an **append-only** `delivery_log` (idempotent on
   provider + message id + event type).
3. A **payment-events** handler (`app/consumers/payment_events.py`) sends a
   `payment_receipt` when a `payment.succeeded` event is processed.
4. A **scheduled job** produces the daily `sent / delivered / failed / bounced`
   report by channel (`ENABLE_SCHEDULER=true`).

---

## Tech stack

- **Python 3.11**, **FastAPI**, Pydantic, SQLAlchemy
- **PostgreSQL** in docker-compose (SQLite for local dev); **Alembic** migrations
- **Provider adapters** for email/SMS/push (`console` mock in dev; SES/Twilio/FCM stubs)
- **DB-backed send queue + worker** (`send_jobs` + `app/workers/send_worker.py`); RabbitMQ service is provisioned for the next transport step
- **APScheduler** for the daily report
- **Pytest** unit/integration tests (real DB session), **ruff** lint
- **Docker + Docker Compose**
- **GitHub Actions** CI (lint + tests)
- Optional **API-key** auth for internal callers (`X-API-Key`)

---

## Repository layout

```
customer-comms-service/
├── docker-compose.yml            # postgres, rabbitmq, api, worker
├── Dockerfile
├── AGENTS.md                     # agent conventions + guardrails
├── specs/
│   ├── 001-send-message.md
│   ├── 002-delivery-webhooks.md
│   └── 003-daily-report.md
├── app/
│   ├── main.py                   # FastAPI app factory + router wiring
│   ├── config.py                 # pydantic-settings (env/.env)
│   ├── db.py                     # engine/session + DbSession dependency
│   ├── models.py                 # templates, notifications, delivery_log, send_jobs
│   ├── schemas.py                # Pydantic request/response models
│   ├── auth.py                   # optional X-API-Key auth
│   ├── api/                      # templates, messages, webhooks, reports, health
│   ├── services/
│   │   ├── renderer.py           # {{var}} template rendering
│   │   └── dispatch.py           # provider send + retries/backoff + audit log
│   ├── providers/                # base.py + console/email/sms/push adapters
│   ├── queue/
│   │   └── database.py           # enqueue/claim/finish (queue seam)
│   ├── workers/
│   │   └── send_worker.py        # polls send_jobs and dispatches
│   ├── consumers/payment_events.py
│   └── jobs/daily_report.py
├── migrations/                   # Alembic
├── tests/                        # pytest
├── pyproject.toml
└── .github/workflows/ci.yml
```

---

## Quick start (local, no Docker)

Requires Python 3.11 and [`uv`](https://docs.astral.sh/uv/).

```bash
uv venv --python 3.11
uv pip install -e ".[dev]"
source .venv/bin/activate

# Terminal 1: API (creates local SQLite tables on boot for dev)
uvicorn app.main:app --reload    # http://localhost:8000/docs

# Terminal 2: background worker (processes queued sends)
python -m app.workers.send_worker
```

### Demo (curl)

```bash
# create a template
curl -X POST http://localhost:8000/templates -H 'Content-Type: application/json' \
  -d '{"name":"welcome","channel":"email","subject":"Welcome","body":"Hi {{name}}!"}'

# send a message (returns immediately with status "queued")
curl -X POST http://localhost:8000/messages -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-1' \
  -d '{"template":"welcome","channel":"email","to":"ada@example.com","vars":{"name":"Ada"}}'

# worker terminal logs the console send; history now shows "sent"
curl 'http://localhost:8000/notifications?client_id=ada@example.com'

# daily report
curl -X POST http://localhost:8000/reports/daily
```

**Auth:** if you set `API_KEY` in `.env`, include `-H 'X-API-Key: <value>'` on
protected routes (`/templates`, `/messages`, `/notifications`, `/reports`).
`/health` and `/webhooks/{provider}` stay unauthenticated.

## Quick start (Docker)

```bash
docker compose up --build        # postgres + rabbitmq + api + worker
# API: http://localhost:8000/docs
```

The container runs `alembic upgrade head` before starting.

---

## MVP scope (status)

### Phase 1 — Core API + persistence
- [x] Template CRUD (`/templates`)
- [x] `POST /messages` with `Idempotency-Key` + validation
- [x] Schema + Alembic migrations (templates, notifications, delivery_log, send_jobs)
- [x] OpenAPI docs (auto from FastAPI)

### Phase 2 — Sending + third-party integration
- [x] Provider adapter interface + `console` mock provider
- [x] Retries with backoff + failure states (recorded in delivery log)
- [x] `POST /webhooks/{provider}` to record delivery receipts (idempotent)
- [x] `GET /notifications?client_id=...` history with status
- [x] Async dispatch via DB-backed `send_jobs` + worker (request returns `queued`)

### Phase 3 — Events + reporting
- [x] Payment-event handler that sends receipts (`handle_payment_event`)
- [ ] Wire payment handler to a real RabbitMQ/Kafka consumer process
- [x] Scheduled daily report job (`sent/delivered/failed/bounced` by channel)
- [x] Structured logging + `/health` endpoint
- [x] `docker compose up` runs api + postgres + rabbitmq + worker end to end

### Phase 4 — Quality + agentic workflow
- [x] GitHub Actions CI: lint + pytest on every PR
- [x] `AGENTS.md` + specs with acceptance criteria
- [ ] Short ADRs documenting tradeoffs (sync send vs queue, retry strategy)

## What's next (to make it production-real)
- Wire the payment-events handler to an actual RabbitMQ consumer (transport exists in compose).
- Swap the DB poll queue for a real broker transport behind the same queue seam.
- Implement real provider adapters (SES/SendGrid, Twilio, APNs/FCM) with error mapping.
- Add a dead-letter queue/replay path and a `/health/ready` DB check.
- Harden auth (JWT/service identity) and add structured JSON logging.

---

## Testing & quality bar

- Happy-path **and** failure-path tests for endpoints/worker behavior.
- Real DB sessions (SQLite) for integration-style tests, including idempotency.
- CI blocks merges on failing tests or lint.

```bash
ruff check .
pytest
```

---

## Agentic / spec-driven workflow

1. Write a spec in `/specs` (goal, API contract, acceptance criteria, edge cases).
2. Use Claude/Copilot to draft implementation + tests from the spec.
3. **Critically review** generated code for logic, security, scope, and tests.
4. Run CI; iterate until green; self-review the diff before merge.

`AGENTS.md` records conventions (route layout, error format, test policy) so
agents and humans produce consistent changes.

---

## Interview talking points

- Idempotency and exactly-once *effect* for sends and webhook receipts.
- Retry/backoff + dead-letter strategy for flaky third-party providers.
- Why an append-only delivery log enables auditability and reconciliation.
- Schema/index choices for notification history lookups.
- Async send queue (request returns `queued`, worker owns delivery) vs sync sends.
- How spec + agents + CI create a repeatable, reviewable delivery loop.

---

## Stretch goals (only if time allows)

- Deploy to AWS (ECS/Fargate + RDS) and swap mock for SES/SendGrid/Twilio sandbox.
- Add a real RabbitMQ transport and compare tradeoffs with the DB-backed queue.
- Add a small dashboard for delivery analytics.
