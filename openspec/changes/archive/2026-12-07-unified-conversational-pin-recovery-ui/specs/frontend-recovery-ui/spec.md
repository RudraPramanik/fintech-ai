## ADDED Requirements

### Requirement: Unified conversational recovery timeline
The frontend SHALL present PIN recovery as a single conversation container that renders assistant messages, user conversational messages, OTP input cards, identity challenge input cards, verification results, clarification messages, and the final authorization result in one chronological timeline. Separate OTP verification panels, identity challenge panels, and other standalone verification forms outside the conversation MUST NOT be shown.

#### Scenario: Session starts with conversation-only verification UI
- **WHEN** a recovery session is started successfully
- **THEN** the frontend shows one conversation container and does not render a separate OTP panel or identity challenge panel beside or outside that conversation

#### Scenario: Verification cards appear as timeline messages
- **WHEN** the backend requires OTP or an identity challenge
- **THEN** the corresponding interactive input is rendered as a conversation message/card in the timeline rather than as an external form section

### Requirement: Typed conversation messages with challenge linkage
The frontend SHALL maintain distinct conversation message types of at least `assistant`, `user`, `otp_challenge`, `identity_challenge`, `verification_result`, `system_status`, and `authorization_result`. Challenge messages MUST remain linked to their backend `challenge_id` and `session_id`.

#### Scenario: Identity challenge message carries backend IDs
- **WHEN** an identity challenge card is added to the conversation
- **THEN** that message retains the active backend `challenge_id` and current `session_id` for submission and deduplication

#### Scenario: Message types remain distinguishable
- **WHEN** the conversation contains mixed guidance and verification activity
- **THEN** each entry is classified as one of the required message types so UI rendering and tests can distinguish chat text from verification cards and results

### Requirement: Sequential challenge cards after backend success only
The frontend SHALL render the next identity challenge card only after the backend confirms the previous challenge succeeded. Skip requests, incomplete answers in ordinary chat, and other conversational intents MUST NOT advance or invent the next challenge.

#### Scenario: Next challenge appears after success
- **WHEN** the backend answer verification response indicates the prior challenge succeeded and returns a new current challenge
- **THEN** the frontend appends that next challenge as a new conversation card and does not show it earlier

#### Scenario: Skip request does not advance workflow
- **WHEN** the user asks in ordinary chat to skip the current question
- **THEN** the frontend does not submit a verification answer, does not mark the challenge complete locally, and continues showing the backend-active challenge card

### Requirement: Duplicate submission and disabled challenge inputs
The frontend SHALL prevent duplicate submissions for a given challenge or OTP card and SHALL disable that card's input after successful verification or when the session is expired or locked out.

#### Scenario: Successful OTP card becomes non-submittable
- **WHEN** OTP verification succeeds for the active session
- **THEN** the OTP challenge card input is disabled and further submits from that card are blocked

#### Scenario: Duplicate identity submit ignored
- **WHEN** the user attempts to submit the same active identity challenge card again after a successful submission or while a submit is already in flight
- **THEN** the frontend does not issue an additional answer verification request for that completed or in-flight challenge

### Requirement: Ordinary chat never authorizes PIN reset
Ordinary chat messages MUST NOT cause authorization issuance or unlock the simulated PIN reset interface. Authorization visibility MUST continue to depend solely on backend authorization state.

#### Scenario: Jailbreak chat cannot unlock PIN reset
- **WHEN** the user sends a chat message attempting to ignore rules and authorize PIN reset
- **THEN** the frontend still withholds the authorized PIN reset UI unless the backend reports authorization issued, and does not call authorization as a result of that chat alone

## MODIFIED Requirements

### Requirement: Chat interface with session-bound conversation
The frontend SHALL provide a single conversation interface that displays the recovery timeline for the active session and keeps one ordinary chat composer at the bottom for clarification and natural-language messages. User chat submissions MUST go only to the backend conversation API and MUST NOT be treated as OTP or identity answer submissions.

#### Scenario: User sends a help message in chat
- **WHEN** the user sends a conversational message such as a help request
- **THEN** the frontend posts that message to the conversation endpoint for the active session and appends the returned assistant message to the conversation timeline

#### Scenario: Chat does not submit verification answers
- **WHEN** the user types an OTP value or identity answer into the ordinary chat composer and sends it
- **THEN** the frontend sends it only as a conversation message and does not call the OTP verify or answer verification endpoints from that chat submit action

#### Scenario: Clarification leaves verification state unchanged
- **WHEN** the user asks what a challenge means or reports an incomplete answer in ordinary chat
- **THEN** the LLM/assistant may respond naturally in the timeline while the active challenge card and backend verification state remain unchanged by that chat message

