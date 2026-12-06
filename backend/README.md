# PIN Reset Harness — Backend

Deterministic PIN recovery security boundary plus a LangGraph conversational harness.
The LLM guides users; only backend services verify OTP/identity and issue authorization.

## Stack

- FastAPI + Pydantic
- PostgreSQL (local and hosted via `DATABASE_URL`)
- SQLAlchemy 2 + psycopg
- LangGraph conversational orchestration
- LLM providers: `fake` (default), OpenAI-compatible, NVIDIA NIM, Gemini (with model fallbacks)
- CORS for the Milestone 3 Next.js frontend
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

## LLM configuration

| Variable | Default | Notes |
|----------|---------|--------|
| `LLM_PROVIDER` | `fake` | `fake` \| `openai` \| `nvidia_nim` \| `gemini` |
| `LLM_MODEL` | `gpt-4o-mini` | May use prefixed refs, e.g. `nvidia_nim/nvidia/...` |
| `LLM_MODEL_FALLBACKS` | empty | Comma-separated distinct fallbacks, e.g. `gemini/gemini-2.5-flash` |
| `LLM_API_KEY` | empty | OpenAI provider |
| `NVIDIA_NIM_API_KEY` | empty | NIM provider |
| `NVIDIA_NIM_API_BASE` | NVIDIA integrate URL | OpenAI-compatible base |
| `GEMINI_API_KEY` | empty | Gemini provider |
| `LLM_TIMEOUT_SECONDS` | `15` | Per-request timeout |
| `LLM_MAX_RETRIES` | `2` | Transient failure retries |
| `LLM_FALLBACK_MESSAGE` | (safe canned text) | Returned when models fail; never claims success |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated browser origins |

Operator-pinned live demo inventory (local `.env` only):

- Primary: `nvidia_nim/nvidia/nemotron-3-super-120b-a12b`
- Fallback: `gemini/gemini-2.5-flash`

## Frontend pairing

Run the Next.js app from `../frontend` with `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000`. Ensure `CORS_ORIGINS` includes the frontend origin.

## Tests

```bash
cd backend
pytest -q
```

Uses `TEST_DATABASE_URL` / `pin_reset_harness_test` with truncate-between-tests isolation.
Harness tests use `FakeLLMProvider` and do not require a live API key.
