## Why

Milestones 1–3 deliver a working PIN-recovery backend, LangGraph harness, and controlled-input frontend, but the project still lacks a repeatable harness-engineering loop: layered guardrails, sensitive-data redaction for observability, adversarial JSONL evaluations, conversational-quality scoring separated from security results, and a one-command local stack. Milestone 4 closes that gap so operators can prove boundary failures stay at zero in the defined suites, reproduce eval runs, and boot the demo via Docker without manual multi-process setup.

## What Changes

- Formalize **input, output, tool, and workflow guardrails** around the existing LangGraph harness (extend M2 light output validation into an explicit guardrail layer).
- Add **sensitive-data redaction** for OTPs, challenge answers, DOB, NID, passport, PIN-like fields, and expected secrets in logs/traces/eval artifacts; keep expected answers out of model-visible context.
- Complete the **deterministic security pytest matrix** from the blueprint (challenge skip, early auth, lockout, replay, expiry, invalid challenge id, client success claims ignored, concurrent failed submissions) and keep it LLM-judge-free.
- Add top-level `evaluations/` with **adversarial JSONL datasets**, a **separate LLM conversational-quality eval runner**, metrics, and a generated report that documents results, failures, coverage, and known limitations (never claiming production readiness).
- Separate **deterministic security results** from **conversational quality** results; an LLM judge may score subjective quality only and must never decide authentication/authorization.
- Cover prompt injection, role manipulation, skip requests, partial/ambiguous answers, irrelevant messages, sensitive disclosure, hallucinated success, unauthorized tools, session replay, lockout, malformed model responses, and model timeout in the combined suites.
- **Dockerize** the stack (PostgreSQL + FastAPI backend + Next.js frontend) with Compose, env examples, healthchecks, and documented smoke commands; fix boot/runtime issues discovered during apply until the stack and suites actually work.
- Update `blueprint.md` and README for Milestone 4 structure, eval reproduction, Docker local-run, and any acceptance clarifications needed by this change.

## Capabilities

### New Capabilities
- `harness-guardrails`: Layered input/output/tool/workflow guardrails and sensitive-data redaction for conversation turns, tool traces, and observability artifacts without changing who makes security decisions.
- `evaluation-suite`: Adversarial JSONL datasets, conversational-quality eval runner, deterministic/security vs quality separation, metrics, reproducible runs, and evaluation report generation.
- `docker-local-runtime`: Local Docker Compose packaging for Postgres, backend, and frontend with healthchecks, env wiring, and a verified smoke path for the recovery journey.

### Modified Capabilities
- `harness-adversarial-safety`: Expand requirements to the full Milestone 4 adversarial/security coverage matrix (including concurrent failed submissions and explicit suite separation from LLM quality scoring) while preserving zero unauthorized authorizations as a test objective.

## Impact

- **New code:** `evaluations/` (`datasets/`, `run_evals.py`, `reports/`); backend guardrail/redaction modules under `backend/app/harness/` (or sibling package); optional lightweight observability hooks (latency/errors/tool outcomes) with redaction — Langfuse remains optional.
- **Tests:** Expand `backend/tests/` deterministic security + adversarial coverage; evaluation runner commands; frontend suite remains regression-only unless Docker smoke needs UI health.
- **Docker:** Root `Dockerfile`s and/or per-service Dockerfiles, `docker-compose.yml`, Compose env examples; default `LLM_PROVIDER=fake` for CI/local verify.
- **Docs:** `blueprint.md` (§8 Milestone 4, §9 tree, local run/Docker notes, definition of done), root `README.md` eval + Docker instructions.
- **Dependencies:** Eval runner may use the existing provider abstraction (`fake` by default); optional judge model only for quality scoring; no new security authority.
- **Out of scope:** Real banking/OTP/PIN/HSM, multi-agent/RAG, production hardening beyond local Docker Compose, claiming production readiness.
