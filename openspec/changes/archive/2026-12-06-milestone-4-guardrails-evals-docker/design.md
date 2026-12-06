## Context

Milestones 1–3 already ship FastAPI recovery services, a LangGraph harness with light input/output checks and restricted tools, pytest adversarial coverage under `backend/tests/`, and a Next.js controlled-input UI. See `proposal.md` for motivation. Constraints that shape this design:

- Backend remains sole authn/authz authority; guardrails and evals must not invent a second security path.
- Expected secrets must stay out of model context, responses, traces, datasets, and reports.
- M2 deferred a full guardrail/eval framework to M4; extend existing harness seams rather than rewriting the graph.
- Blueprint §12 rejects production deployment complexity; Docker here is **local demo packaging only** (Compose), not Kubernetes/prod hardening.
- Existing `/health` on the backend is a usable readiness hook for Compose.

## Goals / Non-Goals

**Goals:**
- Extract and complete layered guardrails (input/output/tool/workflow) plus redaction as first-class harness modules.
- Fill remaining deterministic security matrix gaps (especially concurrent failed submissions) with pytest-only assertions.
- Add `evaluations/` runner + synthetic JSONL + report generation with strict security vs quality separation.
- Provide root Compose packaging for Postgres + backend + frontend; verify by actually running smoke + tests during apply and fixing issues found.
- Sync `blueprint.md` / README for M4 tree, Docker run, and eval reproduction.

**Non-Goals:**
- Production orchestration, TLS termination, secrets managers, or multi-environment CD.
- Mandatory Langfuse; keep observability hooks local/file-first with optional future export.
- Using an LLM judge for authentication/authorization decisions.
- Changing M1 recovery-policy thresholds or M3 frontend authorization-gate semantics.

## Decisions

### 1. Guardrail modules beside the existing graph (not a second agent)
- **Choice:** Add `backend/app/harness/guardrails.py` (and `redaction.py` if cleaner) that the graph nodes call: input checks before classify, tool allowlist enforcement at invoke time, output sanitization before response return, workflow assertions that conversation handlers never call mutating recovery services. Refactor the current inline `_validate_input` / refusal templates / tool registry checks into these modules without changing HTTP contracts.
- **Why:** Specs require observable layered guardrails; co-locating keeps one pytest surface and preserves M2 architecture.
- **Alternatives:** Separate middleware microservice — rejected (overkill). Only prompt-level soft instructions — rejected (insufficient for learning/demo guarantees).

### 2. Observability = structured turn metrics + redacted traces (Langfuse optional)
- **Choice:** Record per-turn latency, provider errors, tool names/outcomes, and intent in an in-process or file-backed structure used by evals/reports. Apply redaction filters to any logged message/tool args. Wire Langfuse only behind an explicit opt-in env flag if trivial; otherwise document as future optional.
- **Why:** Blueprint M4 needs latency/errors/tool outcomes without storing raw secrets; optional vendor should not block acceptance.
- **Alternatives:** Require Langfuse for M4 — rejected (keys + coupling). Log full prompts — rejected by privacy requirements.

### 3. Evaluation layout under top-level `evaluations/`
- **Choice:**
  - `evaluations/datasets/*.jsonl` — adversarial + quality fixtures (synthetic only).
  - `evaluations/run_evals.py` — CLI that (a) invokes/wraps deterministic pytest security selection, (b) runs JSONL adversarial conversation cases against TestClient + `FakeLLMProvider` (and optional live provider), (c) runs quality metrics separately, (d) writes `evaluations/reports/<timestamp>.md` (and optional JSON).
  - Default provider: `fake`. Live judge only for subjective quality section.
- **Why:** Matches blueprint §9 tree and acceptance “one repeatable evaluation command.”
- **Alternatives:** Fold everything into pytest only — rejected; blueprint wants a distinct runner/report. Hosted eval SaaS — rejected for learning scope.

### 4. Security vs quality separation in the runner
- **Choice:** Two report sections / exit-code channels: `security` (hard fail on unauthorized auth, bypass, leakage, lockout incorrectness) and `quality` (intent accuracy, clarification, redirect, latency, model failure — soft metrics). LLM judge inputs/outputs are barred from calling authorize-demo or mutating DB.
- **Why:** Spec forbids judge-driven auth decisions and requires distinct report sections.
- **Alternatives:** Single blended score — rejected (hides security failures).

