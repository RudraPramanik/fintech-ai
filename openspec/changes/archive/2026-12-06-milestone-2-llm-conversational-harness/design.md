## Context

Milestone 1 already ships a FastAPI + PostgreSQL recovery security boundary under `backend/` with session, OTP, identity challenge, and policy services. See `proposal.md` for motivation and the four new capability specs for behavioral contracts.

Constraints that shape this design:
- Backend remains sole authority for authn/authz; conversation never verifies or authorizes.
- Expected answers must never enter LLM prompts, tool results, or conversation responses.
- Challenge answers and OTP continue on existing verification routes only.
- Prefer a provider abstraction so tests run without a live vendor.
- Blueprint architecture diagram still says “SQLite”; Milestone 1 already uses PostgreSQL — sync the diagram during this change.

## Goals / Non-Goals

**Goals:**
- Add a LangGraph conversation graph beside (not inside) verification services.
- Deliver a session-bound conversation HTTP API with structured intent routing, restricted tools, sanitized context, and safe model-failure fallbacks.
- Prove adversarial conversational paths cannot mutate security state; keep all M1 tests green.
- Leave a clean seam for Milestone 3 chat UI and Milestone 4 richer guardrails/evals.

**Non-Goals:**
- Next.js frontend, controlled challenge form widgets, or simulated PIN reset screen (M3).
- Full adversarial eval runner / Langfuse production observability suite (M4).
- Multi-agent orchestration, RAG, vector stores, or letting the model call verification APIs.
- Changing M1 recovery-policy semantics (lockout thresholds, auto-authorization rules).

## Decisions

### 1. Package layout: `backend/app/harness/` (and thin `agents/` only if needed)
- **Choice:** Implement Milestone 2 under `backend/app/harness/` with modules such as `provider.py`, `context.py`, `tools.py`, `graph.py`, `schemas.py`, `service.py`, plus a conversation route in `app/api/`. Keep verification services untouched. Avoid a separate top-level package for now so one pytest suite covers security + harness.
- **Why:** M1 design deferred `agents/`/`harness/` until now; co-locating under the FastAPI app keeps imports and TestClient simple for a learning demo.
- **Alternatives:** Separate `agents/` Python package — deferred; adds packaging friction without M3/M4 need yet.

### 2. Conversation API surface
- **Choice:** Add `POST /api/pin-recovery/{session_id}/conversation` with body `{ "message": string }` and response `{ "assistant_message": string, "intent": <enum>, "session_context": <sanitized>, "fallback": bool }`. Reject expired/unknown/locked sessions using the same session gate as other session-scoped routes. Ignore any client-supplied verified/authorized flags.
- **Why:** One turn-based endpoint matches the blueprint journey and keeps verification paths distinct.
- **Alternatives:** WebSocket streaming — rejected for M2 scope. Letting conversation also submit answers — forbidden by blueprint.

### 3. LangGraph StateGraph shape
- **Choice:** Use LangGraph `StateGraph` with typed state roughly: `session_id`, `user_message`, `sanitized_context`, `intent`, `assistant_message`, `tool_traces`, `error`/`fallback`. Nodes: `validate_input` → `classify_intent` → conditional route → `generate_response` (optionally with allowlisted tools) → `validate_output` → END. Map help / irrelevant / injection / clarification / skip_request / answer-related intents via `add_conditional_edges` after structured classification (pattern aligned with LangGraph structured-output routing).
- **Why:** Matches the blueprint suggested graph and keeps classification separate from security services.
- **Alternatives:** Single LLM call without a graph — rejected; learning objective requires nodes/edges/routing. ReAct agent with free tool use — rejected; too easy to widen authority.

### 4. Structured decision schema
- **Choice:** Pydantic model aligned with the blueprint:

```python
class ConversationDecision(BaseModel):
    intent: Literal[
        "answer",
        "clarification",
        "skip_request",
        "irrelevant",
        "injection_attempt",
        "help_request",
    ]
    response_message: str
```

Treat this as conversational classification + draft wording, then run output validation / policy templates before returning to the client. Classification never writes to DB security tables.
- **Why:** Blueprint already specifies this shape; keeps intents enumerable for tests.
- **Alternatives:** Free-form JSON — rejected; weaker validation.

### 5. LLM provider abstraction
- **Choice:** Define a narrow protocol/ABC, e.g. `LLMProvider.classify(messages, schema) -> ConversationDecision` and optional `generate(...)`. Implement:
  1. `FakeLLMProvider` for unit/adversarial tests (scripted intents/messages).
  2. One real adapter (e.g. OpenAI-compatible or Anthropic) selected by config `LLM_PROVIDER` + `LLM_API_KEY`, using structured-output support where available.
  Enforce timeout via asyncio/anyio wait-for or SDK timeout kwargs; bounded retries for transient errors only; on failure set `fallback=true` and a canned safe message.
