## 1. Conversation message model

- [x] 1.1 Expand `frontend/lib/types.ts` with a discriminated `ConversationMessage` union covering `assistant`, `user`, `otp_challenge`, `identity_challenge`, `verification_result`, `system_status`, and `authorization_result`, including `sessionId` / `challengeId` linkage and card UI state
- [x] 1.2 Update any schema helpers or type exports that still assume the old `{ id, role, content }` chat-only shape

## 2. Timeline rendering components

- [x] 2.1 Refactor `ChatMessage` (or split renderers) to display all conversation message types, including interactive OTP and identity challenge cards
- [x] 2.2 Adapt `ChallengeInput` from a standalone panel into an in-timeline chat card that still maps DOB, name, amount, NID, and passport inputs from the backend descriptor
- [x] 2.3 Refactor `ChatWindow` into the single conversation container with chronological timeline + one bottom ordinary chat composer
- [x] 2.4 Compact `VerificationStatus` into a header progress strip (OTP status, challenges completed/required, overall recovery status) with no verification forms

## 3. RecoveryApp orchestration

- [x] 3.1 Rewrite `RecoveryApp` layout to remove the side forms column / separate OTP and identity panels; mount one conversation shell plus session start controls
- [x] 3.2 On session start, append assistant OTP prompt + `otp_challenge` card; wire card submit only to `api.verifyOtp` and append `verification_result`
- [x] 3.3 After OTP success, append identity challenge cards only from backend `current_challenge`, submit only via `api.submitAnswer`, and append the next challenge only when backend returns a new `challenge_id`
- [x] 3.4 Keep `handleChat` calling only `api.conversation`; ensure chat never calls verify/authorize endpoints and never invents challenge advancement
- [x] 3.5 Disable OTP/challenge cards after success, in-flight submit, expiry, or lockout; ignore duplicate submits for non-active cards
- [x] 3.6 Keep `PinResetDemo` gated solely on backend `authorization_issued`; surface `authorization_result` in the timeline and never unlock from local claims or chat

## 4. Conversational UI styling

- [x] 4.1 Restyle the recovery shell as a clean mobile-banking conversational UI so verification components read as interactive chat cards, not dashboard panels
- [x] 4.2 Ensure header progress, timeline, composer, and authorized PIN reset demo compose as one flow without restoring separate verification panels

## 5. Frontend tests

- [x] 5.1 Add/extend mocked-API `RecoveryApp` (or conversation shell) tests for OTP submitted through the embedded card and OTP typed in ordinary chat not verifying
- [x] 5.2 Cover challenge input rendered inside the conversation, incomplete-answer clarification, and wrong-answer handling with backend failure/clarification messages in-timeline
- [x] 5.3 Cover next challenge only after backend success, skip request not advancing workflow, and ordinary chat not authorizing PIN reset
- [x] 5.4 Cover duplicate submission prevention plus session expiry and lockout disabling verification cards; preserve existing PIN reset gate assertions
- [x] 5.5 Update older panel-oriented tests (`challenge-and-chat`, inputs) so they match the new card/timeline APIs without dropping coverage

## 6. Verification

- [x] 6.1 Run the frontend test suite and fix regressions from the refactor
- [x] 6.2 Run the backend test suite and confirm existing backend behavior/tests remain green with no backend code changes
- [x] 6.3 Manually smoke the unified flow: start → OTP card → identity cards → chat clarification → authorization → PIN reset demo only after backend authorize
