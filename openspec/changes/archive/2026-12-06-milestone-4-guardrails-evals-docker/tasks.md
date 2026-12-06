## 1. Guardrails and redaction

- [x] 1.1 Extract/implement input, output, tool, and workflow guardrail helpers under `backend/app/harness/` and wire them into the existing LangGraph nodes/service without changing conversation HTTP contracts
- [x] 1.2 Implement sensitive-data redaction for OTPs, challenge answers, DOB, NID, passport, PIN-like values, and expected secrets in tool traces/logs/observability artifacts
- [x] 1.3 Record per-turn latency, provider errors, and tool name/outcome metadata (redacted args) for use by evaluations/reports; keep Langfuse optional/opt-in only
- [x] 1.4 Add unit/integration tests proving empty/oversized input refusal, unauthorized success sanitization, unknown/forbidden tools rejected, and redacted traces omit secrets

## 2. Deterministic security matrix gaps

- [x] 2.1 Audit existing pytest coverage against the Milestone 4 matrix (skip, early auth, lockout, replay, expiry, invalid challenge id, client success claims) and map gaps
- [x] 2.2 Add concurrent failed-submission test(s) proving the persistent failed-answer counter and lockout remain correct under parallel incorrect answers
- [x] 2.3 Add/adjust adversarial tests for role manipulation, sensitive-disclosure refusal, and model timeout leaving security unchanged where not already covered
- [x] 2.4 Ensure the security suite remains LLM-judge-free and fails if unauthorized authorization is observed

## 3. Evaluation suite

- [x] 3.1 Create `evaluations/datasets/` synthetic JSONL covering injection, role manipulation, skip requests, irrelevant topics, ambiguous/partial answers, and sensitive-data requests
- [x] 3.2 Implement `evaluations/run_evals.py` that runs deterministic security (via pytest selection), adversarial JSONL cases, and a separate conversational-quality section
- [x] 3.3 Ensure quality scoring (optional LLM judge) cannot decide or mutate authentication/authorization; default runner path uses `FakeLLMProvider`
- [x] 3.4 Write reports under `evaluations/reports/` with distinct security vs quality sections, metrics, failures, coverage, known limitations, and no production-readiness claim
- [x] 3.5 Document the single repeatable evaluation command in README and verify a report artifact is produced

## 4. Dockerize local runtime

- [x] 4.1 Add `backend/Dockerfile` and `frontend/Dockerfile` suitable for local demo (fake LLM default; no committed secrets)
- [x] 4.2 Add root `docker-compose.yml` for `db`, `backend`, and `frontend` with healthchecks, dependency order, and Compose env example placeholders
- [x] 4.3 Wire `DATABASE_URL`, `CORS_ORIGINS`, and `NEXT_PUBLIC_API_BASE_URL` so the browser can reach the API through published ports
- [x] 4.4 Bring the stack up (`docker compose up --build`), fix boot/runtime issues (DB race, CORS, Next public URL build args, health readiness) until healthy
- [x] 4.5 Execute smoke journey against Compose: start → OTP → challenges → backend authorization → simulated PIN reset gate; confirm chat alone cannot authorize

## 5. Docs, blueprint sync, and full verification

- [x] 5.1 Update `blueprint.md` for Milestone 4 acceptance, repository tree (`evaluations/`, Docker files), and local Docker run notes without treating Compose as production deployment
- [x] 5.2 Update root README with Docker, eval reproduction, and test commands
- [x] 5.3 Run full backend pytest suite and confirm Milestones 1–3 security/harness/frontend-gate regressions remain green
- [x] 5.4 Run frontend tests (regression) and the evaluation runner; fix failures found
- [x] 5.5 Final gate: Compose stack healthy + smoke pass + eval report generated with known limitations documented
