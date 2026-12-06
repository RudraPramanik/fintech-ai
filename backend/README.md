# PIN Reset Harness — Backend (Milestone 1)

Deterministic PIN recovery security boundary. No LLM and no frontend in this milestone.

## Stack

- FastAPI + Pydantic
- PostgreSQL (local and hosted via `DATABASE_URL`)
- SQLAlchemy 2 + psycopg
- pytest

## Setup

1. Ensure PostgreSQL is running and create databases:

```sql
CREATE DATABASE pin_reset_harness;
CREATE DATABASE pin_reset_harness_test;
```

2. Copy env and install:

```bash
cd backend
copy .env.example .env   # Windows
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

3. Run API:

```bash
uvicorn app.main:app --reload --app-dir .
```

OpenAPI: http://127.0.0.1:8000/docs

## Demo customers

| customer_id | notes |
|-------------|--------|
| `cust-001` | Rudra Himangshoo |
| `cust-002` | Ayesha Rahman |
| `cust-003` | Karim Hasan |

With `DEMO_EXPOSE_OTP=true`, `POST /api/pin-recovery/start` returns `demo_otp` for manual testing. Expected identity answers never appear in API responses.

## API

- `POST /api/pin-recovery/start`
- `POST /api/pin-recovery/{session_id}/otp/verify`
- `GET /api/pin-recovery/{session_id}/challenge`
- `POST /api/pin-recovery/{session_id}/answer`
- `GET /api/pin-recovery/{session_id}/status`
- `POST /api/pin-recovery/{session_id}/authorize-demo` — idempotent retrieval only after backend auto-issuance

Authorization is issued automatically when OTP + required challenges succeed. `authorize-demo` cannot mint early access.

## Tests

```bash
cd backend
pytest -q
```

Uses `TEST_DATABASE_URL` / `pin_reset_harness_test` with truncate-between-tests isolation.
