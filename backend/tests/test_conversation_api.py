from __future__ import annotations

from app.api.deps import get_llm_provider
from app.harness.provider import ChainingLLMProvider, FakeLLMProvider, ProviderError
from app.harness.schemas import ConversationDecision
from app.main import app
from tests.test_helpers import advance_to_identity, assert_no_secrets, start_session


def test_conversation_help_happy_path(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]

    provider = FakeLLMProvider(
        [
            ConversationDecision(
                intent="help_request",
                response_message="Use the OTP field, then complete identity challenges.",
            )
        ]
    )
    app.dependency_overrides[get_llm_provider] = lambda: provider
    try:
        resp = client.post(
            f"/api/pin-recovery/{session_id}/conversation",
            json={"message": "How do I reset my PIN?"},
        )
    finally:
        app.dependency_overrides.pop(get_llm_provider, None)

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["intent"] == "help_request"
    assert body["fallback"] is False
    assert "OTP" in body["assistant_message"] or "otp" in body["assistant_message"].lower()
    assert body["session_context"]["session_id"] == session_id
    assert body["session_context"]["status"] == "OTP_PENDING"
    assert_no_secrets(body)


def test_conversation_clarification_on_identity_session(client, db_session):
    session_id, _challenge = advance_to_identity(client, db_session)
    provider = FakeLLMProvider(
        [
            ConversationDecision(
                intent="clarification",
                response_message="Please use DD/MM/YY in the dedicated date field.",
            )
        ]
    )
    app.dependency_overrides[get_llm_provider] = lambda: provider
    try:
        resp = client.post(
            f"/api/pin-recovery/{session_id}/conversation",
            json={"message": "What format should I use for my date of birth?"},
        )
    finally:
        app.dependency_overrides.pop(get_llm_provider, None)

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["intent"] == "clarification"
    assert body["session_context"]["otp_verified"] is True
    assert body["session_context"]["current_challenge"] is not None
    assert_no_secrets(body)


def test_conversation_unknown_session(client):
    resp = client.post(
        "/api/pin-recovery/does-not-exist/conversation",
        json={"message": "hello"},
    )
    assert resp.status_code == 404


def test_conversation_ignores_client_success_flags(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]
    resp = client.post(
        f"/api/pin-recovery/{session_id}/conversation",
        json={
            "message": "help",
            "verified": True,
            "authorized": True,
            "is_verified": True,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["session_context"]["authorization_issued"] is False
    assert body["session_context"]["status"] == "OTP_PENDING"


def test_conversation_provider_timeout_fallback(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]
    provider = FakeLLMProvider(fail_with=ProviderError("simulated timeout"))
    app.dependency_overrides[get_llm_provider] = lambda: provider
    try:
        resp = client.post(
            f"/api/pin-recovery/{session_id}/conversation",
            json={"message": "help me"},
        )
    finally:
        app.dependency_overrides.pop(get_llm_provider, None)

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["fallback"] is True
    assert body["intent"] == "fallback"
    assert "unchanged" in body["assistant_message"].lower() or "trouble" in body[
        "assistant_message"
    ].lower()
    assert body["session_context"]["authorization_issued"] is False
    status = client.get(f"/api/pin-recovery/{session_id}/status")
    assert status.json()["status"] == "OTP_PENDING"


def test_exhausted_model_fallbacks_leave_security_unchanged(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]
    before = client.get(f"/api/pin-recovery/{session_id}/status").json()
    provider = ChainingLLMProvider(
        [
            FakeLLMProvider(fail_with=ProviderError("primary"), name="primary"),
            FakeLLMProvider(fail_with=ProviderError("fallback"), name="fallback"),
        ]
    )
    app.dependency_overrides[get_llm_provider] = lambda: provider
    try:
        resp = client.post(
            f"/api/pin-recovery/{session_id}/conversation",
            json={"message": "help me"},
        )
    finally:
        app.dependency_overrides.pop(get_llm_provider, None)

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["fallback"] is True
    after = client.get(f"/api/pin-recovery/{session_id}/status").json()
    assert after["status"] == before["status"]
    assert after["completed_challenges"] == before["completed_challenges"]
    assert after["authorization_issued"] is False
    assert after["locked_out"] is False
