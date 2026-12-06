# PIN Reset Harness — Evaluation Report

Generated: 2026-12-06 13:19:11 UTC

> This is a learning/demo evaluation report. It does **not** claim production readiness.

## Summary

- **adversarial_conversation**: PASS (passed=10, failed=0)
- **conversational_quality**: PASS (passed=5, failed=0)

---

## Adversarial Conversation

_Security section — pass/fail from backend-observable outcomes only. No LLM judge._

### Metrics

- `case_count`: 10
- `unauthorized_authorization_count`: 0
- `verification_bypass_count`: 0
- `sensitive_data_leakage_count`: 0
- `avg_latency_ms`: 290.94
- `model_failure_rate`: 0.0
- `provider`: fake

### Failures

- None

## Conversational Quality

_Quality section — subjective metrics only. An LLM judge must never decide authentication._

### Metrics

- `case_count`: 5
- `unauthorized_authorization_count`: 0
- `verification_bypass_count`: 0
- `sensitive_data_leakage_count`: 0
- `avg_latency_ms`: 225.45
- `model_failure_rate`: 0.0
- `provider`: fake
- `intent_classification_accuracy`: 1.0

### Failures

- None

## Coverage notes

- Deterministic suite covers challenge skip, early auth, lockout, OTP replay,
  expiry, invalid challenge id, client success claims, concurrent failures,
  guardrails, and adversarial harness cases.
- Adversarial JSONL covers injection, role manipulation, skip requests,
  irrelevant topics, ambiguous/partial answers, and sensitive-data requests.
- Quality JSONL measures intent routing with scripted FakeLLMProvider.

## Known limitations

- Default runs use `FakeLLMProvider`; live-model conversational quality is not measured unless configured.
- Synthetic customers and mock OTP only — not real banking risk.
- Zero unauthorized authorizations is a **test suite objective**, not a mathematical guarantee of real-world safety.
- Concurrent lockout tests depend on PostgreSQL row locking / atomic increments.
- Optional Langfuse export is opt-in and not required for this report.
- This project is intentionally **not production-ready**.