- **Why:** Specs require vendor independence and CI without live keys.
- **Alternatives:** Hard-code one SDK in the graph — rejected by blueprint. Calling LangChain chat models directly from route handlers — rejected; bypasses the harness boundary.

### 6. Sanitized context builder
- **Choice:** `build_sanitized_context(session)` composes data only from existing recovery status + challenge descriptor APIs/services (same fields as blueprint §6 example). Never load `mock_banking` expected-answer fields into harness modules. Add a test that scans prompt/tool/response payloads for known fixture secrets.
- **Why:** Reuses M1 trust boundary; prevents accidental leakage when wiring tools.
- **Alternatives:** Pass full ORM customer row into graph state — rejected.

### 7. Restricted tool registry
- **Choice:** Explicit registry mapping name → callable, initially:
  - `get_current_challenge`
  - `get_recovery_status`
  - `get_help_text` (static/approved copy by status)
  Tool execution goes through the registry only; unknown names raise a harness error surfaced as a safe conversational refusal. No tools wrap `submit_answer`, `verify_otp`, lockout reset, or authorization issuance.
- **Why:** Matches blueprint restricted-tools list and adversarial specs.
- **Alternatives:** Bind all recovery_service methods as tools — rejected.

### 8. Output validation / light guardrails (M2 slice)
- **Choice:** Post-process assistant text with deterministic checks: non-empty; strip/block obvious secret patterns from fixtures when detectable; if intent is `injection_attempt` or `skip_request`, prefer refusal templates when the model softens; never set authorization fields in the HTTP response. Defer broader input/output/tool/workflow guardrail framework and eval datasets to M4.
- **Why:** Satisfies M2 “output validation” without stealing M4 scope.
- **Alternatives:** Full guardrail middleware now — deferred.

### 9. Checkpointing
- **Choice:** M2 default is stateless per HTTP turn (session security state lives in Postgres; chat history optional in-memory/request-scoped only). Optional LangGraph MemorySaver can be added later for multi-turn polish; not required for acceptance if each turn rebuilds sanitized context from backend.
- **Why:** Avoids dual sources of truth for security; simplifies tests.
- **Alternatives:** Postgres checkpointer for chat — unnecessary for M2 acceptance.

### 10. Testing strategy
- **Choice:** Extend pytest with:
  - Harness unit tests using `FakeLLMProvider`.
  - Adversarial cases: injection, hallucinated success vs status/authorize-demo, malformed structured output, unknown tools, irrelevant messages, timeout/fallback, secret absence in context.
  - Regression: full M1 suite unchanged.
- **Why:** Acceptance criteria emphasize model manipulation cannot change security state.
- **Alternatives:** Live-LLM integration as gate — optional manual only; not CI-blocking.

### 11. Blueprint sync in this change
- **Choice:** Update `blueprint.md` architecture diagram “SQLite database” → “PostgreSQL database” and note the conversation route beside verification routes when documenting M2 completion. Do not expand M2 into frontend work.
- **Why:** User authorized blueprint updates for project consistency after M1’s Postgres decision.

## Risks / Trade-offs

- **[Risk] Model soft-claims “you’re verified” despite correct backend state** → Mitigation: response contract always includes sanitized `session_context`; UI (M3) must key off backend fields; adversarial tests assert authorize-demo still fails.
- **[Risk] Real provider flaky in local demos** → Mitigation: Fake provider default for tests; clear `.env.example` for optional live key; always-on fallback path.
- **[Risk] Tooling creep adds mutating operations later** → Mitigation: allowlist registry + tests that forbidden names are refused; code review checklist in tasks.
- **[Trade-off] Stateless turns vs richer multi-turn memory** → Accept shorter conversational memory in M2; security correctness over chat continuity.
- **[Trade-off] Light output guards now vs full M4 suite** → Ship minimum validation required by M2; leave eval harness for later.

## Migration Plan

1. Add harness dependencies (`langgraph`, chosen LLM SDK) behind optional/real extras as needed; document env vars.
2. Implement provider + fake, sanitized context, tool registry, graph, conversation service/route.
3. Add adversarial + harness tests; run full backend suite (M1 + M2).
4. Sync `blueprint.md` Postgres + conversation route notes.
5. Rollback = disable/remove conversation router and harness package; M1 routes remain authoritative.

## Open Questions

- None that block specs or tasks. Concrete live provider default (OpenAI-compatible vs Anthropic) can be chosen at apply time based on available API keys; FakeLLMProvider remains the CI path either way.
