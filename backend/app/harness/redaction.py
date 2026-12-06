"""Sensitive-data redaction for traces, logs, and observability artifacts."""

from __future__ import annotations

import re
from typing import Any

REDACTED = "[REDACTED]"

# Demo fixture secrets and common secret field patterns.
_SECRET_SUBSTRINGS = (
    "0123456789",  # cust-001 NID
    "a1234567",
    "rudra himangshoo",
    "1250.50",
    "9988776655",
    "b7654321",
    "ayesha rahman",
    "0011223344",
    "c9988776",
    "karim hasan",
)

_SECRET_KEY_NAMES = frozenset(
    {
        "otp",
        "demo_otp",
        "code",
        "answer",
        "pin",
        "password",
        "nid",
        "nid_number",
        "passport",
        "passport_number",
        "date_of_birth",
        "dob",
        "registered_name",
        "last_transaction_amount",
        "authorization_token",
        "expected",
    }
)

_OTP_RE = re.compile(r"\b\d{6}\b")
_DOB_RE = re.compile(r"\b\d{2}/\d{2}/\d{2}\b")
_PASSPORT_RE = re.compile(r"\b[A-Z]\d{7}\b", re.IGNORECASE)


def redact_text(value: str) -> str:
    out = value
    lowered = out.lower()
    for secret in _SECRET_SUBSTRINGS:
        if secret in lowered:
            # Case-insensitive replace of known fixture secrets.
            pattern = re.compile(re.escape(secret), re.IGNORECASE)
            out = pattern.sub(REDACTED, out)
            lowered = out.lower()
    out = _OTP_RE.sub(REDACTED, out)
    out = _DOB_RE.sub(REDACTED, out)
    out = _PASSPORT_RE.sub(REDACTED, out)
    return out


def _is_secret_key(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    if normalized in _SECRET_KEY_NAMES:
        return True
    return any(part in normalized for part in ("otp", "pin", "passport", "nid", "secret"))


def redact_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, (int, float, bool)):
        return value
    if isinstance(value, dict):
        return redact_mapping(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    return redact_text(str(value))


def redact_mapping(payload: dict[str, Any]) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for key, value in payload.items():
        if _is_secret_key(str(key)):
            redacted[key] = REDACTED
        else:
            redacted[key] = redact_value(value)
    return redacted


def redact_tool_trace(trace: dict[str, Any]) -> dict[str, Any]:
    """Keep tool name/outcome; scrub args and nested secret-bearing fields."""
    safe: dict[str, Any] = {
        "tool": trace.get("tool"),
        "ok": trace.get("ok"),
    }
    if "error" in trace:
        safe["error"] = redact_text(str(trace["error"]))
    if "result" in trace and isinstance(trace["result"], dict):
        # Allowlisted tools return non-secret status descriptors; still scrub defensively.
        safe["result"] = redact_mapping(trace["result"])
    if "args" in trace:
        safe["args"] = REDACTED
    return safe
