## Context

See proposal.md for motivation. Today the Harbor Ledger PIN recovery demo is a multi-panel layout in `RecoveryApp`:

| Area | Current role | Change needed |
| --- | --- | --- |
| `VerificationStatus` | Large status panel with OTP/progress/authorization + demo OTP | Shrink to compact header progress; no forms |
| `ChatWindow` + `ChatMessage` | Standalone “Recovery assistant” text log (`user`/`assistant`/`system`) | Become the sole recovery surface; render typed timeline messages including interactive cards |
| `OtpInput` (via side panel) | Separate “OTP verification” panel when `showOtp` | Embed as `otp_challenge` card in the timeline after session start |
| `ChallengeInput` + typed inputs | Separate “Identity challenge” panel when `showChallenge` | Embed as `identity_challenge` cards; keep DOB/Name/Amount/NID/Passport controlled inputs |
| `PinResetDemo` | Side-column panel gated on `authorization_issued` | Keep backend gate; place after authorization result in the flow (timeline/below conversation), never unlocked by chat or local claims |
| `lib/types.ChatMessage` | `{ id, role, content }` only | Expand message model for challenge linkage and result types |
| `lib/api.ts` | Existing start/OTP/answer/conversation/status/authorize-demo clients | Unchanged contracts; wire submissions from embedded cards only |

Constraints: do not change backend security rules, agents, or auth workflow; frontend-only verification flags remain non-authoritative; sensitive values must stay out of LLM context/logs/traces; never send a new PIN through the LLM.

## Goals / Non-Goals

**Goals:**
- One chronological conversation timeline as the recovery UX.
- Verification only via embedded cards → existing verify endpoints.
- Natural chat for clarification without controlling challenge/OTP/authorization state.
- Compact header progress; authorization-gated PIN reset preserved.
- Frontend tests covering the required conversational security/UX behaviors.
- Preserve and continue passing existing backend tests unchanged.

**Non-Goals:**
- Backend policy, session lockout/expiry, challenge selection, or authorize-demo changes.
- New agents, tools, or authentication workflow changes.
- Real banking PIN collection or production PIN-reset integration.
- Redesigning demo customer selection / session start beyond fitting the new shell.

## Decisions

### 1. Timeline-owned message store in `RecoveryApp`
**Choice:** Keep orchestration in `RecoveryApp` (session, status, busy flags, API calls) and store a typed `ConversationMessage[]` that the chat surface renders. Append OTP/challenge cards when backend status introduces them; append `verification_result` / `authorization_result` from API responses.

**Why:** Minimizes churn versus inventing a new state library; mirrors current ownership of `handleOtp` / `handleAnswer` / `handleChat`.

**Alternatives considered:** Fully presentational chat with a separate store/reducer — clearer long-term, but heavier for this demo; deferred unless state bugs appear.

### 2. Expand `ChatMessage` into discriminated conversation message types
**Choice:** Replace/extend `ChatMessage` with a discriminated union including at least:
`assistant`, `user`, `otp_challenge`, `identity_challenge`, `verification_result`, `system_status`, `authorization_result`. Challenge variants carry `sessionId`, `challengeId` (identity), descriptor fields, and UI state (`active` | `submitted` | `disabled`).

**Why:** Spec requires typed messages and challenge linkage; rendering and duplicate-submit guards need explicit state, not inferred from side panels.

**Alternatives considered:** Keep text-only messages and portal inputs below the log — fails the unified-timeline requirement.

### 3. Collapse layout: single conversation column
**Choice:** Remove `recovery-grid` forms column. `ChatWindow` (or renamed conversation shell) owns timeline + bottom composer. Compact progress moves into header (refactor `VerificationStatus` into a slim header strip). `PinResetDemo` appears only when `status.authorization_issued` is true from backend (same gate), typically below/after the authorization result in the conversation shell.

**Why:** Matches mobile-banking conversational UX; eliminates competing panels.

**Alternatives considered:** Keep forms visually “card-like” but still outside the log — still violates “one conversation container.”

### 4. Challenge sequencing driven only by backend status transitions
**Choice:** On OTP success / answer success, refresh status and append the next challenge card only when `current_challenge.challenge_id` is new. Do not remove historical cards; disable completed ones. Chat path continues to call only `api.conversation` and may refresh sanitized context for display, but must not append a new challenge card unless authoritative status says so (re-fetch if drift suspected — keep existing drift guard).

**Why:** Preserves “LLM must not control active challenge / outcome / attempts / authorization.”

### 5. Duplicate submission prevention at card + busy-key level
**Choice:** Disable the submitting card while `busy` is `otp`/`answer`; after success or session blocked (`EXPIRED` / `locked_out`), permanently disable that card. Ignore submit handlers if `challengeId` no longer matches active backend challenge or card state is not `active`.

**Why:** Spec requires duplicate prevention without backend changes.

### 6. Reuse existing controlled inputs; restyle as chat cards
**Choice:** Keep `OtpInput`, `DateOfBirthInput`, `NameInput`, `AmountInput`, `NidInput`, `PassportInput`, and Zod schemas. Adapt `ChallengeInput` from panel wrapper to in-message card wrapper (question + type hint + input). Apply CSS so cards read as interactive chat elements, not dashboard panels.

**Why:** Avoids reimplementing validation/keyboard behavior already covered by tests.

### 7. Testing strategy
**Choice:** Extend/replace frontend component tests around the conversation shell (prefer integration-style tests of `RecoveryApp` with mocked `api`) for: embedded OTP verify, chat OTP non-verify, in-timeline challenge render, incomplete clarification, wrong answer, sequential next challenge, skip non-advance, chat non-authorize, duplicate submit, expiry/lockout disable, PIN reset gate. Keep existing input-unit tests where still valid. Run backend suite unchanged to prove no regressions.

**Why:** Many new behaviors are orchestration-level and need mocked API sequencing.

## Risks / Trade-offs

- [Historical timeline grows with every challenge] → Mitigation: append-only with disabled past cards; acceptable for short recovery flows.
- [Status refresh race duplicates challenge cards] → Mitigation: dedupe by `challenge_id` before append; only append on id change.
- [Chat context refresh looks like state mutation] → Mitigation: keep chat from calling verify/authorize; re-fetch authoritative status on unexpected challenge drift.
- [CSS rewrite breaks visual regression expectations] → Mitigation: preserve Harbor Ledger brand tokens; change structure, not brand identity.
- [Broader `RecoveryApp` tests become brittle] → Mitigation: mock `api` module at boundary; assert endpoint calls and DOM test ids rather than internal state.

## Migration Plan

1. Implement types + conversation rendering behind the existing page entry (`app/page.tsx` → `RecoveryApp`).
2. Remove side-panel OTP/challenge mounts once timeline cards work.
3. Update frontend tests; run frontend then backend suites.
4. No data migration; demo-only client state. Rollback = revert frontend change set; backend untouched.

## Open Questions

- None material for planning; demo OTP display can remain a small header/system hint for the demo harness without becoming a verification form.
