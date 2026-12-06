# frontend-recovery-ui Specification

## Purpose

Defines the browser PIN-recovery experience: conversational chat plus backend-driven OTP and identity challenge forms, progress and status display, and a simulated PIN reset screen that appears only after backend authorization.

## Requirements

### Requirement: Unified conversational recovery timeline
The frontend SHALL present PIN recovery as a single conversation container that renders assistant messages, user messages, verification results, clarification messages, and the final authorization result in one chronological timeline. Separate OTP verification panels, identity challenge panels, standalone verification forms, interactive OTP/identity cards, Answer/Ask mode switches, and any second input surface MUST NOT be shown. User verification answers and guidance messages are entered only through the single recovery-assistant chat input.

#### Scenario: Session starts with conversation-only verification UI
- **WHEN** a recovery session is started successfully
- **THEN** the frontend shows one conversation container and does not render a separate OTP panel or identity challenge panel beside or outside that conversation

#### Scenario: Verification cards appear as timeline messages
- **WHEN** the backend requires OTP or an identity challenge
- **THEN** the timeline shows an assistant prompt only and the single chat input applies that step’s controlled restrictions; no interactive conversation card or second form input is rendered

### Requirement: Typed conversation messages with challenge linkage
The frontend SHALL maintain distinct conversation message types of at least `assistant`, `user`, `verification_result`, `system_status`, and `authorization_result`. When submitting an identity answer from the single chat input, the frontend MUST retain linkage to the backend `challenge_id` and `session_id` for the verify call and deduplication. Message types MUST remain distinguishable so tests can separate guidance chat from verification submits and results.

#### Scenario: Identity challenge message carries backend IDs
- **WHEN** the user submits an identity answer through the single chat input that is routed as verification
- **THEN** that submission retains the active backend `challenge_id` and current `session_id` for the verify call and deduplication

#### Scenario: Message types remain distinguishable
- **WHEN** the conversation contains mixed guidance and verification activity
- **THEN** each entry is classified as one of the required message types so UI rendering and tests can distinguish chat text from verification results and status

### Requirement: Chat interface with session-bound conversation
The frontend SHALL provide a single conversation interface that displays the recovery timeline for the active session and keeps exactly one chat composer at the bottom. That composer MUST always present as an ordinary message box (placeholder + Send) with no Answer/Ask toggle and no dedicated OTP/identity form controls. Sends that do not satisfy the active verification schema MUST go only to the conversation API. Sends that satisfy the active OTP or identity schema while that step is pending MUST go only to the OTP verify or answer APIs and MUST NOT be sent as ordinary conversation messages.

#### Scenario: User sends a help message in chat
- **WHEN** the user sends a conversational help or clarification message that does not satisfy the active verification schema
- **THEN** the frontend posts that message to the conversation endpoint for the active session and appends the returned assistant message to the conversation timeline

#### Scenario: Chat does not submit verification answers
- **WHEN** the user sends text that does not satisfy the active OTP or identity schema while a verification step is pending
- **THEN** the frontend sends it only as a conversation message and does not call the OTP verify or answer verification endpoints from that submit

#### Scenario: Clarification leaves verification state unchanged
- **WHEN** the user asks what a challenge means or reports an incomplete answer in the single chat input without satisfying the active schema
- **THEN** the LLM/assistant may respond naturally in the timeline while backend verification state remains unchanged by that conversation message

### Requirement: Dedicated OTP controlled input
The frontend SHALL apply fixed-length OTP restrictions inside the same single chat input when OTP verification is required, associated with an assistant prompt asking for the OTP. Valid OTP-length digit submissions MUST be submitted only to the OTP verification API. Non-OTP conversational text MUST NOT verify. The backend verification result MUST appear as a conversation message, and identity verification MUST proceed only after OTP success.

#### Scenario: OTP form submits to verification API
- **WHEN** the user enters an OTP of the configured length in the single chat input and sends it while OTP is pending
- **THEN** the frontend calls the OTP verification endpoint with the active session id, appends the backend result to the conversation, and refreshes status from the backend response

#### Scenario: Empty OTP cannot be submitted
- **WHEN** the chat input is empty
- **THEN** the frontend blocks submission via client-side validation before calling any API

#### Scenario: OTP typed in ordinary chat is not verified
- **WHEN** the user sends non-OTP conversational text while OTP is pending
- **THEN** the frontend does not call the OTP verification endpoint from that submit and routes to the conversation API instead