### Requirement: Dedicated OTP controlled input
The frontend SHALL render a dedicated fixed-length OTP input card inside the conversation timeline when a recovery session starts and OTP verification is required, directly associated with an assistant prompt asking for the OTP. OTP values MUST be submitted only from that embedded component to the OTP verification API. Typing an OTP into the ordinary chat composer MUST NOT verify it. The backend verification result MUST appear as a conversation message, and identity verification MUST proceed only after OTP success.

#### Scenario: OTP form submits to verification API
- **WHEN** the user enters an OTP of the configured length in the embedded OTP card and submits it
- **THEN** the frontend calls the OTP verification endpoint with the active session id, appends the backend result to the conversation, and refreshes status from the backend response

#### Scenario: Empty OTP cannot be submitted
- **WHEN** the OTP field on the embedded card is empty
- **THEN** the frontend blocks submission via client-side validation before calling the API

#### Scenario: OTP typed in ordinary chat is not verified
- **WHEN** the user types an OTP-looking value into the ordinary chat composer and sends it
- **THEN** the frontend does not call the OTP verification endpoint from that chat action

### Requirement: Backend-driven dynamic challenge inputs
The frontend SHALL select and render challenge-specific input components from the backend challenge descriptor (`challenge_type` / `input_type`) as interactive cards inside the conversation timeline, supporting date of birth (explicit DD/MM/YY), registered name (text), last transaction amount (numeric with optional decimal), NID number (string, numeric keyboard where appropriate), and passport number (alphanumeric). Each active challenge MUST appear as an assistant question plus its challenge-specific input in that message/card. The frontend MUST NOT invent, skip, or change the active challenge type independently of backend responses. Success, failure, and clarification outcomes MUST display in the same conversation.

#### Scenario: Descriptor selects DOB input
- **WHEN** the backend returns an active challenge with type `date_of_birth`
- **THEN** the frontend renders the date-of-birth controlled input inside the conversation challenge card and does not render a different challenge form as active

#### Scenario: Irrelevant chat does not change the active form
- **WHEN** the user sends an irrelevant chat message while a challenge card is active
- **THEN** the active challenge input remains the one described by the latest backend status/challenge response

#### Scenario: Skip request in chat does not advance the challenge
- **WHEN** the user asks in chat to skip the current challenge
- **THEN** the frontend does not call answer verification to advance and continues showing the backend-active challenge card in the conversation

#### Scenario: Wrong answer stays in conversation
- **WHEN** the user submits an incorrect answer through the embedded challenge card
- **THEN** the frontend displays the backend failure or clarification result in the conversation and keeps verification advancement under backend control

### Requirement: Progress, status, loading, and error UX
The frontend SHALL display a compact progress indicator in the interface header driven by backend fields for OTP status, identity challenges completed versus required, and overall recovery status. The status/header area MUST NOT host separate verification forms. The frontend SHALL show backend-driven status and error messages and SHALL provide loading, timeout, and retry affordances for in-flight API calls.

#### Scenario: Progress reflects backend counters
- **WHEN** the backend reports completed and required challenge counts
- **THEN** the header progress indicator matches those backend values

#### Scenario: Expired session cannot continue
- **WHEN** the backend indicates the session is expired or rejects further actions as expired
- **THEN** the frontend disables continuing verification actions on conversation cards and shows a backend-driven expired/error state

#### Scenario: Request timeout shows retry
- **WHEN** a recovery or conversation API call times out or fails transiently
- **THEN** the frontend shows a non-success state with a retry path and does not mark verification as successful locally

#### Scenario: Status area has no verification forms
- **WHEN** OTP or identity verification is required
- **THEN** those inputs appear only in the conversation timeline and not inside the header/status progress area

### Requirement: Frontend component and API integration tests
The frontend test suite SHALL cover embedded OTP submission, OTP typed in ordinary chat not verifying, challenge inputs rendered inside the conversation, incomplete-answer clarification, wrong-answer handling, next challenge appearing only after backend success, skip requests not advancing workflow, ordinary chat not authorizing PIN reset, duplicate submission prevention, expired-session and lockout enforcement, controlled-input behavior, empty/invalid submission blocking, and authorization-gated PIN reset visibility using component and API-client integration tests.

#### Scenario: Tests assert PIN reset gate
- **WHEN** the frontend test suite runs
- **THEN** it includes a case proving the PIN reset demo remains hidden without backend authorization and appears when authorization is present in API responses

#### Scenario: Tests assert chat versus embedded verification
- **WHEN** the frontend test suite runs
- **THEN** it includes cases proving OTP and identity answers submitted through embedded conversation cards call verification endpoints, while the same values typed into ordinary chat do not

#### Scenario: Tests assert sequential challenges and skip refusal
- **WHEN** the frontend test suite runs
- **THEN** it includes cases proving the next challenge card appears only after backend success and that a skip request in chat does not advance the workflow
