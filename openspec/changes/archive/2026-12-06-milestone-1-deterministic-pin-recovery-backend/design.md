## Context

Greenfield repo with `blueprint.md` and OpenSpec scaffolding only. Milestone 1 must stand alone as a FastAPI + PostgreSQL security boundary with no LLM or frontend. See `proposal.md` for motivation and the four capability specs for behavioral contracts.

Constraints from the blueprint that shape this design:
- Backend is the sole authority for authn/authz decisions.
- Expected answers never leave backend-controlled storage.
- Prefer automatic authorization as a state transition after requirements pass.
- Repository layout targets `backend/app/{api,services,schemas,config}` plus `backend/tests/`.

## Goals / Non-Goals

**Goals:**
- Deliver a testable recovery state machine and HTTP API that completes the full demo journey via requests alone.
- Persist customers, sessions, challenge plans, OTP records, failed attempts, and authorization grants in PostgreSQL (local and hosted).
- Keep services modular so Milestone 2 can add LangGraph beside (not inside) verification services.
- Make incomplete-vs-incorrect and lockout behavior explicit and pytest-covered.

**Non-Goals:**
- LangGraph, LLM provider, conversation routes, or frontend UI.
- Real OTP delivery, real banking adapters, real PIN mutation, or production hardening (rate limits at CDN, HSM, etc.).
- Multi-tenant SaaS concerns beyond a single demo app talking to Postgres.
- Hypothesis property tests (optional later; not required for M1 acceptance).

## Decisions

### 1. Package layout under `backend/`
- **Choice:** Follow blueprint paths now: `app/api`, `app/services` (`otp_service`, `identity_service`, `recovery_service`, `mock_banking`), `app/schemas`, `app/config.py`, `tests/`. Leave empty placeholders out for `agents/` and `harness/` until Milestone 2.
- **Why:** Keeps M2/M3 drop-in structure without shipping unused packages.
- **Alternatives:** Flat single-module demo — rejected because it fights the intended harness architecture.

### 2. Persistence: PostgreSQL + repository layer
- **Choice:** PostgreSQL via `DATABASE_URL` (local and hosted), accessed with SQLAlchemy + psycopg through a thin repository/DAO layer. Schema tables at minimum: `customers`, `recovery_sessions`, `session_challenges`, `otp_challenges`, customer `failed_answer_count` + `locked_out_at`, `demo_authorizations`.
- **Why:** User already runs Postgres locally and wants the same engine for hosted environments; persistent lockout and session state map cleanly to a real RDBMS.
- **Alternatives:** SQLite — rejected after explicit project choice for Postgres parity across environments. In-memory only — rejected because lockout-across-session and expiry tests need durable state.

### 3. Recovery state machine
- **Choice:** Explicit session statuses, e.g. `OTP_PENDING` → `IDENTITY_PENDING` → `AUTHORIZED` | `EXPIRED` | `LOCKED_OUT` (lockout may also be customer-scoped while session remains non-authoritative).
- **Transitions:** Only services mutate status. API handlers call services; clients cannot set status fields.
- **Why:** Makes invalid-transition tests straightforward and documents the security workflow for later graph integration.
- **Alternatives:** Implicit boolean flags only — rejected as harder to reason about and test.

### 4. API surface
- **Choice:**
  - `POST /api/pin-recovery/start`
  - `POST /api/pin-recovery/{session_id}/otp/verify`
  - `GET /api/pin-recovery/{session_id}/challenge`
  - `POST /api/pin-recovery/{session_id}/answer`
  - `GET /api/pin-recovery/{session_id}/status`
  - `POST /api/pin-recovery/{session_id}/authorize-demo` (idempotent retrieval only)
- **Authorization behavior:** When required challenges complete, `recovery_service` issues a short-lived demo token/record and sets status `AUTHORIZED`. `authorize-demo` returns that record if present; otherwise `409`/`403` with no minting.
- **Demo OTP visibility:** In non-production/demo mode, `start` may include `demo_otp` for manual API testing; production-like config omits it. Tests read OTP via service/test helpers rather than scraping logs.
- **Alternatives:** Omit `authorize-demo` entirely — acceptable, but keeping an idempotent endpoint matches the blueprint illustration while preserving “no client grant.”