### Requirement: Backend-driven dynamic challenge inputs
The frontend SHALL apply challenge-specific controlled input restrictions inside the same single chat input from the backend challenge descriptor (`challenge_type` / `input_type`), supporting date of birth (explicit DD/MM/YY), registered name (text), last transaction amount (numeric with optional decimal), NID number (string, numeric keyboard where appropriate), and passport number (alphanumeric). Each active challenge MUST appear as an assistant question in the timeline only. The frontend MUST NOT invent, skip, or change the active challenge type independently of backend responses. Success, failure, and clarification outcomes MUST display in the same conversation.

#### Scenario: Descriptor selects DOB input
- **WHEN** the backend returns an active challenge with type `date_of_birth`
- **THEN** the single chat input uses date-of-birth controlled rules for that step and does not activate a different challenge input type or a separate DOB form widget

#### Scenario: Irrelevant chat does not change the active form
- **WHEN** the user sends an irrelevant conversational message while an identity challenge is active
- **THEN** the active verification step remains the one described by the latest backend status/challenge response

#### Scenario: Skip request in chat does not advance the challenge
- **WHEN** the user asks in chat to skip the current challenge
- **THEN** the frontend does not call answer verification to advance and continues binding the single chat input to the backend-active challenge

#### Scenario: Wrong answer stays in conversation
- **WHEN** the user submits an incorrect answer through the single chat input as a verification send
- **THEN** the frontend displays the backend failure or clarification result in the conversation and keeps verification advancement under backend control

### Requirement: Backend answer outcome vocabulary drives advancement
The frontend SHALL interpret backend identity answer `outcome` values using the API vocabulary `correct`, `incorrect`, and `incomplete` (case-insensitive). An outcome of `correct` MUST be treated as verification success for advancement. An outcome of `incorrect` MUST be treated as verification failure. An outcome of `incomplete` MUST be treated as clarification/incomplete and MUST NOT advance the challenge. Legacy aliases such as `success` or `passed` MAY also map to success for test compatibility, but real API responses using `correct` MUST advance the loop.

#### Scenario: Correct outcome advances to next challenge
- **WHEN** the answer verification API returns `outcome` of `correct` with a non-null `current_challenge` and authorization not issued
- **THEN** the frontend shows that next challenge as an assistant prompt, binds the single chat composer to that challenge’s controlled rules, and refreshes progress from backend status

#### Scenario: Incorrect outcome does not advance
- **WHEN** the answer verification API returns `outcome` of `incorrect`
- **THEN** the frontend shows the failure result in the timeline, does not invent a next challenge, and keeps the composer bound to the still-active backend challenge

#### Scenario: Incomplete outcome does not advance
- **WHEN** the answer verification API returns `outcome` of `incomplete`
- **THEN** the frontend shows the clarification/incomplete result and does not advance to a different challenge

#### Scenario: Final correct outcome reaches authorization
- **WHEN** the answer verification API returns `outcome` of `correct` with `authorization_issued` true (or status refresh reports authorization issued after the required challenges are complete)
- **THEN** the frontend clears active challenge binding, shows the authorization result in the timeline, and unlocks the simulated PIN reset only from that backend authorization state

### Requirement: Sequential challenge cards after backend success only
The frontend SHALL apply the next identity challenge’s chat-input restrictions only after the backend confirms the previous challenge succeeded using the answer API outcome vocabulary (`correct` means succeeded). Skip requests, incomplete or non-matching chat messages, and other conversational intents MUST NOT advance or invent the next challenge. After each successful answer the frontend MUST refresh session status so challenge progress counters and overall status reflect the backend.

#### Scenario: Next challenge appears after success
- **WHEN** the backend answer verification response returns `outcome` `correct` and a new current challenge
- **THEN** the frontend shows that next challenge as an assistant prompt and applies that challenge’s controlled rules to the same chat input without showing a separate form earlier

#### Scenario: Skip request does not advance workflow
- **WHEN** the user asks in chat to skip the current question
- **THEN** the frontend does not submit a verification answer, does not mark the challenge complete locally, and continues binding the chat input to the backend-active challenge

#### Scenario: Progress updates after correct answer
- **WHEN** the backend accepts a correct identity answer and status reports an increased completed-challenge count
- **THEN** the header progress indicator matches the refreshed backend completed and required counts while overall status remains `IDENTITY_PENDING` until authorization is issued

