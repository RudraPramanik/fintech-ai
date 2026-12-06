## Why

The adaptive composer still presents verification as a distinct Answer form (OTP field, Verify OTP, Answer/Ask switch), so users experience a second input beside the recovery assistant. PIN recovery should feel like one AI chat only: the harness asks security questions in the timeline, and the user always types in the same chat input, with bank-style restrictions applied inside that input—not via separate form chrome.

## What Changes

- **BREAKING (UI)**: Remove the Answer | Ask mode switch and all dedicated Answer-mode form controls (OTP field chrome, DOB segments, challenge-specific form layouts, Verify OTP / Submit buttons as form language).
- Keep exactly one chat composer that always looks like a message box (placeholder + Send).
- Apply step-aware input restrictions inside that same composer (e.g. OTP digits/length; DOB format validation; amount/NID/passport filters) driven by backend session status.
- Route sends deterministically without LLM judgment: when a verification step is pending and the submitted text satisfies the active step’s schema, call OTP verify or answer APIs; otherwise call the conversation (harness) API.
- Assistant security prompts and verification results remain ordinary timeline messages; no separate question widgets or second inputs.
- Preserve the security boundary: harness never verifies or authorizes; PIN reset stays gated on backend authorization; demo OTP header may remain for development.
- Update frontend specs and tests for single-input routing and controlled chat constraints.

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `frontend-recovery-ui`: Replace adaptive Answer/Ask composer requirements with a single recovery-assistant chat input that embeds restrictions and routes verification vs guidance from one Send action.

## Impact

- **Frontend**: `AdaptiveComposer`, `ChatWindow`, `RecoveryApp`, related styles/copy, and Vitest suites under `frontend/components/__tests__/`. Existing Zod schemas reused; dedicated timeline cards remain absent.
- **Backend**: No API or harness policy changes expected.
- **Specs**: Delta only for `frontend-recovery-ui`.
- **Dependencies**: No new packages or agents.
