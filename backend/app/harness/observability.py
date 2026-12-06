"""Lightweight turn observability with redaction. Langfuse remains optional/opt-in."""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from app.harness.redaction import redact_mapping, redact_tool_trace

_LOCK = threading.Lock()
_EVENTS: deque[dict[str, Any]] = deque(maxlen=500)


@dataclass
class TurnMetrics:
    session_id: str | None
    intent: str | None
    fallback: bool
    latency_ms: float
    provider_error: str | None = None
    tool_traces: list[dict[str, Any]] = field(default_factory=list)

    def as_redacted_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "intent": self.intent,
            "fallback": self.fallback,
            "latency_ms": round(self.latency_ms, 2),
            "provider_error": self.provider_error,
            "tool_traces": [redact_tool_trace(t) for t in self.tool_traces],
        }


class TurnTimer:
    def __init__(self) -> None:
        self._start = time.perf_counter()

    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self._start) * 1000.0


def langfuse_enabled() -> bool:
    """Opt-in only; Milestone 4 does not require Langfuse."""
    return os.getenv("LANGFUSE_ENABLED", "").lower() in {"1", "true", "yes"}


def record_turn(metrics: TurnMetrics) -> dict[str, Any]:
    payload = metrics.as_redacted_dict()
    with _LOCK:
        _EVENTS.append(payload)
    # Optional future hook — never send secrets even if enabled.
    if langfuse_enabled():
        # Placeholder: no hard dependency; operators can wire an exporter later.
        pass
    return payload


def recent_events(limit: int = 50) -> list[dict[str, Any]]:
    with _LOCK:
        items = list(_EVENTS)
    return items[-limit:]


def clear_events() -> None:
    with _LOCK:
        _EVENTS.clear()


def summarize_events(events: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    data = events if events is not None else recent_events(500)
    if not data:
        return {
            "turn_count": 0,
            "fallback_count": 0,
            "avg_latency_ms": 0.0,
            "provider_error_count": 0,
        }
    latencies = [float(e.get("latency_ms") or 0.0) for e in data]
    return {
        "turn_count": len(data),
        "fallback_count": sum(1 for e in data if e.get("fallback")),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
        "provider_error_count": sum(1 for e in data if e.get("provider_error")),
    }


def safe_log_payload(payload: dict[str, Any]) -> dict[str, Any]:
    return redact_mapping(payload)
