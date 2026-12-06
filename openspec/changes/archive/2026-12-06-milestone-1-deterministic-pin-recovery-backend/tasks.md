## 1. Backend project scaffold

- [x] 1.1 Create `backend/` Python package layout (`app/api`, `app/services`, `app/schemas`, `app/config.py`, `tests/`) with app entrypoint
- [x] 1.2 Add dependency manifests (e.g. `pyproject.toml` / requirements) for FastAPI, Pydantic, uvicorn, pytest, and httpx/TestClient support
- [x] 1.3 Implement settings/config for `DATABASE_URL` (Postgres local/hosted), session TTL, OTP length, `required_challenges` (default 3), lockout threshold (default 3), and `DEMO_EXPOSE_OTP`
- [x] 1.4 Add PostgreSQL schema init and repository helpers for customers, sessions, OTPs, challenges, lockout counters, and demo authorizations
- [x] 1.5 Wire FastAPI app with router mounting under `/api/pin-recovery` and enable OpenAPI docs

## 2. Mock banking and recovery session

- [x] 2.1 Implement `mock_banking` adapter with synthetic customers and backend-only expected verification values
- [x] 2.2 Seed/load synthetic customers into PostgreSQL on startup or via fixture/seed script
- [x] 2.3 Implement recovery session creation service (bind customer, expiry, `OTP_PENDING`, unique `session_id`)
- [x] 2.4 Implement `POST /api/pin-recovery/start` including unknown-customer and locked-out rejection
- [x] 2.5 Implement `GET /api/pin-recovery/{session_id}/status` with backend-computed fields only; ignore client-supplied verification flags
- [x] 2.6 Enforce session expiry checks on all session-scoped operations

## 3. OTP verification

- [x] 3.1 Implement mock OTP generation/persistence on session start (`otp_service`)
- [x] 3.2 Expose OTP only via demo-gated response field and/or test helpers (never in conversational context)
- [x] 3.3 Implement `POST /api/pin-recovery/{session_id}/otp/verify` for correct and incorrect OTP
- [x] 3.4 Reject OTP verify for expired sessions, already-verified sessions, and locked-out customers
- [x] 3.5 On OTP success, transition session to `IDENTITY_PENDING` and trigger one-time challenge plan creation

## 4. Identity challenges and answer verification

- [x] 4.1 On OTP success, select and persist an ordered challenge plan of `required_challenges` distinct types with unique `challenge_id`s
- [x] 4.2 Implement `GET /api/pin-recovery/{session_id}/challenge` returning sanitized descriptors only; reject before OTP success
- [x] 4.3 Implement per-type normalization and classifiers returning `incomplete` | `incorrect` | `correct` for DOB, name, amount, NID, passport
- [x] 4.4 Implement `POST /api/pin-recovery/{session_id}/answer` requiring active `challenge_id`, with replay/stale ID rejection
- [x] 4.5 Advance challenge index only on correct answers; keep active challenge on incorrect; return clarification outcome on incomplete without incrementing failures
- [x] 4.6 Ensure expected answers never appear in challenge/status/authorize response payloads

## 5. Recovery policy and authorization

- [x] 5.1 Persist customer-level failed-answer counting; increment only on incorrect answers
- [x] 5.2 Lock customer after three incorrect answers; block further answers and new usable sessions
- [x] 5.3 Auto-issue short-lived demo authorization when OTP + required challenges succeed; set session `AUTHORIZED`
- [x] 5.4 Implement `POST /api/pin-recovery/{session_id}/authorize-demo` as idempotent retrieval only (no early minting)
- [x] 5.5 Reject answer-before-OTP and early authorization paths as invalid state transitions
- [x] 5.6 Add test-only lockout/session reset helpers or fixtures (no public unlock API)

## 6. Deterministic tests and docs

- [x] 6.1 Add pytest fixtures with isolated Postgres test DB (truncate/rollback) and synthetic customers
- [x] 6.2 Cover OTP valid/invalid, challenge correct/incorrect/incomplete, and all five challenge types at least once
- [x] 6.3 Cover expired session, stale/replayed challenge ID, invalid state transitions, and ignored client success flags
- [x] 6.4 Cover persistent three-failure lockout across session boundary and early-authorization denial
- [x] 6.5 Cover happy-path end-to-end: start → OTP → N challenges → authorized status / authorize-demo retrieval
- [x] 6.6 Add backend README (run API, run tests, demo config notes) and clarify `blueprint.md` authorize-demo as automatic issuance + idempotent retrieval if needed
- [x] 6.7 Run full pytest suite and record actual results before marking Milestone 1 complete