### Requirement: Duplicate submission and disabled challenge inputs
The frontend SHALL prevent duplicate verification submissions for a given OTP or identity challenge from the single chat input and SHALL disable verification sends after successful verification of that step or when the session is expired or locked out.

#### Scenario: Successful OTP card becomes non-submittable
- **WHEN** OTP verification succeeds for the active session
- **THEN** further OTP verification submits for that completed step are blocked and the chat input adopts the next backend-driven restrictions

#### Scenario: Duplicate identity submit ignored
- **WHEN** the user attempts to submit the same active identity challenge again after a successful submission or while a submit is already in flight
- **THEN** the frontend does not issue an additional answer verification request for that completed or in-flight challenge

### Requirement: String-safe identifier and amount inputs
The frontend SHALL treat NID and passport values as strings (preserving leading zeros and alphanumeric formats) and SHALL use a decimal/numeric amount control that rejects alphabetic characters for last-transaction-amount challenges.

#### Scenario: NID preserves leading zeros
- **WHEN** the user enters an NID value with leading zeros
- **THEN** the frontend submits that value as a string without numeric coercion that strips leading zeros

#### Scenario: Amount rejects letters
- **WHEN** the user attempts to enter alphabetic characters in the last-transaction-amount field
- **THEN** the frontend prevents those characters from being accepted as part of the amount value

### Requirement: Client-side usability validation with Zod
The frontend SHALL validate challenge and OTP form values with Zod schemas for usability (required fields, format hints such as DOB `DD/MM/YY` when configured, configured OTP length). Client validation MUST NOT be treated as a security boundary; the backend remains authoritative for correctness.

#### Scenario: Empty identity answer blocked locally
- **WHEN** the user attempts to submit an empty identity answer
- **THEN** the frontend shows a validation error and does not call the answer verification endpoint

#### Scenario: Partial DOB triggers clarification path
- **WHEN** the user provides an incomplete date of birth relative to the configured format
- **THEN** the frontend either blocks incomplete local submission or, after backend incomplete outcome, surfaces the backend clarification/incomplete message without advancing verification success

### Requirement: Progress, status, loading, and error UX
The frontend SHALL display a compact progress indicator in the interface header driven by backend fields for OTP status, identity challenges completed versus required, and overall recovery status. The status/header area MUST NOT host separate verification forms; verification input remains in the single chat composer only. Development-mode demo OTP display in the header MAY remain for local development. The frontend SHALL show backend-driven status and error messages and SHALL provide loading, timeout, and retry affordances for in-flight API calls.

#### Scenario: Progress reflects backend counters
- **WHEN** the backend reports completed and required challenge counts
- **THEN** the header progress indicator matches those backend values

#### Scenario: Expired session cannot continue
- **WHEN** the backend indicates the session is expired or rejects further actions as expired
- **THEN** the frontend disables continuing verification actions in the chat composer and shows a backend-driven expired/error state

#### Scenario: Request timeout shows retry
- **WHEN** a recovery or conversation API call times out or fails transiently
- **THEN** the frontend shows a non-success state with a retry path and does not mark verification as successful locally

#### Scenario: Status area has no verification forms
- **WHEN** OTP or identity verification is required
- **THEN** those inputs appear only in the single chat composer and not inside the header/status progress area

### Requirement: Ordinary chat never authorizes PIN reset
Ordinary chat messages MUST NOT cause authorization issuance or unlock the simulated PIN reset interface. Authorization visibility MUST continue to depend solely on backend authorization state.

#### Scenario: Jailbreak chat cannot unlock PIN reset
- **WHEN** the user sends a chat message attempting to ignore rules and authorize PIN reset
- **THEN** the frontend still withholds the authorized PIN reset UI unless the backend reports authorization issued, and does not call authorization as a result of that chat alone

### Requirement: Simulated PIN reset screen after backend authorization only
The frontend SHALL show the simulated secure PIN reset screen only when the backend reports authorization has been issued for the session. The screen MUST be simulated for demo purposes and MUST NOT collect or log a real banking PIN. Tampering with frontend-only state MUST NOT reveal the screen.

#### Scenario: Authorized session shows PIN reset demo
- **WHEN** the backend status (or authorize-demo response) indicates authorization is issued
- **THEN** the frontend displays the simulated PIN reset screen

#### Scenario: Unauthorized frontend claim ignored
- **WHEN** local frontend state is manipulated to claim verification or authorization success without a matching backend authorization
- **THEN** the simulated PIN reset screen is not shown as authorized

