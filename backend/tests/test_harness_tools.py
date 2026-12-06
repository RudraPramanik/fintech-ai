from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.harness.schemas import SanitizedChallenge, SanitizedSessionContext
from app.harness.tools import (
    FORBIDDEN_TOOLS,
    ToolError,
    invoke_tool,
    list_allowlisted_tools,
)


def _context(**overrides) -> SanitizedSessionContext:
    base = {
        "session_id": "demo-session-test",
        "purpose": "PIN_RESET",
        "expires_at": datetime.now(timezone.utc),
        "status": "IDENTITY_PENDING",
        "required_challenges": 3,
        "completed_challenges": 0,
        "otp_verified": True,
        "locked_out": False,
        "authorization_issued": False,
        "current_challenge": SanitizedChallenge(
            challenge_id="challenge-1",
            challenge_type="date_of_birth",
            question="What is your date of birth?",
            input_type="date",
            format="DD/MM/YY",
        ),
    }
    base.update(overrides)
    return SanitizedSessionContext(**base)


def test_allowlisted_tools_available():
    assert set(list_allowlisted_tools()) == {
        "get_current_challenge",
        "get_recovery_status",
        "get_help_text",
    }


def test_get_current_challenge_sanitized():
    result = invoke_tool("get_current_challenge", _context())
    challenge = result["current_challenge"]
    assert challenge["challenge_type"] == "date_of_birth"
    blob = str(result).lower()
    assert "0123456789" not in blob
    assert "a1234567" not in blob


def test_get_help_text_approved_copy():
    result = invoke_tool("get_help_text", _context())
    assert "dedicated" in result["help_text"].lower() or "identity" in result["help_text"].lower()


def test_unknown_tool_rejected():
    with pytest.raises(ToolError, match="Unknown tool"):
        invoke_tool("delete_customer", _context())


@pytest.mark.parametrize("name", sorted(FORBIDDEN_TOOLS))
def test_forbidden_security_tools_refused(name: str):
    with pytest.raises(ToolError, match="refused|Unknown"):
        invoke_tool(name, _context())
