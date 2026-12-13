# AGENTS.md

Conventions and guardrails for humans and agents working in this repository.

## Golden commands
```bash
uv venv --python 3.11        # create environment (or use python -m venv)
uv pip install -e ".[dev]"   # install app + dev tools
ruff check .                 # lint
pytest                       # unit + integration tests
uvicorn app.main:app --reload  # run locally (http://localhost:8000/docs)
alembic upgrade head         # apply migrations
docker compose up --build    # api + postgres + rabbitmq
```

## Layout
- `app/main.py` — app factory + router wiring. Keep thin.
- `app/api/` — one router per resource (`templates`, `messages`, `webhooks`, `reports`, `health`).
- `app/models.py` — SQLAlchemy models (`templates`, `notifications`, `delivery_log`).
- `app/schemas.py` — Pydantic request/response models.
- `app/services/` — business logic (`renderer`, `dispatch`).
- `app/providers/` — pluggable provider adapters behind `app/providers/base.py`.
- `app/consumers/` — queue consumers (payment events).
- `app/jobs/` — scheduled jobs (daily report).
- `specs/` — spec-driven requirements, written before implementation.
- `tests/` — pytest unit + integration tests.

## Conventions
- **Typed signatures**: annotate all route handlers and service functions.
- **Dependencies**: inject DB sessions via `app.db.DbSession`; config via `get_settings()`.
- **Errors**: raise `HTTPException` with a clear `detail`; keep the standard FastAPI error body.
- **Auth**: protected routers depend on `require_api_key`; never hardcode keys.
- **Audit trail**: `delivery_log` is append-only — never update/delete rows.
- **Idempotency**: sends key off `Idempotency-Key`; webhooks key off `(provider, message_id, event_type)`.
- **Migrations**: schema changes go through Alembic (`alembic revision --autogenerate`), not `create_all`.
- **Secrets**: read from environment; never commit `.env` or credentials.

## Testing policy
- Every endpoint needs a happy-path test and at least one failure-path test.
- Webhook and idempotency behavior require integration tests against a real DB session.
- CI (`ruff check .` + `pytest`) must be green before merge.

## Spec-driven workflow
1. Write/update a spec in `specs/` (goal, API contract, acceptance criteria, edge cases).
2. Implement + tests from the spec.
3. Review generated code for logic, security, and scope.
4. Run `ruff` and `pytest`; iterate until green; self-review the diff.
