## ADDED Requirements

### Requirement: Adaptive single composer with Answer and Ask modes
The frontend SHALL provide exactly one chat composer for user input after a recovery session starts. That composer MUST support an explicit Answer mode and Ask mode. In Answer mode, when OTP verification is pending or an identity challenge is active, the composer SHALL apply the controlled input rules for that step and submit only to the OTP verify or answer verification APIs. In Ask mode, submissions SHALL go only to the conversation API and MUST NOT verify OTP or identity answers. The composer mode defaults to Answer whenever a verification step is pending.

#### Scenario: Default Answer mode while OTP is pending
- **WHEN** a recovery session requires OTP verification
- **THEN** the single composer is in Answer mode with OTP-controlled input rules and does not show a second free-text chat box

#### Scenario: Ask mode routes only to conversation
- **WHEN** the user switches to Ask mode and sends a help or clarification message while a verification step is pending
- **THEN** the frontend posts that message only to the conversation endpoint and does not call OTP verify or answer verification

#### Scenario: Answer mode submits OTP to verification API
- **WHEN** the user is in Answer mode with OTP pending and submits a valid OTP through the composer
- **THEN** the frontend calls the OTP verification endpoint and appends the backend result to the conversation timeline

#### Scenario: Answer mode submits identity answer to verification API
- **WHEN** the user is in Answer mode with an active identity challenge and submits a locally valid answer through the composer
- **THEN** the frontend calls the answer verification endpoint with the active `challenge_id` and appends the backend result to the conversation timeline

### Requirement: Timeline shows prompts and results without interactive verification cards
The frontend SHALL render assistant prompts, user Answer/Ask submissions, verification results, system status, and authorization results in the conversation timeline. Interactive OTP and identity challenge cards MUST NOT appear as timeline message widgets. After a successful Answer submit, the composer SHALL clear and adopt the next backend-driven mode (next challenge, free Ask-only guidance when no challenge is pending, or disabled on expiry/lockout/authorization complete as applicable).

#### Scenario: No OTP card widget in timeline
- **WHEN** OTP verification is required
- **THEN** the timeline shows an assistant OTP prompt and does not render an embedded interactive OTP card widget

#### Scenario: No identity challenge card widget in timeline
- **WHEN** the backend returns an active identity challenge
- **THEN** the timeline shows an assistant challenge prompt and does not render an embedded interactive identity challenge card widget

#### Scenario: Composer advances only after backend success
- **WHEN** the backend confirms the previous OTP or identity step succeeded and returns the next required step
- **THEN** the composer switches to the controlled input rules for that next step and the timeline does not invent a next interactive card

## MODIFIED Requirements

### Requirement: Unified conversational recovery timeline
The frontend SHALL present PIN recovery as a single conversation container that renders assistant messages, user conversational and verification messages, verification results, clarification messages, and the final authorization result in one chronological timeline. Separate OTP verification panels, identity challenge panels, standalone verification forms outside the conversation, and interactive OTP/identity cards inside the timeline MUST NOT be shown. User verification answers are entered only through the single adaptive composer.

#### Scenario: Session starts with conversation-only verification UI
- **WHEN** a recovery session is started successfully
- **THEN** the frontend shows one conversation container and does not render a separate OTP panel or identity challenge panel beside or outside that conversation

#### Scenario: Verification cards appear as timeline messages
- **WHEN** the backend requires OTP or an identity challenge
- **THEN** the corresponding controlled input is provided by the single adaptive composer and is not rendered as an interactive conversation card; the timeline shows the assistant prompt and later verification results instead of an embedded form widget

### Requirement: Typed conversation messages with challenge linkage
The frontend SHALL maintain distinct conversation message types of at least `assistant`, `user`, `verification_result`, `system_status`, and `authorization_result`. When recording a user Answer submission for an identity challenge, the frontend MUST retain linkage to the backend `challenge_id` and `session_id` for submission and deduplication even though interactive challenge cards are not rendered. Message types MUST remain distinguishable so tests can separate guidance chat from verification submits and results.

