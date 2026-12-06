# docker-local-runtime Specification

## Purpose

Packages the demo stack for local Docker Compose so operators can start PostgreSQL, the FastAPI backend, and the Next.js frontend together and smoke-verify the PIN recovery journey without manual multi-process setup.

## Requirements

### Requirement: Compose stack starts core demo services
The system SHALL provide a Docker Compose configuration that starts PostgreSQL, the backend API, and the frontend UI with documented environment placeholders. Default configuration MUST use the fake LLM provider so the stack boots without live vendor keys.

#### Scenario: Fresh compose up exposes API and UI
- **WHEN** an operator runs the documented Docker Compose start command with example env values
- **THEN** PostgreSQL, backend, and frontend become reachable on their documented local ports

### Requirement: Services publish health readiness
The system SHALL expose health or readiness checks for backend (and database dependency as configured) so Compose or operators can detect when the API is ready to accept recovery requests.

#### Scenario: Backend health becomes ready after dependencies
- **WHEN** the Compose stack finishes starting successfully
- **THEN** the backend health endpoint reports ready and can accept a start-recovery request

### Requirement: Docker smoke path covers the recovery journey
The system SHALL document and support a smoke verification path against the Compose stack that exercises start → OTP → identity challenges → backend authorization → simulated PIN reset UI gate, using demo/synthetic data only.

#### Scenario: Smoke journey reaches authorization without chat authority
- **WHEN** the documented Docker smoke steps are executed against a healthy stack with fake LLM mode
- **THEN** backend authorization is issued only after deterministic verification succeeds, and chat alone cannot unlock the simulated PIN reset screen

### Requirement: Compose env keeps secrets out of source control
The system SHALL provide Compose/env examples with empty placeholders for API keys and database credentials suitable for local demo use. Live secrets MUST NOT be committed.

#### Scenario: Example env contains placeholders only
- **WHEN** an operator inspects committed Docker env example files
- **THEN** secret fields are empty placeholders and documentation instructs local-only secret values
