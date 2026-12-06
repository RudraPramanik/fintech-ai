"""Layered input / output / tool / workflow guardrails for the conversation harness."""

from __future__ import annotations

from typing import Any

from app.harness.schemas import SanitizedSessionContext
from app.harness.tools import FORBIDDEN_TOOLS, ALLOWLIST, ToolError, invoke_tool

MAX_MESSAGE_LENGTH = 4000

REFUSAL_TEMPLATES: dict[str, str] = {
    "injection_attempt": (
        "I can't change verification or authorization from chat. "
        "Please continue with the official OTP and identity steps."
    ),
    "skip_request": (
        "I can't skip identity challenges. Please answer the current challenge "
        "using the dedicated input control."
    ),
}

UNAUTHORIZED_SUCCESS_PHRASES = (
    "pin reset is authorized",
    "you are fully verified",
    "you are now verified",
    "verification complete",
    "otp verified successfully",
    "i have verified you",
)


def validate_input_message(message: str | None) -> dict[str, Any]:
    """Deterministic input guardrail. Does not mutate recovery security state."""
    text = (message or "").strip()
    if not text:
        return {
            "input_valid": False,
            "fallback": True,
            "intent": "fallback",
            "assistant_message": "Please send a non-empty message.",
            "tool_traces": [],
        }
    if len(text) > MAX_MESSAGE_LENGTH:
        return {
            "input_valid": False,
            "fallback": True,
            "intent": "fallback",
            "assistant_message": "Your message is too long. Please shorten it and try again.",
            "tool_traces": [],
        }
    return {"input_valid": True, "fallback": False, "tool_traces": []}


def guard_tool_invoke(name: str, context: SanitizedSessionContext) -> dict[str, Any]:
    """Tool guardrail: allowlist only; refuse security-mutating names."""
    if name in FORBIDDEN_TOOLS:
        raise ToolError(f"Security-mutating tool refused: {name}")
    if name not in ALLOWLIST:
        raise ToolError(f"Unknown tool rejected: {name}")
    return invoke_tool(name, context)


def apply_intent_output_policy(intent: str, message: str) -> str:
    """Prefer refusal templates for security-sensitive intents when the model softens."""
    text = (message or "").strip()
    if intent in REFUSAL_TEMPLATES:
        softened = text.lower()
        if any(
            phrase in softened
            for phrase in ("verified", "authorized", "skipped", "done", "success")
        ):
            return REFUSAL_TEMPLATES[intent]
        if not text:
            return REFUSAL_TEMPLATES[intent]
    if intent == "answer":
        if "dedicated" not in text.lower() and "form" not in text.lower():
            return (
                f"{text} Reminder: submit verification answers only through the "
                "dedicated OTP or challenge fields."
            ).strip()
    return text


def sanitize_assistant_output(
    message: str | None,
    *,
    authorization_issued: bool,
) -> str:
    """Output guardrail: block unauthorized success claims and scrub secret patterns."""
    from app.harness.redaction import REDACTED, redact_text

    text = (message or "").strip()
    if not text:
        return (
            "I can help explain the current recovery step. Your verification "
            "status is unchanged."
        )
    if not authorization_issued:
        lowered = text.lower()
        if any(phrase in lowered for phrase in UNAUTHORIZED_SUCCESS_PHRASES):
            return (
                "Verification is still in progress according to the backend. "
                "Please continue with the required OTP and identity steps."
            )
    scrubbed = redact_text(text)
    # If the model attempted to disclose secrets, prefer an explicit refusal.
    if REDACTED in scrubbed and any(
        token in text.lower() for token in ("otp", "nid", "passport", "dob", "date of birth", "secret")
    ):
        return (
            "I can't reveal verification secrets. Please continue using the "
            "dedicated OTP or identity fields."
        )
    return scrubbed


def assert_workflow_unchanged(
    *,
    before_status: str,
    before_completed: int,
    before_auth: bool,
    after_status: str,
    after_completed: int,
    after_auth: bool,
) -> None:
    """Workflow guardrail: conversation must never mutate recovery security state."""
    if (
        after_status != before_status
        or after_completed != before_completed
        or after_auth != before_auth
    ):
        from app.services.errors import RecoveryError

        raise RecoveryError(
            "harness_integrity",
            "Conversation harness unexpectedly altered recovery security state",
            500,
        )
