## 1. Single chat composer

- [x] 1.1 Remove Answer/Ask mode switch and dedicated Answer-mode form chrome from `AdaptiveComposer` / `ChatWindow`
- [x] 1.2 Render one message-box composer (placeholder + Send) with step-aware placeholders driven by backend OTP/challenge state
- [x] 1.3 Apply in-input restrictions using existing Zod/filters (OTP digits/length, DOB `DD/MM/YY`, amount/NID/passport/name) without separate form widgets

## 2. Deterministic send routing

- [x] 2.1 On Send, if a verification step is pending and the draft satisfies the active schema, call `verifyOtp` / `submitAnswer` with session/`challenge_id` binding
- [x] 2.2 On Send, if the draft does not satisfy the active verification schema (or no step is pending), call conversation only
- [x] 2.3 Clear the composer after successful verification; adopt next-step restrictions from backend status; disable verification sends on expiry/lockout/in-flight duplicate

## 3. Copy, timeline, and cleanup

- [x] 3.1 Update panel copy to describe one recovery-assistant chat (no Answer/Ask or “Verify OTP” form language)
- [x] 3.2 Keep timeline as assistant prompts + user/verification/system/authorization messages only (no cards)
- [x] 3.3 Remove unused Answer-mode props/wiring from `RecoveryApp` once single-input routing is in place

## 4. Tests

- [x] 4.1 Rewrite harness/chat tests for schema-valid OTP/identity from the single input calling verify APIs
- [x] 4.2 Assert non-matching help/skip text routes to conversation and does not verify or advance
- [x] 4.3 Assert no Answer/Ask chrome, no OTP/identity cards, sequential step restrictions after success, duplicate/expiry/lockout, and PIN reset still backend-gated
- [x] 4.4 Run the frontend test suite and fix regressions
