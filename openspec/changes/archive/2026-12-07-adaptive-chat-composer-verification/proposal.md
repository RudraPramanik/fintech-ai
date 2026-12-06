## Why

The unified recovery timeline still presents verification as embedded OTP/identity cards inside the scrollback, which feels like a second chatbot beside the free-text composer. Users should experience one chat: the harness asks in bubbles, and they answer in a single adaptive composer that keeps bank-style controlled input rules while verification and authorization stay on the existing deterministic APIs.

## What Changes

- **BREAKING (UI)**: Remove timeline-embedded OTP and identity challenge cards as interactive input surfaces.
- Replace them with one adaptive chat composer whose mode is driven by backend session state (OTP pending, active identity challenge, or free guidance).
- Keep controlled-input constraints in the composer (OTP digits/length, DOB format, amount numeric, NID/passport string rules) using the existing Zod schemas / input behaviors.
- Add an explicit Answer vs Ask mode switch so users can still request clarification without treating free text as a verification answer.
- Route Answer-mode submits to OTP verify / answer APIs; route Ask-mode submits only to the conversation (harness) API.
- Show user verification attempts and backend results as ordinary timeline messages (not interactive cards).
- Preserve the security boundary: harness/LLM never verifies, never authorizes, never advances challenges; PIN reset remains gated on backend authorization.
- Keep the development demo OTP affordance in the status/header area for now.
- Update frontend tests to cover adaptive composer modes, controlled input, Answer/Ask routing, and the unchanged security gates.

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `frontend-recovery-ui`: Replace embedded verification-card requirements with a single adaptive composer UX (controlled Answer mode + Ask mode), timeline prompts/results without interactive cards, and updated chat-vs-verify separation scenarios that still forbid harness authorization.

## Impact

- **Frontend**: `RecoveryApp`, `ChatWindow`, `ChatMessage`, `ChallengeInput`, OTP/identity input components (re-homed or composed into the adaptive composer), types/message model, styles, and Vitest suites under `frontend/components/__tests__/`.
- **Backend**: No API or policy changes expected; existing `/conversation`, `/otp/verify`, `/answer`, status, and authorize-demo endpoints remain the sole sources of truth.
- **Specs**: Delta only for `frontend-recovery-ui`. Backend capabilities (`conversation-harness`, `harness-guardrails`, `otp-verification`, `identity-challenge`, `recovery-policy`, etc.) unchanged.
- **Dependencies**: No new agents, auth flows, or third-party packages expected; reuse existing Zod schemas and controlled-input rules.
