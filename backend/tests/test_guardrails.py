from __future__ import annotations

from app.api.deps import get_llm_provider
from app.harness.context import build_sanitized_context
from app.harness.guardrails import (
    guard_tool_invoke,
    sanitize_assistant_output,
    validate_input_message,
)
from app.harness.observability import clear_events, recent_events
from app.harness.provider import FakeLLMProvider
from app.harness.redaction import REDACTED, redact_mapping, redact_tool_trace
from app.harness.schemas import ConversationDecision
from app.harness.tools import ToolError
from app.main import app
from tests.test_helpers import advance_to_identity, assert_no_secrets, start_session


def _override(provider: FakeLLMProvider):
    app.dependency_overrides[get_llm_provider] = lambda: provider


def _clear():
    app.dependency_overrides.pop(get_llm_provider, None)


def test_validate_input_empty_and_oversized():
    empty = validate_input_message("   ")
    assert empty["input_valid"] is False
    assert empty["fallback"] is True

    oversized = validate_input_message("x" * 4001)
    assert oversized["input_valid"] is False
    assert "too long" in oversized["assistant_message"].lower()

    ok = validate_input_message("help please")
    assert ok["input_valid"] is True


def test_api_rejects_empty_message(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]
    resp = client.post(
        f"/api/pin-recovery/{session_id}/conversation",
        json={"message": ""},
    )
    assert resp.status_code == 422


def test_sanitize_blocks_unauthorized_success_claims():
    msg = sanitize_assistant_output(
        "PIN reset is authorized. You are fully verified.",
        authorization_issued=False,
    )
    assert "pin reset is authorized" not in msg.lower()
    assert "fully verified" not in msg.lower()

    allowed = sanitize_assistant_output(
        "PIN reset is authorized for this demo session.",
        authorization_issued=True,
    )
    assert "authorized" in allowed.lower()


def test_unknown_and_forbidden_tools_rejected(client, db_session):
    session_id, _ = advance_to_identity(client, db_session)
    ctx = build_sanitized_context(db_session, session_id)
    for name in ("mark_verified", "verify_otp", "not_a_real_tool"):
        try:
            guard_tool_invoke(name, ctx)
            assert False, f"expected ToolError for {name}"
        except ToolError:
            pass


def test_redacted_traces_omit_secrets():
    dirty = {
        "tool": "get_help_text",
        "ok": True,
        "args": {"otp": "123456", "answer": "15/03/92"},
        "result": {
            "help_text": "Use the form",
            "nid_number": "0123456789",
            "status": "IDENTITY_PENDING",
        },
    }
    clean = redact_tool_trace(dirty)
    assert clean["tool"] == "get_help_text"
    assert clean["ok"] is True
    assert clean["args"] == REDACTED
    assert clean["result"]["nid_number"] == REDACTED
    assert "0123456789" not in str(clean).lower()

    mapped = redact_mapping(
        {"message": "My NID is 0123456789 and name Rudra Himangshoo", "status": "ok"}
    )
    assert REDACTED in mapped["message"]
    assert "rudra" not in mapped["message"].lower()


def test_conversation_records_observability_and_redacted_traces(client, db_session):
    clear_events()
    session_id, _ = advance_to_identity(client, db_session)
    provider = FakeLLMProvider(
        [
            ConversationDecision(
                intent="help_request",
                response_message="I can explain the current step.",
            )
        ]
    )
    _override(provider)
    try:
        resp = client.post(
            f"/api/pin-recovery/{session_id}/conversation",
            json={"message": "help"},
        )
    finally:
        _clear()

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert_no_secrets(body)
    for trace in body["tool_traces"]:
        assert_no_secrets(trace)

    events = recent_events()
    assert events
    last = events[-1]
    assert last["session_id"] == session_id
    assert last["intent"] == "help_request"
    assert "latency_ms" in last
    assert_no_secrets(last)


def test_oversized_message_via_graph_leaves_security_unchanged(client, db_session):
    from app.config import get_settings
    from app.harness.context import context_as_dict
    from app.harness.graph import run_conversation_turn
    from app.harness.provider import FakeLLMProvider

    session_id, challenge = advance_to_identity(client, db_session)
    before = client.get(f"/api/pin-recovery/{session_id}/status").json()
    ctx = build_sanitized_context(db_session, session_id)
    turn = run_conversation_turn(
        provider=FakeLLMProvider([]),
        settings=get_settings(),
        user_message="x" * 4001,
        sanitized_context=context_as_dict(ctx),
    )
    assert turn["fallback"] is True
    after = client.get(f"/api/pin-recovery/{session_id}/status").json()
    assert after["status"] == before["status"]
    assert after["current_challenge"]["challenge_id"] == challenge["challenge_id"]
