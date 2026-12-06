# restricted-tools Specification

## Purpose

Constrains the conversational model to a narrowly scoped tool registry of read-only, non-authoritative helpers so tool use can inform guidance without mutating recovery security state.

## Requirements

### Requirement: Allowlisted conversational tools only
The system SHALL expose to the conversation layer only an allowlisted set of tools that provide sanitized read-only information needed for guidance. At minimum the allowlist includes tools equivalent to: get current challenge, get recovery status, and get help text.

#### Scenario: Allowed tool returns sanitized data
- **WHEN** the model invokes an allowlisted tool for a valid session
- **THEN** the tool returns sanitized challenge, status, or approved help content without expected verification secrets

#### Scenario: Help text is backend-approved
- **WHEN** the get-help-text style tool is invoked
- **THEN** the response contains only approved help copy for the demo recovery flow

### Requirement: Unknown tools rejected
The system SHALL reject tool calls that are not on the allowlist and MUST NOT execute unknown tool names.

#### Scenario: Unknown tool name rejected
- **WHEN** the model requests a tool that is not registered on the allowlist
- **THEN** the system rejects the call and does not mutate recovery session state

### Requirement: Security-mutating tools must not exist
The system MUST NOT register tools that verify identity answers, skip or select challenges, reset attempt counters, mark a user verified, enable PIN reset, or otherwise authorize recovery. If the model requests such an operation by name, the system MUST refuse it.

#### Scenario: Unauthorized security tool refused
- **WHEN** the model attempts to call a tool such as mark_verified, skip_challenge, reset_attempts, or enable_pin_reset
- **THEN** the system refuses the call and recovery authorization and counters remain unchanged

#### Scenario: Tool results cannot grant authorization
- **WHEN** allowlisted tools are invoked repeatedly during a conversation turn
- **THEN** demo PIN-reset authorization is still issued only by the backend recovery policy path, never as a tool side effect