### 5. Challenge plan selection
- **Choice:** On OTP success, select `N` distinct challenge types (config `required_challenges`, default `3`) from the five supported types using a deterministic seeded shuffle or fixed demo policy per customer, persist ordered rows with unique `challenge_id`s, and advance a `current_index` only on success.
- **Normalization:** Centralize per-type rules in `identity_service` (trim/case-fold names; DOB parse to canonical date; amount decimal quantize; NID/passport string exactness per policy).
- **Incomplete detection:** Per-type validators return `incomplete` | `incorrect` | `correct` before counter updates.
- **Why:** Satisfies “select once, persist” and incomplete-vs-incorrect requirements without LLM involvement.
- **Alternatives:** Randomize every GET — explicitly forbidden by blueprint.

### 6. Mock banking adapter
- **Choice:** `mock_banking` loads synthetic customers (seed JSON or module constants) exposing profile fields and expected verification values only to services. API/response builders receive sanitized DTOs only.
- **Why:** Clear trust boundary for later LLM context sanitization in M2.
- **Alternatives:** SQL-only customers without adapter — weaker seam for “banking system” learning objective.

### 7. Failed-attempt lockout
- **Choice:** Persist `failed_answer_count` on the customer (or dedicated table keyed by customer id). Increment only on `incorrect`. At count ≥ 3, set lockout; start/answer/otp paths check lockout first. Provide a test-only reset helper or fixture factory, not a public unlock API in M1.
- **Why:** Matches “persistent customer-level” policy and cross-session lockout scenario.
- **Alternatives:** Session-only counter — rejected; would fail lockout-survives-session requirement.

### 8. Testing strategy
- **Choice:** pytest + FastAPI `TestClient` against a dedicated Postgres test database (or transactional rollback fixtures), synthetic fixtures. Cover: valid/invalid OTP; correct/incorrect/incomplete answers; invalid transitions; expiry; stale challenge id; three-failure lockout; early authorization denial; ignored client success flags.
- **Why:** Acceptance criteria require the journey via API and deterministic tests with observed results at apply time.

### 9. Blueprint alignment note
- **Choice:** During apply, keep `blueprint.md` Milestone 1 API notes consistent with automatic authorization + idempotent `authorize-demo`, and record demo defaults (`required_challenges=3`, lockout threshold=3, session TTL, OTP length) in backend config rather than scattering magic numbers.
- **Why:** User authorized blueprint updates when project needs clarify the security boundary.

## Risks / Trade-offs

- **[Risk] Demo OTP in start response could be mistaken for a production pattern** → Mitigation: gate with `DEMO_EXPOSE_OTP` config; document as learning-only; never log expected identity answers.
- **[Risk] Incomplete-answer heuristics may be under-specified for name/amount edge cases** → Mitigation: define explicit validators in identity service; table-drive tests; prefer clarification over failure on ambiguity.
- **[Risk] Shared local/hosted Postgres pollution across tests** → Mitigation: dedicated test DB name, truncate or rollback per test, never point pytest at production data.
- **[Trade-off] No real crypto for demo auth tokens** → Acceptable for learning demo; use random opaque tokens with expiry, not JWTs with elevated claims.
- **[Trade-off] Leaving `agents/` out until M2** → Slight structure drift from final tree; prefer empty absence over stub packages.

## Migration Plan

1. Add `backend/` project (pyproject/requirements, app package, config, Postgres schema init).
2. Seed synthetic customers and implement services + routes incrementally (session → OTP → challenges → policy).
3. Land pytest suite against a test database; run full deterministic suite before claiming M1 done.
4. Sync `blueprint.md` stack/API notes for PostgreSQL and authorize-demo semantics.
5. Reset demo state by truncating tables or dropping/recreating the demo database — same approach locally and hosted.

## Open Questions

- None that block specs or task breakdown. Demo TTL, OTP length, and exact DOB display format (`DD/MM/YY`) will be set as named config defaults during implementation and documented in README.
