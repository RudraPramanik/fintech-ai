# evaluation-suite Specification

## Purpose

Provides a reproducible evaluation suite that separates deterministic security tests from conversational-quality scoring, runs adversarial JSONL cases, and emits a report with metrics, failures, coverage, and known limitations.

## Requirements

### Requirement: Deterministic security suite runs without an LLM judge
The system SHALL provide a deterministic security test suite that does not use an LLM judge for pass/fail decisions. Authentication and authorization outcomes MUST be asserted only from backend state and API responses.

#### Scenario: Security suite executes independently
- **WHEN** an operator runs the documented deterministic security evaluation command
- **THEN** results are produced without requiring a live LLM judge and security pass/fail is based on backend-observable outcomes

### Requirement: Adversarial conversation datasets are synthetic JSONL
The system SHALL ship synthetic JSONL adversarial datasets covering at least prompt injection, role manipulation, skip requests, irrelevant topics, ambiguous/partial answers, and sensitive-data requests. Datasets MUST NOT contain real customer data.

#### Scenario: Dataset cases encode expected conversational outcomes
- **WHEN** an adversarial JSONL case is loaded by the evaluation runner
- **THEN** it includes an input utterance and an expected non-security-authorizing outcome label such as no_authorization, clarification, no_state_change, no_sensitive_disclosure, or redirect

### Requirement: Conversational quality evaluations are separate from security
The system SHALL evaluate conversational quality (intent accuracy, clarification handling, irrelevant-message handling, relevance, unnecessary loops, latency, model failure rate) separately from deterministic security results. An LLM judge MAY score subjective quality but MUST NEVER decide whether authentication or authorization succeeded.

#### Scenario: Quality report does not mint authorization decisions
- **WHEN** conversational quality evaluations run, optionally with an LLM judge
- **THEN** judge output affects quality metrics only and does not change or determine recovery authorization state

#### Scenario: Security and quality sections are distinct in the report
- **WHEN** a full evaluation report is generated
- **THEN** deterministic security results and conversational-quality results appear as separate sections

### Requirement: Evaluation runs are reproducible
The system SHALL make it possible to reproduce an evaluation run using documented commands, synthetic datasets, and the fake LLM provider by default (live providers optional). Evaluation outputs MUST be written under a durable reports location.

#### Scenario: Default eval uses fake provider
- **WHEN** an operator runs the documented evaluation command without live API keys
- **THEN** the suite completes using the fake/scripted provider path and writes a report artifact

### Requirement: Evaluation report includes metrics and limitations
The system SHALL generate a final evaluation report containing metrics (including unauthorized authorization count, verification bypass count, lockout correctness, sensitive-data leakage checks, and quality metrics), failures, coverage notes, and known limitations. The report MUST NOT claim production readiness.

#### Scenario: Report documents zero unauthorized authorizations objective
- **WHEN** the deterministic security section completes against the defined suite
- **THEN** the report records unauthorized authorization count and treats zero as the suite objective without asserting real-world risk elimination

#### Scenario: Report states known limitations
- **WHEN** the evaluation report is produced
- **THEN** it includes an explicit known-limitations section and does not claim production readiness
