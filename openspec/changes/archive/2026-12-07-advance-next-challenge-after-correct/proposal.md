## Why

After a correct identity answer the backend advances and returns the next `current_challenge`, but the UI treats API outcome `"correct"` as non-success (`"info"`). The next assistant prompt never appears, the composer stays desynced from the new challenge id, and the recovery chat loop cannot finish through all required challenges to authorization.

## What Changes

- Map backend answer outcomes (`correct`, `incorrect`, `incomplete`) to frontend verification success/failure/incomplete so a correct answer advances the chat loop.
- After a correct answer, always prompt the next backend `current_challenge` (or clear and show authorization when issued) and arm the single composer for that step.
- Keep progress strip in sync with refreshed session status (`completed_challenges`, overall status, authorization).
- Align frontend tests with real API outcome vocabulary instead of mocking `"success"`.
- No backend API contract change; conversation harness remains non-authoritative.

## Capabilities

### New Capabilities

- (none)

### Modified Capabilities

- `frontend-recovery-ui`: Require mapping of backend answer outcomes (`correct` / `incorrect` / `incomplete`) so sequential challenge prompts and composer restrictions advance only on real backend success through the full required-challenge loop to authorization.

## Impact

- Frontend: `RecoveryApp` outcome mapping and post-answer sync; Vitest mocks/assertions in conversation harness tests.
- Backend/API: unchanged (`outcome` remains `correct` | `incorrect` | `incomplete`).
- Conversation harness / LLM: unchanged (still cannot verify or authorize).
