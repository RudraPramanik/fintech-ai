# PIN Reset Harness — Backend (Milestone 2)

Deterministic PIN recovery security boundary plus a LangGraph conversational harness.
The LLM guides users; only backend services verify OTP/identity and issue authorization.
No frontend in this milestone.

## Stack

- FastAPI + Pydantic
- PostgreSQL (local and hosted via `DATABASE_URL`)
- SQLAlchemy 2 + psycopg
- LangGraph conversational orchestration
- OpenAI-compatible provider adapter (optional; default `fake` provider for CI)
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

With `DEMO_EXPOSE_OTP=true`, `POST /api/pin-recovery/start` returns `demo_otp` for manual testing. Expected identity answers never appear in API responses or conversation context.

## API

- `POST /api/pin-recovery/start`
- `POST /api/pin-recovery/{session_id}/otp/verify`
- `GET  /api/pin-recovery/{session_id}/challenge`
- `POST /api/pin-recovery/{session_id}/answer`
- `GET  /api/pin-recovery/{session_id}/status`
- `POST /api/pin-recovery/{session_id}/authorize-demo` — idempotent retrieval only after backend auto-issuance
- `POST /api/pin-recovery/{session_id}/conversation` — free-text guidance; never verifies or authorizes

Authorization is issued automatically when OTP + required challenges succeed. `authorize-demo` cannot mint early access. Conversation cannot skip challenges, reset counters, or grant PIN-reset authorization.

### Conversation example

```bash
curl -X POST http://127.0.0.1:8000/api/pin-recovery/<session_id>/conversation ^
  -H "Content-Type: application/json" ^
  -d "{\"message\":\"How do I reset my PIN?\"}"
```

Response includes `assistant_message`, classified `intent`, sanitized `session_context`, and `fallback`.

## LLM configuration

| Variable | Default | Notes |
|----------|---------|--------|
| `LLM_PROVIDER` | `fake` | `fake` for offline/CI; `openai` for live demos |
| `LLM_API_KEY` | empty | Required when `LLM_PROVIDER=openai` |
| `LLM_MODEL` | `gpt-4o-mini` | OpenAI model id |
| `LLM_TIMEOUT_SECONDS` | `15` | Per-request timeout |
| `LLM_MAX_RETRIES` | `2` | Transient failure retries |
| `LLM_FALLBACK_MESSAGE` | (safe canned text) | Returned when the model fails; never claims success |

## Tests

```bash
cd backend
pytest -q
```

Uses `TEST_DATABASE_URL` / `pin_reset_harness_test` with truncate-between-tests isolation.
Harness tests use `FakeLLMProvider` and do not require a live API key.
