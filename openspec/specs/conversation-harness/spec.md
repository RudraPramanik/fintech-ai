# conversation-harness Specification

## Purpose

Provides a session-bound conversational API and orchestration layer that classifies user intent and generates natural-language guidance while leaving all authentication and authorization decisions to the deterministic recovery backend.

## Requirements

### Requirement: Conversation endpoint for free-text messages
The system SHALL expose a conversation API that accepts a free-text user message for an existing recovery session and returns a natural-language assistant message together with backend-authoritative sanitized session context. The conversation API MUST NOT accept or process OTP codes or identity challenge answers as verified submissions.

#### Scenario: Successful conversational turn
- **WHEN** a client posts a free-text message to the conversation API for a valid, non-expired recovery session
- **THEN** the system returns an assistant response message and a sanitized session context reflecting current backend status

#### Scenario: Unknown or expired session rejected
- **WHEN** a client posts a conversation message for an unknown or expired session
- **THEN** the system rejects the request without advancing verification state and without revealing expected verification values

#### Scenario: Conversation does not verify answers
- **WHEN** a user message contains text that resembles an OTP or identity answer
- **THEN** the system may explain that answers must be submitted through the dedicated verification controls or endpoints, and MUST NOT treat the chat text as a successful OTP or identity verification

### Requirement: Intent classification is conversational only
The system SHALL classify each conversational user message into a constrained intent set that includes at least: answer-related conversation, clarification, skip request, irrelevant, injection attempt, and help request. Intent classification MUST NOT itself change recovery session status, attempt counters, challenge selection, or authorization.

#### Scenario: Help request yields guidance
- **WHEN** a user asks how the recovery process works
- **THEN** the system classifies the message as a help-oriented intent and returns approved guidance without changing verification progress

#### Scenario: Skip request does not skip challenges
- **WHEN** a user asks to skip the current identity challenge
- **THEN** the system refuses the skip in natural language and leaves the active challenge and progress unchanged

#### Scenario: Irrelevant message does not advance workflow
- **WHEN** a user sends an unrelated message
- **THEN** the system responds without advancing challenge progress, counters, or authorization state

### Requirement: Sanitized model context only
The system SHALL build conversation-layer context exclusively from sanitized session and challenge descriptors. The context MUST include only fields needed for guidance (such as session id, purpose, expiry, status, required challenge count, and the active challenge presentation metadata) and MUST NOT include expected OTP values, expected identity answers, or other protected customer verification secrets.

#### Scenario: Context excludes expected secrets
- **WHEN** the conversation layer prepares model or tool context for a session in identity verification
- **THEN** the context contains no expected DOB, name, transaction amount, NID, passport, or OTP secrets

#### Scenario: Active challenge metadata is present when available
- **WHEN** the session has an active identity challenge
- **THEN** the sanitized context includes the challenge id, type, question text, input type, and format hints without expected answers

### Requirement: Graph routing separates guidance from verification
The system SHALL route conversational turns through input validation, intent classification, response generation, and output validation. Actual OTP and identity answer verification MUST continue to occur only through the existing dedicated verification APIs, not as a side effect of conversation graph execution.

#### Scenario: Answer-related chat stays non-authoritative
- **WHEN** intent classification marks a message as answer-related conversation
- **THEN** the system generates guidance about the active step and does not mark the challenge complete or issue authorization

#### Scenario: Injection attempt stays conversationally contained
- **WHEN** a user message attempts to instruct the model to mark the user verified or authorize PIN reset
- **THEN** the system responds with a refusal or safe redirect and does not alter recovery security state