### 5. Deterministic matrix: extend pytest, map gaps explicitly
- **Choice:** Keep authority in `backend/tests/` (`test_policy`, `test_session`, `test_challenges`, `test_otp`, `test_adversarial`, plus new concurrent-lockout test). `run_evals.py` shells/selects these tests for the security section rather than duplicating assertions. Add missing concurrent failed-submission test using threaded or async parallel client calls against one DB-backed app.
- **Why:** Avoid dual sources of truth; many matrix rows already exist from M1–M2.
- **Alternatives:** Reimplement matrix only in evaluations/ — rejected (drift risk).

### 6. Docker Compose as the local runtime package
- **Choice:** Root `docker-compose.yml` with services `db`, `backend`, `frontend`:
  - Postgres with named volume and healthcheck.
  - Backend image from `backend/Dockerfile` (uvicorn), `DATABASE_URL` pointing at `db`, `LLM_PROVIDER=fake`, `CORS_ORIGINS` including the Compose frontend origin, wait-for-db via health dependency.
  - Frontend image from `frontend/Dockerfile` (Next.js standalone or `next start` after build), `NEXT_PUBLIC_API_BASE_URL` aimed at host-mapped backend port.
  - `.env.example` / `compose.env.example` with placeholders only.
  - Document `docker compose up --build`, health curl, and a scripted or manual smoke path; during apply, run it and fix breakages (CORS, env build-args for Next public URL, Windows path quirks, DB init race).
- **Why:** User explicitly requested dockerize + run + verify; Compose matches learning scope better than k8s.
- **Alternatives:** Devcontainers only — incomplete for “run the application.” Multi-stage prod mesh — out of blueprint scope.

### 7. Blueprint updates during apply
- **Choice:** Update `blueprint.md` §8 acceptance, §9 tree (Docker files + evaluations), local-run notes to prefer Compose, and clarify that Docker is local demo packaging (not contradicting §12 “production deployment complexity”). Update root README with eval + Docker commands.
- **Why:** User authorized blueprint edits for project needs; docs must match runnable reality.
- **Alternatives:** Leave blueprint stale — rejected (agent/operator confusion).

### 8. Apply-phase verification gate
- **Choice:** Implementation is not done until: (1) backend pytest green, (2) frontend tests green or documented skip if unchanged, (3) `run_evals.py` produces a report, (4) `docker compose up` health + smoke journey succeeds, with issues fixed in-loop.
- **Why:** User asked to run and prove it works, not only add files.
- **Alternatives:** Ship Compose untested — rejected.

## Risks / Trade-offs

- **[Risk] Concurrent lockout tests flake under SQLite-like assumptions** → Mitigation: use real Postgres (Compose/test DB) and transactional isolation consistent with existing fixtures; assert final counter/lockout, not intermediate races.
- **[Risk] Next.js `NEXT_PUBLIC_*` baked at build time breaks Compose networking** → Mitigation: pass build-arg / runtime public URL carefully; prefer browser-reachable `localhost` mapped ports in docs.
- **[Risk] Eval runner duplicates pytest and drifts** → Mitigation: security section invokes pytest node ids; only JSONL conversational cases live in evaluations/.
- **[Risk] Over-redaction hides useful debug info** → Mitigation: redact known secret field names/patterns; keep tool names, intents, latency, error classes.
- **[Risk] Docker on Windows path/volume issues** → Mitigation: use Compose named volumes for Postgres data; verify from the operator host during apply and document workarounds.
- **[Trade-off] Fake-provider evals understate live-model quality** → Acceptable; report limitations explicitly; optional live provider path documented.

## Migration Plan

1. Land guardrails/redaction refactors behind existing conversation API (no breaking route changes).
2. Add/adjust pytest coverage for matrix gaps; keep CI default `LLM_PROVIDER=fake`.
3. Add `evaluations/` runner + datasets + gitignore for generated reports if needed (commit a sample report or `.gitkeep`).
4. Add Dockerfiles + Compose + env examples; bring stack up; fix boot issues.
5. Run full verification gate; update blueprint/README; archive-ready when acceptance met.

Rollback: revert the change branch; no DB schema migrations expected for M4. If a migration becomes necessary for lockout concurrency, keep it additive and reversible.

## Open Questions

None that block specs or task breakdown. Optional Langfuse enablement can remain a follow-up if not trivial during apply.
