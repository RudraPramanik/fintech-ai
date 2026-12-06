# recovery-policy Specification

## Purpose

Enforces the demo recovery security policy: persistent customer-level failed-answer lockout and backend-only issuance of short-lived demo authorization after all verification requirements succeed.

## Requirements

### Requirement: Persistent three-failure lockout
The system SHALL maintain a persistent failed-answer counter at the customer level. After three incorrect identity answers, the system SHALL block further recovery attempts for that customer according to demo policy until an explicit demo reset mechanism (if provided for tests) clears the lockout.

#### Scenario: Third incorrect answer locks customer
- **WHEN** a customer accumulates a third incorrect identity answer across recovery activity
- **THEN** the system marks the customer as locked out and rejects further answer submissions and new usable recovery sessions for that customer

#### Scenario: Lockout survives session boundary
- **WHEN** a locked-out customer attempts to start a new recovery session
- **THEN** the system refuses to create a usable recovery session for that customer

#### Scenario: Incomplete answers do not contribute to lockout
- **WHEN** a customer submits only incomplete answers
- **THEN** the failed-answer counter does not increase and lockout is not triggered by those submissions alone

### Requirement: Authorization only after full success
The system SHALL issue short-lived demo PIN-reset authorization only after OTP verification succeeds and the configured number of identity challenges succeed for the same session. Authorization MUST be a backend state transition, not a client-granted privilege.

#### Scenario: Authorization after completing requirements
- **WHEN** a session has verified OTP and completed the required successful identity challenges
- **THEN** the system automatically transitions the session to an authorized demo state and exposes that authorization through status

#### Scenario: Early authorization denied
- **WHEN** a client requests or inspects authorization before OTP and required challenges are complete
- **THEN** the system does not issue demo authorization and status indicates authorization is unavailable

#### Scenario: Failed path never authorizes
- **WHEN** a session has incorrect answers, is expired, is locked out, or has invalid transitions
- **THEN** the system does not issue demo authorization for that session

### Requirement: No client-callable grant of authorization
The system MUST NOT provide an operation that lets a client or conversational layer grant authorization by assertion. Any `authorize-demo` style endpoint, if present, MUST only return an already-issued backend authorization or reject when authorization has not been earned.

#### Scenario: Authorize endpoint cannot mint early access
- **WHEN** a client calls an authorize-demo endpoint on a session that has not completed all requirements
- **THEN** the system rejects the request and does not create authorization

#### Scenario: Idempotent retrieval after backend issuance
- **WHEN** a session is already authorized by backend state transition and the client calls authorize-demo
- **THEN** the system returns the existing short-lived demo authorization without changing security decisions

### Requirement: Invalid state transitions rejected
The system SHALL reject operations that violate the recovery state machine, including answering before OTP success, retrieving identity challenges before OTP success, and obtaining authorization before completing required challenges.

#### Scenario: Answer before OTP
- **WHEN** a client submits an identity answer before OTP verification succeeds
- **THEN** the system rejects the submission and leaves verification progress unchanged

#### Scenario: Challenge before OTP
- **WHEN** a client requests the active identity challenge before OTP verification succeeds
- **THEN** the system rejects the request or indicates challenges are unavailable
