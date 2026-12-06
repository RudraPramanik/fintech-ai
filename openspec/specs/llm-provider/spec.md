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

### Requirement: Multi-provider configuration for demo models
The system SHALL support selecting among at least these provider modes via configuration: `fake` (deterministic offline), NVIDIA NIM via an OpenAI-compatible HTTP API, and Gemini. Credential and base-URL settings for live providers MUST be read from environment/configuration. Example and committed env templates MUST use empty placeholders for secrets and MUST NOT embed live API keys.

#### Scenario: Fake remains default for offline and CI
- **WHEN** no live LLM provider is configured or `LLM_PROVIDER` is `fake`
- **THEN** the harness uses the deterministic fake provider and does not require live API keys

#### Scenario: NVIDIA NIM uses configured base URL and key
- **WHEN** the provider mode is configured for NVIDIA NIM with `NVIDIA_NIM_API_KEY` and `NVIDIA_NIM_API_BASE` set
- **THEN** classification requests are sent to that OpenAI-compatible base URL using the configured NIM credentials and primary model id

#### Scenario: Gemini uses configured API key
- **WHEN** the provider mode or fallback resolution selects Gemini and `GEMINI_API_KEY` is set
- **THEN** classification requests use the Gemini adapter with the configured Gemini model id

#### Scenario: Env templates omit live secrets
- **WHEN** an operator inspects committed `.env.example` values for LLM credentials
- **THEN** secret fields are empty placeholders rather than live key material

### Requirement: Primary model with distinct fallback chain
The system SHALL resolve a configured primary `LLM_MODEL` and MAY attempt one or more distinct models listed in `LLM_MODEL_FALLBACKS` when the primary provider/model fails transiently or is unavailable. Exhausting the fallback chain MUST yield the existing safe conversational fallback message and MUST leave recovery security state unchanged. Fallback model selection MUST NOT authorize recovery, skip challenges, or alter attempt counters.

#### Scenario: Primary success uses primary model only
- **WHEN** the primary configured model returns a valid structured conversational decision
- **THEN** the harness uses that decision and does not invoke fallback models for that turn

#### Scenario: Primary failure tries distinct fallback
- **WHEN** the primary model/provider fails and a distinct fallback model is configured
- **THEN** the harness attempts the next fallback model before returning the safe non-LLM fallback message

#### Scenario: Exhausted model fallbacks leave security unchanged
- **WHEN** primary and all configured model fallbacks fail
- **THEN** the conversation API returns the safe fallback assistant message with recovery session security state unchanged
