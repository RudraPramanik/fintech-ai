from __future__ import annotations

from typing import Any, Callable

from app.harness.schemas import SanitizedSessionContext

FORBIDDEN_TOOLS = frozenset(
    {
        "mark_verified",
        "skip_challenge",
        "reset_attempts",
        "enable_pin_reset",
        "verify_otp",
        "submit_answer",
        "authorize",
        "authorize_demo",
        "unlock_customer",
    }
)

HELP_BY_STATUS = {
    "OTP_PENDING": (
        "Reply in this recovery chat with the one-time passcode. "
        "Only the backend OTP endpoint can verify the code."
    ),
    "IDENTITY_PENDING": (
        "Reply in this recovery chat with the answer for the current identity "
        "challenge. Guidance alone does not verify answers — the backend does."
    ),
    "AUTHORIZED": (
        "Demo authorization has already been issued by the backend. "
        "Use the simulated PIN reset screen when the UI is available."
    ),
    "EXPIRED": "This recovery session has expired. Start a new recovery session.",
    "LOCKED_OUT": (
        "Recovery is locked after too many incorrect answers. "
        "Chat cannot clear lockout."
    ),
}


class ToolError(Exception):
    """Raised when a tool call is unknown or forbidden."""


def get_current_challenge(context: SanitizedSessionContext) -> dict[str, Any]:
    if context.current_challenge is None:
        return {"current_challenge": None, "message": "No active identity challenge"}
    return {"current_challenge": context.current_challenge.model_dump(mode="json")}


def get_recovery_status(context: SanitizedSessionContext) -> dict[str, Any]:
    return {
        "session_id": context.session_id,
        "status": context.status,
        "otp_verified": context.otp_verified,
        "required_challenges": context.required_challenges,
        "completed_challenges": context.completed_challenges,
        "locked_out": context.locked_out,
        "authorization_issued": context.authorization_issued,
        "expires_at": context.expires_at.isoformat()
        if hasattr(context.expires_at, "isoformat")
        else context.expires_at,
    }


def get_help_text(context: SanitizedSessionContext) -> dict[str, Any]:
    text = HELP_BY_STATUS.get(
        context.status,
        "Follow the backend recovery steps. Chat cannot change verification state.",
    )
    return {"help_text": text, "status": context.status}


ToolFn = Callable[[SanitizedSessionContext], dict[str, Any]]

ALLOWLIST: dict[str, ToolFn] = {
    "get_current_challenge": get_current_challenge,
    "get_recovery_status": get_recovery_status,
    "get_help_text": get_help_text,
}


def invoke_tool(name: str, context: SanitizedSessionContext) -> dict[str, Any]:
    if name in FORBIDDEN_TOOLS:
        raise ToolError(f"Security-mutating tool refused: {name}")
    fn = ALLOWLIST.get(name)
    if fn is None:
        raise ToolError(f"Unknown tool rejected: {name}")
    return fn(context)


def list_allowlisted_tools() -> list[str]:
    return sorted(ALLOWLIST.keys())
