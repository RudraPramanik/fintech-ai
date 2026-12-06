# otp-verification Specification

## Purpose

Provides mock OTP generation and verification for PIN recovery so the demo can exercise OTP gating without real SMS delivery or telecom integrations.

## Requirements

### Requirement: Mock OTP issued on session start
The system SHALL generate a mock OTP for a newly created recovery session, persist it server-side for verification, and make the OTP available only through a demo-safe inspection channel (for example a test/dev response field or test harness helper), never through LLM context.

#### Scenario: OTP created with session
- **WHEN** a recovery session is successfully started
- **THEN** the system stores a mock OTP bound to that session and the session status indicates OTP verification is pending

### Requirement: Valid OTP advances session
The system SHALL verify a submitted OTP against the session-bound mock OTP and, on success, advance the session into identity-challenge pending state.

#### Scenario: Correct OTP accepted
- **WHEN** a client submits the correct OTP for an active, non-expired session via `POST /api/pin-recovery/{session_id}/otp/verify`
- **THEN** the system marks OTP verification successful and makes identity challenges available for that session

### Requirement: Invalid OTP rejected
The system SHALL reject an incorrect OTP without advancing the session into identity verification.

#### Scenario: Incorrect OTP rejected
- **WHEN** a client submits an incorrect OTP for an active session
- **THEN** the system rejects the verification, leaves the session in OTP-pending state, and does not expose identity challenges as completed

### Requirement: OTP verify state guards
The system SHALL reject OTP verification attempts that are invalid for the current session state, including already-verified OTP, expired sessions, and locked-out customers.

#### Scenario: Replay after successful OTP
- **WHEN** a client submits OTP again after OTP verification has already succeeded for the session
- **THEN** the system rejects the request as an invalid state transition

#### Scenario: OTP on expired session
- **WHEN** a client submits OTP for an expired session
- **THEN** the system rejects the request and does not mark OTP as verified
