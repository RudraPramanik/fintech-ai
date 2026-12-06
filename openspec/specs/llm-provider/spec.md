# llm-provider Specification

## Purpose

Defines a provider-agnostic LLM interface for structured conversational decisions, with timeouts, retries, malformed-output rejection, and safe fallbacks so model failures never become security decisions.

## Requirements

### Requirement: Provider abstraction
The system SHALL invoke language models only through a provider abstraction that can be swapped without changing conversation orchestration or recovery security services.

#### Scenario: Orchestration does not depend on a single vendor SDK
- **WHEN** the conversation harness requests intent classification or response generation
- **THEN** it calls the provider abstraction rather than embedding a vendor-specific client throughout security services

#### Scenario: Test double can replace live provider
- **WHEN** automated tests run without a live LLM credential
- **THEN** a fake or stub provider can supply deterministic structured outputs for harness tests

### Requirement: Structured conversational decision output
The system SHALL require model outputs used for routing to conform to a validated structured schema that includes a constrained intent value and a response message. Outputs that fail schema validation MUST be rejected.

#### Scenario: Valid structured decision accepted
- **WHEN** the provider returns a payload matching the conversational decision schema
- **THEN** the harness accepts the decision for routing and response handling

#### Scenario: Malformed structured output rejected
- **WHEN** the provider returns missing fields, an unknown intent, or otherwise invalid structured output
- **THEN** the system rejects that output and does not apply it as a security or workflow mutation

### Requirement: Timeout, retry, and safe fallback
The system SHALL enforce a configured model timeout, MAY retry transient provider failures a bounded number of times, and MUST return a safe fallback assistant message when the model is unavailable or repeatedly fails. Fallback responses MUST NOT claim verification success or grant authorization.

#### Scenario: Model timeout yields safe fallback
- **WHEN** the provider exceeds the configured timeout
- **THEN** the conversation API returns a safe fallback message and leaves recovery security state unchanged

#### Scenario: Exhausted retries yield safe fallback
- **WHEN** transient provider failures exhaust the configured retry budget
- **THEN** the conversation API returns a safe fallback message without advancing challenges or issuing authorization

#### Scenario: Fallback never claims success
- **WHEN** a fallback response is returned after model failure
- **THEN** the message does not state that OTP or identity verification succeeded and authorization status remains backend-computed
