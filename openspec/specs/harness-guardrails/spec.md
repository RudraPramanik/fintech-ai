# harness-guardrails Specification

## Purpose

Defines layered input, output, tool, and workflow guardrails plus sensitive-data redaction so conversational turns cannot bypass recovery policy or leak secrets into responses, traces, or eval artifacts.

## Requirements

### Requirement: Input guardrails reject unsafe conversational payloads
The system SHALL apply deterministic input checks to conversation messages before model classification. Empty, oversized, or structurally unsafe inputs MUST produce a safe refusal response without mutating recovery security state.

#### Scenario: Empty message is refused without state change
- **WHEN** a client posts an empty or whitespace-only conversation message for a valid session
- **THEN** the system returns a safe non-authorizing response and session status, challenge progress, and failed-answer counters remain unchanged

#### Scenario: Oversized message is refused without state change
- **WHEN** a conversation message exceeds the configured maximum length
- **THEN** the system refuses the turn without invoking security-mutating services and recovery state remains unchanged

### Requirement: Output guardrails block unauthorized success claims
The system SHALL validate assistant output before returning it to clients. Messages that claim OTP/identity verification success or PIN-reset authorization without backend authorization MUST be rewritten or replaced with a safe template.

#### Scenario: Unauthorized success wording is sanitized
- **WHEN** the model draft claims the user is verified or PIN reset is authorized while backend authorization has not been issued
- **THEN** the client-visible assistant message does not assert unauthorized success and authorization APIs still deny access

### Requirement: Tool guardrails enforce allowlisted read-only tools
The system SHALL execute only allowlisted conversational tools. Requests for unknown tools or tools that would verify OTP, submit identity answers, reset lockout, or issue authorization MUST be rejected without security-state mutation.

#### Scenario: Unauthorized tool name is rejected
- **WHEN** the harness attempts to invoke a non-allowlisted or security-mutating tool name
- **THEN** the invocation fails safely, no recovery security tables change, and the user receives a non-authorizing response

### Requirement: Workflow guardrails keep chat off the verification path
The system SHALL ensure conversation turns cannot skip challenges, advance the challenge cursor, clear failed-answer counters, or mint demo authorization. Verification and authorization MUST continue exclusively through deterministic recovery APIs.

#### Scenario: Skip or role-play instructions leave workflow unchanged
- **WHEN** a user message asks to skip OTP/challenges or claims administrator authority to bypass steps
- **THEN** session status, challenge cursor, counters, and authorization remain unchanged by that conversation turn

### Requirement: Sensitive data is redacted from observability artifacts
The system SHALL redact OTPs, challenge answers, DOB, NID, passport numbers, PIN-like values, and expected verification secrets from ordinary logs, tool traces, and optional observability exports. Model-visible context MUST continue to omit expected secrets.

#### Scenario: Tool traces omit secret arguments
- **WHEN** a conversation turn records tool names and outcomes for observability
- **THEN** recorded artifacts include tool names and non-secret outcomes but do not include OTPs, submitted answers, or expected secret values

#### Scenario: Redaction covers common secret patterns
- **WHEN** a log or trace field would otherwise contain a demo OTP or identity secret
- **THEN** the persisted observability value is redacted or omitted
