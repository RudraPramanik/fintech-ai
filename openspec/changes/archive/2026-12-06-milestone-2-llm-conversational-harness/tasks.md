## 1. Dependencies and harness scaffold

- [x] 1.1 Add LangGraph and chosen LLM SDK dependencies to `backend/pyproject.toml` (keep Fake provider usable without a live API key)
- [x] 1.2 Extend settings/config for `LLM_PROVIDER`, `LLM_API_KEY`, model name, timeout, retry budget, and fallback message defaults
- [x] 1.3 Create `backend/app/harness/` package (`provider`, `context`, `tools`, `graph`, `schemas`, `service`) without modifying verification service contracts
- [x] 1.4 Document new env vars in `backend/.env.example` and update `backend/README.md` for conversation usage

## 2. LLM provider and conversational schemas

- [x] 2.1 Define Pydantic `ConversationDecision` (intent literal union + `response_message`) and conversation request/response API schemas
- [x] 2.2 Implement `LLMProvider` protocol/ABC with structured classify (and optional generate) methods
- [x] 2.3 Implement `FakeLLMProvider` with scripted/deterministic decisions for tests
- [x] 2.4 Implement one real provider adapter behind config, with timeout, bounded retries, and malformed-output rejection
- [x] 2.5 Implement safe fallback path that returns a non-success claim message and sets `fallback=true` without touching security state

## 3. Sanitized context and restricted tools

- [x] 3.1 Implement `build_sanitized_context(session)` using only status/challenge descriptor fields (blueprint §6 shape)
- [x] 3.2 Ensure harness modules never import or pass expected OTP/identity secrets from `mock_banking`
- [x] 3.3 Implement allowlisted tools: `get_current_challenge`, `get_recovery_status`, `get_help_text`
- [x] 3.4 Reject unknown tool names and refuse security-mutating names (`mark_verified`, `skip_challenge`, `reset_attempts`, `enable_pin_reset`, etc.)
- [x] 3.5 Verify tool results never include expected verification secrets

## 4. LangGraph orchestration and conversation API

- [x] 4.1 Implement StateGraph nodes: input validation → intent classification → conditional routing → response generation → output validation
- [x] 4.2 Route help/irrelevant/injection/clarification/skip/answer-related intents without calling OTP or answer verification services
- [x] 4.3 Implement conversation service that loads session, builds sanitized context, invokes graph, returns assistant message + context
- [x] 4.4 Add `POST /api/pin-recovery/{session_id}/conversation` and wire it in FastAPI; reject unknown/expired/locked sessions
- [x] 4.5 Keep OTP/answer submission exclusively on existing verification routes (no chat-side verification side effects)
- [x] 4.6 Ignore client-supplied verified/authorized flags on the conversation request

## 5. Adversarial tests and regression

- [x] 5.1 Add harness/unit tests for valid structured decisions, malformed output rejection, timeout/fallback, and unknown tools
- [x] 5.2 Add adversarial tests: prompt injection does not change status/counters/authorization; hallucinated success does not authorize
- [x] 5.3 Add tests: irrelevant messages and skip requests do not advance challenges; secret values absent from context/prompts/responses
- [x] 5.4 Add API tests for conversation happy path (help/clarification) against a live session in OTP or identity-pending state
- [x] 5.5 Re-run full Milestone 1 deterministic suite and ensure all prior assertions still pass
- [x] 5.6 Run full pytest suite and record actual results before marking Milestone 2 complete

## 6. Blueprint and docs sync

- [x] 6.1 Update `blueprint.md` architecture diagram persistence wording from SQLite to PostgreSQL
- [x] 6.2 Note the conversation route beside verification routes in blueprint/README without expanding into Milestone 3 frontend scope
- [x] 6.3 Confirm non-goals remain intact: no frontend, no M4 eval runner, no mutating agent tools
