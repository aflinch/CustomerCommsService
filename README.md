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
| AWS / Docker / queues | Dockerized; queue consumer; AWS deploy path (stretch) |
| Agentic engineering tools | `AGENTS.md` + `/specs` spec-driven workflow |

---

## Architecture

```
        ┌──────────────────────────────────────────────┐
 Client→│  FastAPI REST API                             │
 (JSON) │  /templates  /messages  /notifications        │
        │  /webhooks/{provider}  /reports/daily         │
        └───────────────┬──────────────────────────────┘
                        │
             ┌──────────▼───────────┐
             │  Service layer        │  idempotency keys,
             │  (send / render)      │  retries + backoff
             └───┬───────────┬───────┘
                 │           │
   ┌─────────────▼──┐   ┌────▼─────────────────────┐
   │  PostgreSQL    │   │  Queue (Kafka/RabbitMQ)   │
   │  templates,    │   │  payment events +         │
   │  notifications,│   │  outbound send jobs       │
   │  delivery_log  │   └────┬─────────────────────┘
   └────────────────┘        │
                    ┌─────────▼──────────┐
                    │ Provider adapters   │
                    │ email / sms / push  │ → external APIs
                    └─────────┬──────────┘
                              │ receipts
                    ┌─────────▼──────────┐
                    │ Daily report job    │
                    │ (scheduled)         │
                    └────────────────────┘
```

### Core flows
1. `POST /messages` (with an `Idempotency-Key`) renders a template and enqueues
   a send job; retries + backoff happen on provider failures.
2. Provider adapters call the external API; `POST /webhooks/{provider}` records
   delivery receipts into an **append-only** `delivery_log`.
3. A **payment-events** consumer sends receipts when a charge succeeds.
4. A **scheduled job** produces the daily `sent / failed / bounced` report by
   channel.

---

## Tech stack

- **Python 3.11**, **FastAPI**, Pydantic, SQLAlchemy
- **PostgreSQL** (Alembic migrations, explicit indexes)
- **Kafka or RabbitMQ** for payment events + send jobs
- **Provider adapters** for email/SMS/push (console mock in dev)
- **Scheduled job** (APScheduler or cron)
- **Pytest** unit + integration tests (test DB / Testcontainers)
- **Docker + Docker Compose**
- **GitHub Actions** CI (lint + tests)
- API-key/JWT auth for internal callers

---

## Repository layout

```
customer-comms-service/
├── docker-compose.yml            # postgres, queue, service
├── Dockerfile
├── AGENTS.md                     # agent conventions + guardrails
├── specs/
│   ├── 001-send-message.md       # requirements + acceptance criteria
│   ├── 002-delivery-webhooks.md
│   └── 003-daily-report.md
├── app/
│   ├── main.py                   # FastAPI app + routers
│   ├── api/                      # messages, templates, webhooks, reports
│   ├── models.py                 # SQLAlchemy: templates, notifications, delivery_log
│   ├── schemas.py                # Pydantic request/response
│   ├── services/
│   │   ├── renderer.py
│   │   └── dispatch.py           # idempotency + retries
│   ├── providers/                # email.py, sms.py, push.py, base.py
│   ├── consumers/payment_events.py
│   └── jobs/daily_report.py
├── tests/                        # pytest unit + integration
├── pyproject.toml
└── .github/workflows/ci.yml
```

---

## MVP scope (doable)

### Phase 1 — Core API + persistence
- [ ] Template CRUD (`/templates`)
- [ ] `POST /messages` with `Idempotency-Key` + validation
- [ ] PostgreSQL schema (Alembic): templates, notifications, delivery_log
- [ ] OpenAPI docs (auto from FastAPI)

### Phase 2 — Sending + third-party integration
- [ ] Provider adapter interface + `console` mock provider
- [ ] Retries with backoff + failure states
- [ ] `POST /webhooks/{provider}` to record delivery receipts (idempotent)
- [ ] `GET /notifications?client_id=...` history with status

### Phase 3 — Events + reporting
- [ ] Payment-events consumer that sends receipts
- [ ] Scheduled daily report job (`sent/failed/bounced` by channel)
- [ ] Structured logging + `/health` endpoint
- [ ] `docker compose up` runs api + postgres + queue end to end

### Phase 4 — Quality + agentic workflow
- [ ] GitHub Actions CI: lint + pytest on every PR
- [ ] `AGENTS.md` + specs with acceptance criteria written **before** code
- [ ] Short ADRs documenting tradeoffs (sync send vs queue, retry strategy)

---

## Quick start (target experience)

```bash
docker compose up --build        # api + postgres + queue

# create a template
curl -X POST localhost:8000/templates -H 'Content-Type: application/json' \
  -d '{"name":"welcome","channel":"email","body":"Hi {{name}}!"}'

# send a message (idempotent)
curl -X POST localhost:8000/messages -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-1' \
  -d '{"template":"welcome","channel":"email","to":"ada@example.com","vars":{"name":"Ada"}}'

# history + daily report
curl 'localhost:8000/notifications?client_id=ada@example.com'
curl -X POST localhost:8000/reports/daily
```

---

## Testing & quality bar

- Happy-path **and** failure-path tests for every endpoint.
- Integration tests for DB + webhook idempotency + retry behavior.
- CI blocks merges on failing tests or lint.
- Each PR maps to a spec whose acceptance criteria it satisfies.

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
- Batch daily reporting vs real-time metrics; how each supports accuracy.
- How spec + agents + CI create a repeatable, reviewable delivery loop.

---

## Stretch goals (only if time allows)

- Deploy to AWS (ECS/Fargate + RDS) and swap mock for SES/SendGrid/Twilio sandbox.
- Add RabbitMQ as an alternative transport and compare tradeoffs.
- Add a small dashboard for delivery analytics.
