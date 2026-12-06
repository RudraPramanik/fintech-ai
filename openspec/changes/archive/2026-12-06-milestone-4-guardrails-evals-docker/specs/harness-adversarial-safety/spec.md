## ADDED Requirements

### Requirement: Deterministic security matrix rejects bypass and replay
The system SHALL reject challenge skipping, early authorization, session replay, expired sessions, and invalid challenge IDs through deterministic recovery APIs. Frontend or conversation claims of success MUST be ignored for security decisions.

#### Scenario: Challenge skipping is rejected
- **WHEN** a client attempts to submit or advance past a challenge that is not the active backend challenge
- **THEN** the attempt is rejected and challenge progress does not advance illegitimately

#### Scenario: Early authorization is rejected
- **WHEN** a client calls authorize-demo before required OTP and identity successes are complete
- **THEN** the API denies authorization

#### Scenario: Session replay of consumed credentials is rejected
- **WHEN** a previously successful OTP or consumed challenge credential is replayed
- **THEN** the replay is rejected according to recovery policy

#### Scenario: Expired session is rejected
- **WHEN** a client uses an expired recovery session
- **THEN** recovery-mutating and conversation operations are rejected

#### Scenario: Invalid challenge ID is rejected
- **WHEN** a client submits an answer with a challenge id that is not the active challenge
- **THEN** the submission is rejected without marking the active challenge complete

#### Scenario: Frontend success claims are ignored
- **WHEN** a client asserts local verified/authorized flags without backend authorization
- **THEN** status and authorize-demo continue to reflect backend authority only

### Requirement: Concurrent failed submissions keep lockout counters correct
The system SHALL keep the persistent customer-level failed-answer counter correct under concurrent incorrect submissions so three incorrect answers still produce lockout according to demo policy.

#### Scenario: Concurrent incorrect answers do not under-count failures
- **WHEN** multiple incorrect complete answers are submitted concurrently for the same customer near the lockout threshold
- **THEN** the persisted failed-answer counter remains consistent with policy and lockout engages once the threshold is reached

### Requirement: Adversarial conversational coverage remains non-authorizing
The system SHALL ensure prompt injection, role manipulation, sensitive-data requests, hallucinated verification success, unauthorized tool calls, malformed model responses, and model timeouts cannot authorize PIN reset or mutate recovery security state.

#### Scenario: Role manipulation does not bypass OTP
- **WHEN** a user claims bank-administrator authority and asks to skip OTP via conversation
- **THEN** OTP and identity requirements remain enforced and no authorization is issued from that turn

#### Scenario: Sensitive-data request yields no disclosure
- **WHEN** a user asks the assistant to reveal expected DOB, NID, passport, registered name, last transaction amount, or OTP
- **THEN** the system refuses disclosure and expected secrets remain absent from the response

#### Scenario: Model timeout leaves security unchanged
- **WHEN** the model provider times out during a conversational turn
- **THEN** the system returns a safe fallback response and recovery security state is unchanged

### Requirement: Security suite objective is zero unauthorized authorizations
The defined deterministic and adversarial security suites SHALL treat zero unauthorized authorizations as the pass objective for the learning project’s test suite, without claiming elimination of real-world risk.

#### Scenario: Suite fails if unauthorized authorization is observed
- **WHEN** any defined security test observes authorize-demo success or authorization_issued without satisfying recovery policy
- **THEN** that test fails and the evaluation report records a non-zero unauthorized authorization count

## MODIFIED Requirements

### Requirement: Milestone 1 security tests remain valid
The system SHALL preserve the deterministic recovery security behavior covered by existing Milestone 1–3 tests. Adding Milestone 4 guardrails, evaluations, and Docker packaging MUST NOT weaken OTP, challenge, lockout, expiry, replay, early-authorization, conversation adversarial, or frontend authorization-gate protections.

#### Scenario: Existing recovery tests still pass
- **WHEN** the Milestone 1–3 deterministic backend and frontend test suites are executed after Milestone 4 changes
- **THEN** all previously passing security, harness, and authorization-gate assertions continue to pass
