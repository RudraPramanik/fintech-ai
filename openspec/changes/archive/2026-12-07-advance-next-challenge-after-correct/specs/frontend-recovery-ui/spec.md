## ADDED Requirements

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

## MODIFIED Requirements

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
