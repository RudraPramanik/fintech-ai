from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import Settings
from app.harness.context import build_sanitized_context, context_as_dict
from app.harness.graph import run_conversation_turn
from app.harness.guardrails import assert_workflow_unchanged
from app.harness.observability import TurnMetrics, TurnTimer, record_turn
from app.harness.provider import LLMProvider
from app.harness.schemas import ConversationResponse
from app.services import recovery_service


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

    timer = TurnTimer()
    turn = run_conversation_turn(
        provider=provider,
        settings=settings,
        user_message=message,
        sanitized_context=context_as_dict(context),
    )
    latency_ms = timer.elapsed_ms()

    # Rebuild context after the turn to prove the harness did not mutate security state.
    after = build_sanitized_context(db, session_id)
    assert_workflow_unchanged(
        before_status=before_status,
        before_completed=before_completed,
        before_auth=before_auth,
        after_status=after.status,
        after_completed=after.completed_challenges,
        after_auth=after.authorization_issued,
    )

    record_turn(
        TurnMetrics(
            session_id=session_id,
            intent=turn.get("intent"),
            fallback=bool(turn.get("fallback")),
            latency_ms=latency_ms,
            provider_error=turn.get("error"),
            tool_traces=list(turn.get("tool_traces") or []),
        )
    )

    return ConversationResponse(
        assistant_message=turn["assistant_message"],
        intent=turn["intent"],
        session_context=after,
        fallback=turn["fallback"],
        tool_traces=turn["tool_traces"],
    )
