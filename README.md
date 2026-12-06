# PIN Reset Conversational Agent Harness

Learning/demo project: a constrained PIN recovery flow where the LLM handles conversation and the FastAPI backend remains the sole authentication/authorization authority.

## Layout

- `backend/` — FastAPI + PostgreSQL + LangGraph harness (Milestones 1–4)
- `frontend/` — Next.js controlled-input UI (Milestone 3)
- `evaluations/` — Adversarial datasets, eval runner, and reports (Milestone 4)
- `docker-compose.yml` — Local demo packaging (not production)
- `openspec/` — Spec-driven change proposals
- `blueprint.md` — Full project blueprint

## Quick start (Docker Compose)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000 (`/health`)
- Postgres: localhost:5432

Default `LLM_PROVIDER=fake` (no live keys). See `compose.env.example` for placeholders. Never commit live API keys.

Smoke check against a running stack:

```bash
python evaluations/docker_smoke.py
```

## Quick start (manual)

### Backend

```bash
cd backend
copy .env.example .env
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --app-dir .
```

Default LLM mode is `LLM_PROVIDER=fake` (no live keys). Optional live demos:

```env
LLM_PROVIDER=nvidia_nim
LLM_MODEL=nvidia_nim/nvidia/nemotron-3-super-120b-a12b
LLM_MODEL_FALLBACKS=gemini/gemini-2.5-flash
NVIDIA_NIM_API_KEY=...
NVIDIA_NIM_API_BASE=https://integrate.api.nvidia.com/v1
GEMINI_API_KEY=...
CORS_ORIGINS=http://localhost:3000
```

Never commit live API keys. Keep secrets in local `.env` only.

### Frontend

```bash
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

## Tests

```bash
cd backend && pytest -q
cd frontend && npm test
```

## Evaluations (Milestone 4)

Repeatable command (security pytest + adversarial JSONL + quality section):

```bash
python evaluations/run_evals.py
```

Writes `evaluations/reports/<timestamp>.md` with separate security and conversational-quality sections, metrics, failures, coverage notes, and known limitations. Does **not** claim production readiness. Default path uses `FakeLLMProvider`.

## Demo journey

1. Start recovery for `cust-001` (or another seeded customer).
2. Submit OTP via the OTP field (demo OTP returned when `DEMO_EXPOSE_OTP=true`).
3. Complete backend-selected identity challenges in the dedicated forms.
4. After backend authorization, the simulated PIN reset screen appears.
5. Chat may explain steps but cannot verify answers or authorize PIN reset.
