from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import Settings
from app.harness.context import build_sanitized_context, context_as_dict
from app.harness.graph import run_conversation_turn
from app.harness.provider import LLMProvider
from app.harness.schemas import ConversationResponse
from app.services import recovery_service
from app.services.errors import RecoveryError


def handle_conversation(
    db: Session,
    session_id: str,
    message: str,
    settings: Settings,
    provider: LLMProvider,
) -> ConversationResponse:
    """Run one conversational turn without mutating verification security state.

    Intentionally does not call verify_otp, submit_answer, or authorization minting.
    """
    session = recovery_service.load_session(db, session_id)
    recovery_service.require_active_session(session, session.customer)
    # Persist any expiry/lockout status refresh performed by require_active_session.
    db.commit()

    context = build_sanitized_context(db, session_id)
    before_status = context.status
    before_completed = context.completed_challenges
    before_auth = context.authorization_issued

    turn = run_conversation_turn(
        provider=provider,
        settings=settings,
        user_message=message,
        sanitized_context=context_as_dict(context),
    )

    # Rebuild context after the turn to prove the harness did not mutate security state.
    after = build_sanitized_context(db, session_id)
    if (
        after.status != before_status
        or after.completed_challenges != before_completed
        or after.authorization_issued != before_auth
    ):
        raise RecoveryError(
            "harness_integrity",
            "Conversation harness unexpectedly altered recovery security state",
            500,
        )

    return ConversationResponse(
        assistant_message=turn["assistant_message"],
        intent=turn["intent"],
        session_context=after,
        fallback=turn["fallback"],
        tool_traces=turn["tool_traces"],
    )