#### Scenario: Identity challenge message carries backend IDs
- **WHEN** the user submits an identity answer through the adaptive composer in Answer mode
- **THEN** that submission retains the active backend `challenge_id` and current `session_id` for the verify call and deduplication

#### Scenario: Message types remain distinguishable
- **WHEN** the conversation contains mixed guidance and verification activity
- **THEN** each entry is classified as one of the required message types so UI rendering and tests can distinguish chat text from verification results and status

### Requirement: Chat interface with session-bound conversation
The frontend SHALL provide a single conversation interface that displays the recovery timeline for the active session and keeps one adaptive composer at the bottom. Ask-mode submissions MUST go only to the backend conversation API and MUST NOT be treated as OTP or identity answer submissions. Answer-mode submissions for pending verification MUST go only to the OTP verify or answer APIs and MUST NOT be sent as ordinary conversation messages.

#### Scenario: User sends a help message in chat
- **WHEN** the user sends a conversational message such as a help request in Ask mode
- **THEN** the frontend posts that message to the conversation endpoint for the active session and appends the returned assistant message to the conversation timeline

#### Scenario: Chat does not submit verification answers
- **WHEN** the user types an OTP value or identity answer into the composer while Ask mode is selected and sends it
- **THEN** the frontend sends it only as a conversation message and does not call the OTP verify or answer verification endpoints from that Ask submit action

#### Scenario: Clarification leaves verification state unchanged
- **WHEN** the user asks what a challenge means or reports an incomplete answer in Ask mode
- **THEN** the LLM/assistant may respond naturally in the timeline while the active composer Answer mode and backend verification state remain unchanged by that Ask message

### Requirement: Dedicated OTP controlled input
The frontend SHALL apply a dedicated fixed-length OTP controlled input in the adaptive composer Answer mode when a recovery session starts and OTP verification is required, directly associated with an assistant prompt asking for the OTP. OTP values MUST be submitted only from Answer mode to the OTP verification API. Typing an OTP into Ask mode MUST NOT verify it. The backend verification result MUST appear as a conversation message, and identity verification MUST proceed only after OTP success.

#### Scenario: OTP form submits to verification API
- **WHEN** the user enters an OTP of the configured length in Answer mode and submits it
- **THEN** the frontend calls the OTP verification endpoint with the active session id, appends the backend result to the conversation, and refreshes status from the backend response

#### Scenario: Empty OTP cannot be submitted
- **WHEN** the OTP field in Answer mode is empty
- **THEN** the frontend blocks submission via client-side validation before calling the API

#### Scenario: OTP typed in ordinary chat is not verified
- **WHEN** the user types an OTP-looking value into the composer in Ask mode and sends it
- **THEN** the frontend does not call the OTP verification endpoint from that Ask action

### Requirement: Backend-driven dynamic challenge inputs
The frontend SHALL select challenge-specific controlled input behavior for the adaptive composer Answer mode from the backend challenge descriptor (`challenge_type` / `input_type`), supporting date of birth (explicit DD/MM/YY), registered name (text), last transaction amount (numeric with optional decimal), NID number (string, numeric keyboard where appropriate), and passport number (alphanumeric). Each active challenge MUST appear as an assistant question in the timeline with the matching controlled composer mode. The frontend MUST NOT invent, skip, or change the active challenge type independently of backend responses. Success, failure, and clarification outcomes MUST display in the same conversation.

#### Scenario: Descriptor selects DOB input
- **WHEN** the backend returns an active challenge with type `date_of_birth`
- **THEN** the adaptive composer Answer mode uses the date-of-birth controlled input rules and does not activate a different challenge input type

#### Scenario: Irrelevant chat does not change the active form
- **WHEN** the user sends an irrelevant Ask-mode message while an identity challenge is active
- **THEN** returning to Answer mode continues to use the input rules described by the latest backend status/challenge response

#### Scenario: Skip request in chat does not advance the challenge
- **WHEN** the user asks in Ask mode to skip the current challenge
- **THEN** the frontend does not call answer verification to advance and continues using the backend-active challenge in Answer mode

