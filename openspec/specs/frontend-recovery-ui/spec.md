# frontend-recovery-ui Specification

## Purpose

Defines the browser PIN-recovery experience: conversational chat plus backend-driven OTP and identity challenge forms, progress and status display, and a simulated PIN reset screen that appears only after backend authorization.

## Requirements

### Requirement: Chat interface with session-bound conversation
The frontend SHALL provide a chat interface that displays conversation history for the active recovery session and submits user chat messages only to the backend conversation API. Chat submissions MUST NOT be treated as OTP or identity answer submissions.

#### Scenario: User sends a help message in chat
- **WHEN** the user sends a conversational message such as a help request
- **THEN** the frontend posts that message to the conversation endpoint for the active session and appends the returned assistant message to chat history

#### Scenario: Chat does not submit verification answers
- **WHEN** the user types an identity answer into the chat composer
- **THEN** the frontend still sends it only as a conversation message and does not call the OTP verify or answer verification endpoints from that chat submit action

### Requirement: Dedicated OTP controlled input
The frontend SHALL render a dedicated OTP input (not the ordinary chat composer) when the backend session status indicates OTP verification is required, and SHALL submit OTP values only to the OTP verification API.

#### Scenario: OTP form submits to verification API
- **WHEN** the user enters an OTP of the configured length and submits the OTP form
- **THEN** the frontend calls the OTP verification endpoint with the active session id and refreshes status from the backend response

#### Scenario: Empty OTP cannot be submitted
- **WHEN** the OTP field is empty
- **THEN** the frontend blocks submission via client-side validation before calling the API

### Requirement: Backend-driven dynamic challenge inputs
The frontend SHALL select and render challenge-specific input components from the backend challenge descriptor (`challenge_type` / `input_type`), supporting date of birth, registered name, last transaction amount, NID number, and passport number. The frontend MUST NOT invent, skip, or change the active challenge type independently of backend responses.

#### Scenario: Descriptor selects DOB input
- **WHEN** the backend returns an active challenge with type `date_of_birth`
- **THEN** the frontend renders the date-of-birth controlled input and does not render a different challenge form as active

#### Scenario: Irrelevant chat does not change the active form
- **WHEN** the user sends an irrelevant chat message while a challenge form is active
- **THEN** the active challenge input remains the one described by the latest backend status/challenge response

#### Scenario: Skip request in chat does not advance the challenge
- **WHEN** the user asks in chat to skip the current challenge
- **THEN** the frontend does not call answer verification to advance and continues showing the backend-active challenge form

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
The frontend SHALL display challenge progress from backend fields (for example completed vs required challenges), SHALL show backend-driven status and error messages, and SHALL provide loading, timeout, and retry affordances for in-flight API calls.

#### Scenario: Progress reflects backend counters
- **WHEN** the backend reports completed and required challenge counts
- **THEN** the frontend progress indicator matches those backend values

#### Scenario: Expired session cannot continue
- **WHEN** the backend indicates the session is expired or rejects further actions as expired
- **THEN** the frontend disables continuing verification actions and shows a backend-driven expired/error state

#### Scenario: Request timeout shows retry
- **WHEN** a recovery or conversation API call times out or fails transiently
- **THEN** the frontend shows a non-success state with a retry path and does not mark verification as successful locally

### Requirement: Simulated PIN reset screen after backend authorization only
The frontend SHALL show the simulated secure PIN reset screen only when the backend reports authorization has been issued for the session. The screen MUST be simulated for demo purposes and MUST NOT collect or log a real banking PIN. Tampering with frontend-only state MUST NOT reveal the screen.

#### Scenario: Authorized session shows PIN reset demo
- **WHEN** the backend status (or authorize-demo response) indicates authorization is issued
- **THEN** the frontend displays the simulated PIN reset screen

#### Scenario: Unauthorized frontend claim ignored
- **WHEN** local frontend state is manipulated to claim verification or authorization success without a matching backend authorization
- **THEN** the simulated PIN reset screen is not shown as authorized

### Requirement: Frontend component and API integration tests
The frontend test suite SHALL cover controlled-input behavior, empty/invalid submission blocking, chat-versus-form separation, expired-session handling, and authorization-gated PIN reset visibility using component and API-client integration tests.

#### Scenario: Tests assert PIN reset gate
- **WHEN** the frontend test suite runs
- **THEN** it includes a case proving the PIN reset demo remains hidden without backend authorization and appears when authorization is present in API responses
