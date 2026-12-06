from __future__ import annotations

from sqlalchemy.orm import Session

from app.harness.schemas import SanitizedChallenge, SanitizedSessionContext
from app.services import recovery_service


def build_sanitized_context(db: Session, session_id: str) -> SanitizedSessionContext:
    """Build model-visible context from status/challenge descriptors only.

    Must never load expected OTP or identity secrets from mock_banking.
    """
    status = recovery_service.get_status(db, session_id)
    current = status.get("current_challenge")
    challenge = None
    if current:
        challenge = SanitizedChallenge(
            challenge_id=current["challenge_id"],
            challenge_type=current["challenge_type"],
            question=current["question"],
            input_type=current["input_type"],
            format=current.get("format"),
        )
    return SanitizedSessionContext(
        session_id=status["session_id"],
        purpose=status["purpose"],
        expires_at=status["expires_at"],
        status=status["status"],
        required_challenges=status["required_challenges"],
        completed_challenges=status["completed_challenges"],
        otp_verified=status["otp_verified"],
        locked_out=status["locked_out"],
        authorization_issued=status["authorization_issued"],
        current_challenge=challenge,
    )


def context_as_dict(context: SanitizedSessionContext) -> dict:
    return context.model_dump(mode="json")
