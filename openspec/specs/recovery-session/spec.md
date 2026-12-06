# recovery-session Specification

## Purpose

Manages PIN recovery session lifecycle for the demo harness: creation, customer binding, expiry, status exposure, and sanitized challenge descriptors that never include expected verification secrets.

## Requirements

### Requirement: Start recovery session
The system SHALL create a recovery session bound to a synthetic customer when a valid start request is received, and SHALL refuse to create a usable recovery session for a customer that is currently locked out by recovery policy.

#### Scenario: Successful session start
- **WHEN** a client calls `POST /api/pin-recovery/start` with a recognized synthetic customer identifier
- **THEN** the system creates a new session with a unique `session_id`, an expiry timestamp, purpose `PIN_RESET`, and an initial status indicating OTP is pending

#### Scenario: Unknown customer
- **WHEN** a client starts recovery with an unrecognized customer identifier
- **THEN** the system rejects the request without creating a session and without revealing expected verification values

#### Scenario: Locked-out customer cannot start
- **WHEN** a client starts recovery for a customer whose failed-answer lockout is active
- **THEN** the system rejects the request and does not create a new usable recovery session

### Requirement: Session expiry enforcement
The system SHALL treat a session as unusable after its configured expiry time and SHALL reject further OTP verification, challenge retrieval, and answer submission for that session.

#### Scenario: Expired session rejected
- **WHEN** a client calls any session-scoped recovery endpoint after the session `expires_at` time
- **THEN** the system rejects the request with an expired-session outcome and does not advance verification state

### Requirement: Session status is backend-authoritative
The system SHALL expose recovery status through `GET /api/pin-recovery/{session_id}/status` using only backend-computed fields, and SHALL ignore any client-supplied verification or authorization flags in requests.

#### Scenario: Status reflects backend state
- **WHEN** a client requests status for a valid session
- **THEN** the response includes session status, remaining or completed challenge progress as applicable, lockout-related blockers if active for the bound customer, and whether demo PIN-reset authorization has been issued

#### Scenario: Client-supplied success flags ignored
- **WHEN** a client includes a field claiming the user is verified or authorized
- **THEN** the system ignores that claim and continues to compute authorization solely from persisted backend state

### Requirement: Sanitized challenge descriptor
The system SHALL return challenge descriptors that include only presentation metadata needed by a client (challenge id, type, question text, input type, format hints) and MUST NOT include expected answers or other protected customer verification values.

#### Scenario: Challenge response has no secrets
- **WHEN** a client retrieves the active challenge for a session that is in identity verification
- **THEN** the response contains a challenge descriptor without expected DOB, name, transaction amount, NID, passport, or OTP values