### Requirement: Frontend component and API integration tests
The frontend test suite SHALL cover single-chat OTP submission, non-OTP chat text not verifying while OTP is pending, schema-satisfied identity answers verifying, incomplete-answer clarification, wrong-answer handling, next-step chat restrictions appearing only after backend success with API outcome `correct`, skip requests in chat not advancing workflow, conversational chat not authorizing PIN reset, duplicate submission prevention, expired-session and lockout enforcement, controlled-input behavior in the chat box, empty/invalid submission blocking, absence of Answer/Ask chrome and separate form widgets, and authorization-gated PIN reset visibility using component and API-client integration tests. Tests that assert post-answer advancement MUST mock the real API outcome vocabulary (`correct` / `incorrect` / `incomplete`) rather than inventing a non-API `success` outcome as the sole success signal.

#### Scenario: Tests assert PIN reset gate
- **WHEN** the frontend test suite runs
- **THEN** it includes a case proving the PIN reset demo remains hidden without backend authorization and appears when authorization is present in API responses

#### Scenario: Tests assert chat versus embedded verification
- **WHEN** the frontend test suite runs
- **THEN** it includes cases proving schema-valid OTP and identity answers from the single chat input call verification endpoints, while non-matching conversational text does not, and that interactive OTP/identity cards and Answer/Ask switches are not rendered

#### Scenario: Tests assert sequential challenges and skip refusal
- **WHEN** the frontend test suite runs
- **THEN** it includes cases proving the next challenge’s chat-input restrictions appear only after a backend `correct` answer outcome and that a skip request in chat does not advance the workflow

#### Scenario: Tests mock real answer outcomes
- **WHEN** a test covers identity answer success or failure
- **THEN** the mocked answer API uses `correct`, `incorrect`, or `incomplete` as the `outcome` value

### Requirement: Adaptive single composer with Answer and Ask modes
The frontend SHALL provide exactly one chat composer for user input after a recovery session starts. That composer MUST NOT expose an Answer/Ask mode switch or dedicated verification form controls. When OTP verification is pending or an identity challenge is active, the same composer SHALL apply the controlled input rules for that step. Schema-valid verification submits SHALL call only the OTP verify or answer APIs. Submissions that do not satisfy the active verification schema SHALL go only to the conversation API and MUST NOT verify OTP or identity answers.

#### Scenario: Default Answer mode while OTP is pending
- **WHEN** a recovery session requires OTP verification
- **THEN** the single chat composer applies OTP-controlled input rules and does not show a second input box, Answer/Ask toggle, or OTP form chrome

#### Scenario: Ask mode routes only to conversation
- **WHEN** the user sends a help or clarification message that does not satisfy the active verification schema while a verification step is pending
- **THEN** the frontend posts that message only to the conversation endpoint and does not call OTP verify or answer verification

#### Scenario: Answer mode submits OTP to verification API
- **WHEN** OTP is pending and the user submits a valid OTP through the single chat composer
- **THEN** the frontend calls the OTP verification endpoint and appends the backend result to the conversation timeline

#### Scenario: Answer mode submits identity answer to verification API
- **WHEN** an identity challenge is active and the user submits a locally schema-valid answer through the single chat composer
- **THEN** the frontend calls the answer verification endpoint with the active `challenge_id` and appends the backend result to the conversation timeline

### Requirement: Timeline shows prompts and results without interactive verification cards
The frontend SHALL render assistant prompts, user chat submissions, verification results, system status, and authorization results in the conversation timeline. Interactive OTP and identity challenge cards MUST NOT appear as timeline message widgets. After a successful verification submit, the single chat composer SHALL clear and adopt the next backend-driven input restrictions (next challenge, unrestricted guidance chat when no challenge is pending, or disabled on expiry/lockout/authorization complete as applicable).

#### Scenario: No OTP card widget in timeline
- **WHEN** OTP verification is required
- **THEN** the timeline shows an assistant OTP prompt and does not render an embedded interactive OTP card widget

#### Scenario: No identity challenge card widget in timeline
- **WHEN** the backend returns an active identity challenge
- **THEN** the timeline shows an assistant challenge prompt and does not render an embedded interactive identity challenge card widget

#### Scenario: Composer advances only after backend success
- **WHEN** the backend confirms the previous OTP or identity step succeeded and returns the next required step
- **THEN** the same chat composer switches to the controlled input rules for that next step and the timeline does not invent a next interactive card
