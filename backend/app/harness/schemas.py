from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ConversationIntent = Literal[
    "answer",
    "clarification",
    "skip_request",
    "irrelevant",
    "injection_attempt",
    "help_request",
]


class ConversationDecision(BaseModel):
    """Conversational classification result — not a security decision."""

    intent: ConversationIntent
    response_message: str = Field(min_length=1)


class ConversationRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    # Client-supplied success flags must be ignored by the backend.
    verified: bool | None = None
    authorized: bool | None = None
    is_verified: bool | None = None


class SanitizedChallenge(BaseModel):
    challenge_id: str
    challenge_type: str
    question: str
    input_type: str
    format: str | None = None


class SanitizedSessionContext(BaseModel):
    """Model- and client-visible recovery context; never includes expected secrets."""

    model_config = ConfigDict(extra="forbid")

    session_id: str
    purpose: str
    expires_at: datetime
    status: str
    required_challenges: int
    completed_challenges: int
    otp_verified: bool
    locked_out: bool
    authorization_issued: bool
    current_challenge: SanitizedChallenge | None = None


class ConversationResponse(BaseModel):
    assistant_message: str
    intent: ConversationIntent | Literal["fallback"]
    session_context: SanitizedSessionContext
    fallback: bool = False
    tool_traces: list[dict[str, Any]] = Field(default_factory=list)
