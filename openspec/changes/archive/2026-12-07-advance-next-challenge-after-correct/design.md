## Context

See proposal.md for motivation. Backend `submit_answer` already returns `outcome` as `correct` | `incorrect` | `incomplete`, advances `current_challenge_index` on correct answers, returns the next challenge descriptor, and issues demo authorization when completed challenges meet `required_challenges`. Frontend `RecoveryApp.outcomeFromAnswer` only treats `"success"` / `"passed"` as success, so `succeeded` stays false after real API responses and `syncChallengeFromStatus` is skipped.

## Goals / Non-Goals

**Goals:**
- Treat API `correct` as success so the single-chat loop prompts and arms every subsequent challenge through authorization.
- Keep progress strip aligned with backend status after each answer.
- Fix tests to mock real outcome values so regressions are caught.

**Non-Goals:**
- Changing backend outcome enum or recovery policy thresholds.
- Teaching the LLM/harness to invent or ask the next challenge.
- Changing Zod routing, AdaptiveComposer schema matching, or conversation authority rules.
- Reducing `required_challenges` for demos.

## Decisions

1. **Map API outcomes explicitly in the frontend**
   - `correct` (+ optional aliases `success` / `passed`) → success
   - `incorrect` / failure-like → failure
   - `incomplete` / clarification-like → incomplete
   - Rationale: smallest fix at the broken boundary; backend contract stays stable.
   - Alternatives considered: change backend to emit `success` (unnecessary **BREAKING** for existing tests/clients); advance solely from `current_challenge` id change without reading outcome (works for happy path but muddies incomplete/incorrect handling).

2. **Keep prompting via existing `syncChallengeFromStatus` / `appendIdentityPrompt`**
   - On success, refresh status then sync; on authorization, existing authorization path remains.
   - Prefer status refresh as source of truth for progress counters; submit response may also carry `current_challenge` for immediate prompt if already present.
   - Alternatives considered: prompt only from submit payload without status refresh (faster but progress strip can lag).

3. **Do not widen chat into a verification authority**
   - Desync mitigation is fixing success detection / active challenge id sync, not letting conversation submit answers.
   - Alternatives considered: when `answerDisabled` due to id mismatch, auto-heal from status (optional polish; not required if mapping is fixed).

## Risks / Trade-offs

- [Tests still mock `success` elsewhere] → Grep and update conversation-harness / related mocks to `correct`.
- [Alias retention hides future vocabulary drift] → Prefer asserting `correct` in new/updated tests; keep aliases only as defensive mapping.
- [User expects AUTHORIZED after one identity answer] → Document that `required_challenges` (default 3) still applies; status stays `IDENTITY_PENDING` until the plan completes.

## Migration Plan

1. Ship frontend-only fix and rebuild/restart the frontend container or `npm run dev`.
2. No DB or API migration.
3. Rollback: revert frontend outcome mapping if needed; backend unchanged.

## Open Questions

- None material for implementation; demo `required_challenges` remains as configured.
