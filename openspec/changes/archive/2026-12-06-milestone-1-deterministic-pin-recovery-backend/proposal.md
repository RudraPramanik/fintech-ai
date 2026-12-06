## Why

The PIN reset harness needs a deterministic security backend before any LLM or frontend exists. Milestone 1 establishes the sole authority for authentication and authorization decisions so later conversational and UI layers cannot invent or bypass verification outcomes.

## What Changes

- Scaffold a FastAPI + Python backend under `backend/` with configuration, Pydantic schemas, and PostgreSQL persistence (local and hosted via `DATABASE_URL`).
- Add a mock banking adapter with synthetic customers and backend-only expected verification values.
- Implement recovery session creation, mock OTP generation/verification, and session status APIs.
- Implement backend-controlled identity challenge selection, answer verification (including incomplete vs incorrect), challenge IDs, and replay protection.
- Enforce a persistent three-failure customer-level lockout and issue short-lived demo authorization only after OTP plus the required successful challenges.
- Prefer automatic authorization as a backend state transition when all requirements pass (no client- or LLM-callable grant).
- Add OpenAPI docs and deterministic pytest coverage for success, failure, expiry, replay, lockout, and early-authorization rejection.
- Keep expected answers server-side; do not implement LLM, LangGraph, or frontend in this change.

## Capabilities

### New Capabilities

- `recovery-session`: Create and manage PIN recovery sessions, including binding, expiry, status, and sanitized challenge descriptors for clients.
- `otp-verification`: Generate and verify mock OTPs for a recovery session without real SMS delivery.
- `identity-challenge`: Select and persist challenge order, verify supported challenge answers, distinguish incomplete from incorrect answers, and protect against stale/replayed challenge IDs.
- `recovery-policy`: Apply persistent failed-attempt lockout and issue backend-controlled demo authorization only after all verification requirements pass.

### Modified Capabilities

- (none — greenfield; no existing specs under `openspec/specs/`)

## Impact

- **Code:** New `backend/` tree (API routes, services, schemas, config, PostgreSQL models/repos) aligned with the blueprint repository structure; no frontend or agent packages yet.
- **APIs:** New PIN recovery endpoints under `/api/pin-recovery/*` as the sole client interface for Milestone 1.
- **Dependencies:** FastAPI, Pydantic, SQLAlchemy + psycopg (PostgreSQL), pytest; optional Hypothesis later, not required for M1 acceptance.
- **Systems:** Synthetic demo against local or hosted PostgreSQL — no real banking, OTP, or PIN systems.
- **Downstream:** Unlocks Milestone 2 (LangGraph harness) and Milestone 3 (Next.js UI) against a proven security boundary.
