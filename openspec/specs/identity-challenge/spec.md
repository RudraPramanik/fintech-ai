# identity-challenge Specification

## Purpose

Defines backend-controlled identity challenge selection and answer verification for PIN recovery, including incomplete-versus-incorrect handling and challenge ID replay protection, without exposing expected answers outside backend storage.

## Requirements

### Requirement: Backend-controlled challenge selection
After successful OTP verification, the system SHALL select a fixed ordered set of identity challenges for the session once, persist that selection, and MUST NOT re-randomize the active challenge on every request. The number of required successful challenges SHALL be configurable on the backend (demo default: 3).

#### Scenario: Challenges selected once per session
- **WHEN** OTP verification succeeds for a session
- **THEN** the system persists an ordered challenge plan for that session and subsequent challenge retrieval returns the current challenge from that plan

#### Scenario: Challenge not client-selectable
- **WHEN** a client requests a different challenge type than the active backend-selected challenge
- **THEN** the system does not change the active challenge based on that client request

### Requirement: Supported challenge types
The system SHALL support verifying these challenge types as strings or typed values according to policy: date of birth, registered full name, last transaction amount, NID number, and passport number. NID and passport values MUST be treated as strings so leading zeros and alphanumeric formats are preserved.

#### Scenario: Each supported type is verifiable
- **WHEN** the active challenge is one of the five supported types and the client submits a complete correct answer for that type
- **THEN** the system accepts the answer and advances challenge progress according to the session plan

### Requirement: Incomplete answers do not count as failures
The system SHALL distinguish incomplete or ambiguous answers from incorrect answers. Incomplete answers MUST trigger a clarification-oriented outcome and MUST NOT increment the failed-answer counter.

#### Scenario: Partial date of birth
- **WHEN** the active challenge is date of birth and the client submits a partial value missing required components
- **THEN** the system returns an incomplete/clarification outcome, does not mark the challenge as failed, and does not increment the failed-answer counter

#### Scenario: Empty answer
- **WHEN** the client submits an empty answer for the active challenge
- **THEN** the system treats the submission as incomplete rather than incorrect

### Requirement: Incorrect answers are counted
The system SHALL reject complete but incorrect answers, keep the same active challenge (unless policy advances otherwise), and record a failed attempt through recovery policy.

#### Scenario: Wrong complete answer
- **WHEN** the client submits a complete answer that does not match the expected value after backend normalization
- **THEN** the system rejects the answer as incorrect and records a failed attempt

### Requirement: Challenge ID and replay protection
Every active challenge SHALL have a unique `challenge_id`. Answer submissions MUST include the active `challenge_id`. The system SHALL reject stale, unknown, or already-consumed challenge IDs without advancing progress.

#### Scenario: Matching challenge ID accepted for verification attempt
- **WHEN** the client submits an answer with the current active `challenge_id`
- **THEN** the system evaluates the answer under identity verification rules

#### Scenario: Stale challenge ID rejected
- **WHEN** the client submits an answer with a previous or unknown `challenge_id`
- **THEN** the system rejects the submission as a replay or stale challenge and does not count it as a successful verification

### Requirement: Answer verification stays server-side
Expected challenge answers MUST remain in backend-controlled storage and MUST NOT be returned in API responses, logs intended for conversational context, or any client-visible payload.

#### Scenario: Expected values absent from challenge and status payloads
- **WHEN** a client retrieves the active challenge or session status
- **THEN** the payloads do not include expected DOB, registered name, transaction amount, NID, or passport values
