## Context

See proposal.md for motivation. Today `ChatWindow` owns one free-text composer that always calls `/conversation`, while `ChatMessage` renders interactive `otp_challenge` / `identity_challenge` cards that call `/otp/verify` and `/answer`. Backend APIs, harness guardrails, and authorization gating stay unchanged; this design only reshapes frontend input UX and message rendering.

## Goals / Non-Goals

**Goals:**
- One physical composer region that feels like chat while applying challenge-specific controlled input.
- Explicit Answer vs Ask routing so verification never depends on LLM intent classification.
- Reuse existing Zod schemas and input constraints; keep backend as the security boundary.
- Keep timeline readable: prompts + user bubbles + verification results, no embedded form widgets.

**Non-Goals:**
- Changing conversation-harness, OTP, identity, or authorization backend contracts.
- Letting the LLM parse or verify OTP/identity answers.
- Removing the development demo OTP header display.
- Redesigning the PIN reset demo screen beyond continuing to gate on backend authorization.
- Smart/implicit “guess whether this text is an answer” routing.

## Decisions

### 1. Adaptive composer replaces timeline cards
**Choice:** Remove interactive OTP/identity cards from the message list. Drive input from a single bottom composer whose Answer-mode control set is selected from `session.status` + `current_challenge` (OTP pending → OTP control; else challenge descriptor → DOB/name/amount/NID/passport; else free text if no pending verification).

**Alternatives considered:**
- Keep cards but visually style them as bubbles — still reads as a second input surface.
- Pure free-text chat with backend NLP extraction — crosses the harness trust boundary and expands attack surface.

### 2. Explicit Answer / Ask mode switch
**Choice:** Composer chrome includes Answer | Ask. Default to Answer whenever OTP or an identity challenge is pending. Ask always posts to `/conversation`. Answer posts to verify/answer APIs only.

**Alternatives considered:**
- Implicit schema matching (if text looks like OTP → verify) — brittle and surprising.
- Verify-locked composer with no Ask until step completes — less chatty than desired.

### 3. DOB as a single chat-styled control
**Choice:** Present DOB in Answer mode as one auto-formatted `DD/MM/YY` field (or equivalent single composer control) that still validates with the existing DOB Zod rules, rather than three separate timeline fields.

**Alternatives considered:**
- Keep three segment inputs inside the composer — acceptable fallback if auto-format proves awkward on mobile; still one composer region, not a timeline card.

### 4. Message model simplification
**Choice:** Stop rendering `otp_challenge` / `identity_challenge` as interactive widgets. Timeline retains assistant prompts, `user` messages (including masked/redacted Answer submissions where appropriate), `verification_result`, `system_status`, and `authorization_result`. Active `challenge_id` / session binding lives in app state for Answer submits, not in a card component.

**Alternatives considered:**
- Keep card message types but mark them display-only — unnecessary complexity once inputs leave the timeline.

### 5. Component reuse
**Choice:** Extract or wrap existing controlled-input logic (`OtpInput`, DOB/Name/Amount/NID/Passport schemas and filters) into composer mode renderers inside `ChatWindow` (or a dedicated `AdaptiveComposer` child). `RecoveryApp` keeps orchestration: start/status refresh, `handleOtp` / `handleAnswer` / `handleChat`, authorization gating.

**Alternatives considered:**
- Rewrite validation from scratch — rejected; reuse schemas to avoid drift from bank-style rules.

### 6. Security invariant (unchanged)
**Choice:** Ask-mode and harness responses never call authorize or mutate verification success. PIN reset UI still requires backend `authorization_issued`. Local claims remain ignored.

## Risks / Trade-offs

- **[Risk] Users confuse Ask vs Answer and paste OTP into Ask** → Mitigation: default Answer while pending; clear mode label; Ask-mode copy that values are not verified; existing harness can remind them to use Answer.
- **[Risk] Spec/test suite still asserts embedded cards** → Mitigation: update `frontend-recovery-ui` scenarios and Vitest cases in the same change; treat card absence as an assertion.
- **[Risk] DOB auto-format UX bugs on mobile** → Mitigation: fall back to segmented composer control without reintroducing timeline cards.
- **[Trade-off] Slightly less “form-in-context” proximity to the assistant prompt** → Accepted for single-chat mental model; assistant prompt remains in the timeline immediately above the composer.

## Migration Plan

1. Land frontend UX + tests behind the existing local demo stack (no API migration).
2. Remove or stop mounting timeline card render paths once AdaptiveComposer covers all challenge types.
3. Rollback: revert frontend deploy/commit; backend remains compatible either way because APIs are unchanged.

## Open Questions

- Whether Answer-mode OTP/identity user bubbles should show masked values (e.g. `••••12`) vs full demo values in development — defer to implementation preference; does not change routing or security requirements.
