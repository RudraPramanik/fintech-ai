## 1. Composer state and routing

- [x] 1.1 Add Answer/Ask composer mode state in `RecoveryApp` / `ChatWindow`, defaulting to Answer whenever OTP is pending or an identity challenge is active
- [x] 1.2 Wire Answer-mode submit to existing `handleOtp` / `handleAnswer` paths and Ask-mode submit only to `handleChat` / conversation API
- [x] 1.3 Derive Answer-mode control type from session status (`otp` vs `current_challenge.challenge_type`) and keep active `challenge_id` / `session_id` in app state for Answer submits

## 2. Adaptive composer UI

- [x] 2.1 Build a single adaptive composer region (in `ChatWindow` or `AdaptiveComposer`) with Answer | Ask switch and one submit control
- [x] 2.2 Reuse existing Zod schemas / input filters for OTP, DOB (`DD/MM/YY` chat-styled control), name, amount, NID, and passport inside Answer mode
- [x] 2.3 Clear the composer after successful Answer submit and adopt the next backend-driven mode; disable Answer verification on expiry, lockout, in-flight duplicate, or completed step
- [x] 2.4 Update copy/styles so guidance and verification share one chat shell (remove “cards vs composer” wording)

## 3. Timeline without interactive cards

- [x] 3.1 Stop appending/rendering interactive `otp_challenge` / `identity_challenge` card widgets; keep assistant prompts plus user / verification_result / system_status / authorization_result messages
- [x] 3.2 On session start and after successful steps, append assistant prompts for the active OTP/challenge without mounting `OtpInput` / `ChallengeInput` in the timeline
- [x] 3.3 Remove unused card plumbing from `ChatMessage` / `ChallengeInput` wiring once composer coverage is complete (or leave components only as composer building blocks)

## 4. Tests and verification

- [x] 4.1 Update `challenge-and-chat` / harness tests: Answer mode calls verify/answer APIs; Ask mode with OTP-looking text does not
- [x] 4.2 Assert no embedded interactive OTP/identity cards appear in the timeline after start / next challenge
- [x] 4.3 Cover sequential challenge composer advancement only after backend success, skip-in-Ask does not advance, duplicate Answer blocked, expiry/lockout disables Answer, controlled-input rejection, and PIN reset still gated on backend authorization
- [x] 4.4 Run the frontend test suite and fix regressions introduced by the composer migration
