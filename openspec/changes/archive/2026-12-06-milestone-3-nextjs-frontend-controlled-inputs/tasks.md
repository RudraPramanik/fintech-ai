## 1. LLM env sync and multi-provider backend

- [x] 1.1 Extend `backend/app/config.py` Settings for `GEMINI_API_KEY`, `NVIDIA_NIM_API_KEY`, `NVIDIA_NIM_API_BASE`, `LLM_MODEL_FALLBACKS`, and provider modes (`fake` | `openai` | `nvidia_nim` | `gemini`) while keeping `LLM_PROVIDER=fake` as the safe default
- [x] 1.2 Update `backend/.env.example` with empty placeholders and comments for operator-pinned models (`nvidia_nim/nvidia/nemotron-3-super-120b-a12b` primary, `gemini/gemini-2.5-flash` fallback); do not commit live API keys
- [x] 1.3 Implement model-id parsing (`provider/model`) and a primary + fallback attempt chain in the harness provider layer
- [x] 1.4 Implement NVIDIA NIM adapter (OpenAI-compatible client against `NVIDIA_NIM_API_BASE`) with timeout, retries, and `ConversationDecision` validation
- [x] 1.5 Implement Gemini adapter using the current Google GenAI SDK, with the same timeout/retry/validation and safe fallback behavior
- [x] 1.6 Add backend unit tests for fake default, prefix routing, distinct fallback on primary `ProviderError`, and security-state unchanged after exhausted fallbacks
- [x] 1.7 Add FastAPI CORS middleware for the local frontend origin (default `http://localhost:3000`, configurable)

## 2. Frontend scaffold and typed API client

- [x] 2.1 Scaffold Next.js + TypeScript App Router project under `frontend/` with Zod, Vitest, and React Testing Library
- [x] 2.2 Add `lib/types.ts` and `lib/schemas.ts` mirroring backend recovery/conversation response shapes (including challenge descriptors)
- [x] 2.3 Implement `lib/api.ts` client for `start`, `otp/verify`, `challenge`, `answer`, `status`, `authorize-demo`, and `conversation` against `NEXT_PUBLIC_API_BASE_URL`
- [x] 2.4 Add frontend env example (`NEXT_PUBLIC_API_BASE_URL`) and basic run scripts; ensure secrets are not required in the frontend

## 3. Chat and recovery session UX shell

- [x] 3.1 Build recovery page shell that starts/binds a session (demo customer selection or id input) and loads backend status
- [x] 3.2 Implement `ChatWindow` + `ChatMessage` with local conversation history for the active session
- [x] 3.3 Wire chat submit to conversation API only; never call OTP/answer verification from the chat composer
- [x] 3.4 Implement `VerificationStatus` progress indicator from backend `completed_challenges` / `required_challenges` / status fields
- [x] 3.5 Add loading, timeout, error, and retry UX for in-flight API calls; surface backend error messages

## 4. Controlled OTP and challenge inputs

- [x] 4.1 Implement `OtpInput` with Zod length validation and submit to OTP verify only; block empty submit
- [x] 4.2 Implement `ChallengeInput` mapper from backend `challenge_type` to specific controls
- [x] 4.3 Implement `DateOfBirthInput` with explicit `DD/MM/YY` (or backend `format`) segmented/formatted entry and incomplete handling
- [x] 4.4 Implement `NameInput`, `AmountInput` (reject alphabetic characters), `NidInput`, and `PassportInput` as string-safe fields
- [x] 4.5 Submit answers with backend `challenge_id` only; refresh active challenge/status from backend responses; ignore client-invented challenge changes
- [x] 4.6 Disable verification actions and show expired state when backend reports expiry/lockout

## 5. Simulated PIN reset screen

- [x] 5.1 Implement `PinResetDemo` simulated screen that does not collect or log a real banking PIN
- [x] 5.2 Gate visibility strictly on backend `authorization_issued` (and authorize-demo token when used); do not trust local flags
- [x] 5.3 Add a test proving local tampering / claimed success without backend authorization does not reveal the authorized PIN reset UI

## 6. Frontend tests

- [x] 6.1 Component tests: empty OTP/answer blocked; amount rejects letters; NID/passport remain strings
- [x] 6.2 Component/integration tests: irrelevant/skip chat does not change active challenge form; partial DOB clarification/incomplete path surfaces correctly
- [x] 6.3 API-client/integration tests: expired session handling; PIN reset appears only after authorization in mocked API responses
- [x] 6.4 Run frontend test suite and record results

## 7. Docs, blueprint sync, and regression

- [x] 7.1 Update `blueprint.md` for M3 frontend tree confirmation, CORS/local run notes, and LLM model inventory (placeholders only — no secrets)
- [x] 7.2 Document how to run backend + frontend together (fake provider default; optional live NIM/Gemini via local `.env`)
- [x] 7.3 Re-run full backend pytest suite and confirm Milestone 1–2 tests remain green
- [x] 7.4 Smoke-check the UI journey on fake provider: start → OTP → challenges → authorization → simulated PIN reset
