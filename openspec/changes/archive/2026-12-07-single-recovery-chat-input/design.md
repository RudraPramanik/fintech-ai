## Context

See proposal.md for motivation. Today `AdaptiveComposer` still exposes Answer | Ask chrome and dedicated Answer-mode controls (OTP field, Verify OTP, challenge-specific layouts). Backend verify/answer/conversation routes and harness guardrails stay unchanged; this design collapses the UX to one message box with step-aware restrictions and deterministic send routing.

## Goals / Non-Goals

**Goals:**
- One visual chat input only (placeholder + Send).
- Assistant asks security questions as timeline messages.
- Restrictions live inside that input (filters / Zod), driven by backend status.
- Deterministic routing: schema match → verify/answer; otherwise → conversation.
- Keep security boundary and authorization gating unchanged.

**Non-Goals:**
- LLM deciding whether a message is a correct OTP/identity answer.
- Backend API or harness policy changes.
- Reintroducing timeline cards or a second composer.
- Removing the development demo OTP header.

## Decisions

### 1. Single message-box composer
**Choice:** Remove Answer/Ask toggle and Answer-mode form chrome. Always render one text composer labeled as the recovery assistant chat.

**Alternatives considered:** Keep Answer/Ask but restyle — still reads as two intents / two boxes.

### 2. Deterministic schema routing on Send
**Choice:** When a verification step is pending, parse/validate the draft against the active step schema (existing Zod helpers). If valid → `verifyOtp` / `submitAnswer`. Else → `conversation`. No LLM in the routing path.

**Alternatives considered:**
- Explicit mode switch — rejected by product direction.
- Digits-only lock that blocks all help while OTP pending — too harsh for “same AI chat.”

### 3. In-input restrictions
**Choice:**
- OTP pending: strip non-digits; enforce max length; placeholder hints 6-digit OTP.
- DOB pending: accept typed `DD/MM/YY` (auto-format optional); validate with existing DOB rules on send.
- Amount/NID/passport: reuse existing character filters where helpful; always Zod-validate on send.
- Registered name: free text; Zod non-empty on verification route.

**Alternatives considered:** Separate DOB segment widgets — rejected (second input feel).

### 4. Ambiguous OTP-looking help text
**Choice:** Only a complete schema-valid OTP (exact length digits) routes to verify. Shorter digit strings or mixed text route to conversation (or local “enter the full OTP” UX error without calling verify when clearly incomplete digits-only draft — prefer local block for empty; for partial digits, local incomplete message is acceptable).

**Alternatives considered:** Always verify any digit string — unsafe/noisy.

### 5. Component shape
**Choice:** Refactor `AdaptiveComposer` into a single-chat composer (or rename) owned by `ChatWindow`; `RecoveryApp` keeps orchestration and passes `answerControl` / session binding for routing only—not for rendering a second UI.

## Risks / Trade-offs

- **[Risk] User pastes OTP into a help sentence** → Mitigation: only exact schema match verifies; otherwise conversation.
- **[Risk] Name answers collide with help phrasing** → Mitigation: when `registered_name` is active, prefer verification route for non-empty trimmed text that passes `nameSchema`; very short/empty blocked locally. Accept residual ambiguity as demo trade-off; do not use LLM to decide correctness.
- **[Risk] Regression of Answer/Ask tests** → Mitigation: rewrite tests around single-input routing in the same change.
- **[Trade-off] Less explicit “I’m answering vs asking”** → Accepted for single-assistant mental model.

## Migration Plan

1. Replace AdaptiveComposer UI with single chat input + routing.
2. Update frontend tests; run Vitest.
3. No backend migration; rollback by reverting frontend.

## Open Questions

- Whether DOB auto-slash formatting is required on first implementation vs plain `DD/MM/YY` typing with Zod on send — defer to implementer preference; both satisfy the spec.
