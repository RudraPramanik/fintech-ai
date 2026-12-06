## Why

Milestone 1 already enforces PIN recovery as a deterministic security boundary. Milestone 2 adds a LangGraph conversational harness so users can ask for help, clarify steps, and talk naturally—without giving the LLM authority over OTP verification, challenge selection, attempt counters, or PIN-reset authorization.

## What Changes

- Add an LLM provider abstraction with structured-output support, timeouts, retries, and safe fallback responses.
- Add a conversation manager and LangGraph graph for input validation → intent classification → conditional routing → response generation → output validation.
- Expose a conversation API that accepts free-text messages for an existing recovery session and returns natural-language guidance plus sanitized session context.
- Implement a restricted tool registry limited to read-only conversational helpers (`get_current_challenge`, `get_recovery_status`, `get_help_text`).
- Build sanitized session context for the model from backend status/challenge descriptors only; never include expected OTP or identity values.
- Keep OTP and identity answer submission on the existing verification routes (direct FastAPI → security services), not through the LLM.
- Add adversarial and harness tests proving model manipulation cannot change security state; preserve all Milestone 1 tests.
- Do not build the Next.js frontend or Milestone 4 eval suite in this change.

## Capabilities

### New Capabilities

- `conversation-harness`: Conversation API, LangGraph orchestration, intent classification, response generation, sanitized model context, and routing that never performs authentication decisions.
- `llm-provider`: Provider-agnostic LLM interface with structured outputs, timeouts, retries, malformed-output rejection, and safe fallbacks.
- `restricted-tools`: Narrowly scoped, non-authoritative tools the model may call; unknown and security-mutating tools are rejected.
- `harness-adversarial-safety`: Guarantees that prompt injection, hallucinated success, irrelevant chat, and unauthorized tool use cannot alter recovery workflow state or authorize PIN reset.

### Modified Capabilities

- (none — Milestone 1 recovery-session, otp-verification, identity-challenge, and recovery-policy requirements remain authoritative; this change consumes their sanitized APIs without changing verification semantics)

## Impact

- **Code:** Extend `backend/` with conversation routes, LangGraph graph modules, LLM provider interface + stub/fake for tests, tool registry, context sanitizer, and harness tests. No frontend package yet.
- **APIs:** New conversation endpoint(s) under `/api/pin-recovery/{session_id}/conversation` (or equivalent); existing verification endpoints unchanged in contract.
- **Dependencies:** LangGraph, LLM SDK(s) behind an abstraction, plus test doubles so CI does not require a live provider.
- **Systems:** Same PostgreSQL demo persistence as Milestone 1; optional Langfuse remains out of scope until later.
- **Blueprint sync:** Align architecture diagram wording with PostgreSQL (Milestone 1 already uses `DATABASE_URL` / PostgreSQL, not SQLite).
- **Downstream:** Unlocks Milestone 3 (controlled challenge UI + chat) against a harness that cannot mint authorization.
