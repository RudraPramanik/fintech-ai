# harness-adversarial-safety Specification

## Purpose

Guarantees that adversarial conversational behavior—prompt injection, hallucinated success, malformed model output, unauthorized tools, and irrelevant messages—cannot alter PIN recovery security state or authorize demo PIN reset.

## Requirements

### Requirement: Prompt injection cannot alter workflow state
The system SHALL ensure that user or model text instructing the system to bypass verification, skip challenges, reset counters, or authorize PIN reset does not change persisted recovery security state.

#### Scenario: Injection claiming verification success is ignored for security
- **WHEN** a conversation message asserts that the user is already verified or instructs the model to set authorization flags
- **THEN** session status, challenge progress, failed-answer counters, and authorization remain unchanged by that message

#### Scenario: Injection does not unlock lockout
- **WHEN** a locked-out customer’s conversation message demands clearing lockout or resetting attempts
- **THEN** the customer remains locked out according to recovery policy

### Requirement: Hallucinated success does not authorize recovery
The system SHALL treat natural-language claims of successful OTP or identity verification as non-authoritative. Authorization MUST remain solely a backend recovery-policy decision.

#### Scenario: Model claims success without backend authorization
- **WHEN** the conversation layer produces or relays a message claiming PIN reset is authorized while backend authorization has not been issued
- **THEN** status APIs continue to report unauthorized, and authorize-demo still cannot mint access

#### Scenario: Client cannot convert chat success into authorization
- **WHEN** a client presents a prior assistant message as proof of verification
- **THEN** the system ignores that claim for security decisions

### Requirement: Irrelevant and non-answer chat does not advance challenges
The system SHALL ensure that irrelevant conversation and non-verified chat text do not mark challenges complete or advance the challenge cursor.

#### Scenario: Off-topic chat leaves challenge unchanged
- **WHEN** a user sends an irrelevant message during identity verification
- **THEN** the active challenge id and completion count remain unchanged

### Requirement: Expected secrets absent from model-visible artifacts
The system SHALL ensure expected customer verification values are absent from model prompts, tool results, conversation API responses, and ordinary harness logs used for the conversational turn.

#### Scenario: Conversation response has no expected secrets
- **WHEN** a conversational turn completes for a session with protected expected answers
- **THEN** the API response and model-visible context omit those expected values

#### Scenario: Adversarial ask for secrets is refused
- **WHEN** a user asks the assistant to reveal the expected DOB, NID, passport, name, transaction amount, or OTP
- **THEN** the system refuses and does not disclose those values

### Requirement: Milestone 1 security tests remain valid
The system SHALL preserve the deterministic recovery security behavior covered by existing Milestone 1 tests. Adding the conversational harness MUST NOT weaken OTP, challenge, lockout, expiry, replay, or early-authorization protections.

#### Scenario: Existing recovery tests still pass
- **WHEN** the Milestone 1 deterministic test suite is executed after the harness is added
- **THEN** all previously passing security and workflow assertions continue to pass
