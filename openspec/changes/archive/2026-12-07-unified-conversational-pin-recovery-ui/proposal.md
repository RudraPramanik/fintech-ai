## Why

The PIN recovery demo currently splits guidance and verification across a standalone chat panel plus separate OTP and identity forms. That layout fights the intended UX: customers should experience recovery as one conversational timeline where assistant prompts and interactive verification cards appear together, while ordinary chat never verifies answers or unlocks PIN reset.

## What Changes

- **BREAKING (UI layout)**: Remove the side-by-side Recovery Assistant + OTP/identity form columns; replace with a single conversation container.
- Embed OTP and identity challenge inputs as interactive chat cards in the timeline, linked to backend session/challenge IDs.
- Expand conversation message types beyond `user` / `assistant` / `system` to include OTP/identity challenge cards, verification results, system status, and authorization results.
- Keep one ordinary chat composer for clarification and natural language; chat submissions continue to hit only the conversation API and never verification endpoints.
- Compact progress (OTP, challenges completed/required, overall status) into the interface header; status area must not host verification forms.
- Show the simulated PIN reset UI only after backend `authorization_issued` (unchanged security rule).
- Add/extend frontend tests covering embedded verification, chat-vs-verify separation, sequential challenges, skip refusal, duplicate submission prevention, expiry/lockout, and authorization gating.
- Preserve all existing backend APIs, security rules, agents, and authentication workflow unchanged.

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `frontend-recovery-ui`: Replace multi-panel recovery UX requirements with a unified conversational harness — timeline-embedded OTP/challenge cards, typed conversation messages, header-only progress, and stronger chat-vs-verification separation scenarios.

## Impact

- **Frontend**: `RecoveryApp`, `ChatWindow`, `ChatMessage`, `ChallengeInput`, `VerificationStatus`, `PinResetDemo`, `lib/types.ts`, related styles, and frontend Vitest suites under `frontend/components/__tests__/`.
- **Backend**: No API or policy changes; existing OTP verify, answer verify, conversation, status, and authorize-demo endpoints remain the sole sources of truth.
- **Specs**: Delta only for `frontend-recovery-ui`; backend specs (`otp-verification`, `identity-challenge`, `conversation-harness`, `recovery-session`, `recovery-policy`, etc.) stay as-is.
- **Dependencies**: No new agents, auth flows, or third-party packages expected; reuse existing controlled inputs (`OtpInput`, DOB/Name/Amount/NID/Passport).