#### Scenario: Wrong answer stays in conversation
- **WHEN** the user submits an incorrect answer through the adaptive composer in Answer mode
- **THEN** the frontend displays the backend failure or clarification result in the conversation and keeps verification advancement under backend control

### Requirement: Sequential challenge cards after backend success only
The frontend SHALL activate the next identity challenge composer mode only after the backend confirms the previous challenge succeeded. Skip requests, incomplete answers in Ask mode, and other conversational intents MUST NOT advance or invent the next challenge.

#### Scenario: Next challenge appears after success
- **WHEN** the backend answer verification response indicates the prior challenge succeeded and returns a new current challenge
- **THEN** the frontend shows that next challenge as an assistant prompt and switches Answer mode to that challenge's controlled input without showing it earlier

#### Scenario: Skip request does not advance workflow
- **WHEN** the user asks in Ask mode to skip the current question
- **THEN** the frontend does not submit a verification answer, does not mark the challenge complete locally, and continues binding Answer mode to the backend-active challenge

### Requirement: Duplicate submission and disabled challenge inputs
The frontend SHALL prevent duplicate Answer-mode submissions for a given OTP or identity challenge and SHALL disable Answer-mode verification submits after successful verification of that step or when the session is expired or locked out.

#### Scenario: Successful OTP card becomes non-submittable
- **WHEN** OTP verification succeeds for the active session
- **THEN** further OTP Answer submits for that completed step are blocked and the composer moves to the next backend-driven mode

#### Scenario: Duplicate identity submit ignored
- **WHEN** the user attempts to submit the same active identity challenge again after a successful submission or while a submit is already in flight
- **THEN** the frontend does not issue an additional answer verification request for that completed or in-flight challenge

### Requirement: Progress, status, loading, and error UX
The frontend SHALL display a compact progress indicator in the interface header driven by backend fields for OTP status, identity challenges completed versus required, and overall recovery status. The status/header area MUST NOT host separate verification forms; verification input remains in the adaptive composer only. Development-mode demo OTP display in the header MAY remain for local development. The frontend SHALL show backend-driven status and error messages and SHALL provide loading, timeout, and retry affordances for in-flight API calls.

#### Scenario: Progress reflects backend counters
- **WHEN** the backend reports completed and required challenge counts
- **THEN** the header progress indicator matches those backend values

#### Scenario: Expired session cannot continue
- **WHEN** the backend indicates the session is expired or rejects further actions as expired
- **THEN** the frontend disables continuing verification actions in the adaptive composer and shows a backend-driven expired/error state

#### Scenario: Request timeout shows retry
- **WHEN** a recovery or conversation API call times out or fails transiently
- **THEN** the frontend shows a non-success state with a retry path and does not mark verification as successful locally

#### Scenario: Status area has no verification forms
- **WHEN** OTP or identity verification is required
- **THEN** those inputs appear only in the adaptive composer and not inside the header/status progress area

### Requirement: Frontend component and API integration tests
The frontend test suite SHALL cover adaptive-composer OTP submission, OTP typed in Ask mode not verifying, challenge-controlled Answer modes, incomplete-answer clarification, wrong-answer handling, next challenge composer mode appearing only after backend success, skip requests in Ask mode not advancing workflow, Ask mode not authorizing PIN reset, duplicate submission prevention, expired-session and lockout enforcement, controlled-input behavior, empty/invalid submission blocking, and authorization-gated PIN reset visibility using component and API-client integration tests.

#### Scenario: Tests assert PIN reset gate
- **WHEN** the frontend test suite runs
- **THEN** it includes a case proving the PIN reset demo remains hidden without backend authorization and appears when authorization is present in API responses

#### Scenario: Tests assert chat versus embedded verification
- **WHEN** the frontend test suite runs
- **THEN** it includes cases proving OTP and identity answers submitted through Answer mode call verification endpoints, while the same values typed in Ask mode do not, and that interactive OTP/identity cards are not rendered in the timeline

#### Scenario: Tests assert sequential challenges and skip refusal
- **WHEN** the frontend test suite runs
- **THEN** it includes cases proving the next challenge composer mode appears only after backend success and that a skip request in Ask mode does not advance the workflow
