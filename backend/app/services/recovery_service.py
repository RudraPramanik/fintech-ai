from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.config import Settings
from app.models import (
    ChallengeStatus,
    Customer,
    DemoAuthorization,
    RecoverySession,
    SessionStatus,
)
from app.services import identity_service, mock_banking, otp_service
from app.services.errors import RecoveryError
from app.services.identity_service import AnswerOutcome


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def is_customer_locked(customer: Customer) -> bool:
    return customer.locked_out_at is not None


def load_session(db: Session, session_id: str) -> RecoverySession:
    session = db.scalars(
        select(RecoverySession)
        .where(RecoverySession.id == session_id)
        .options(
            joinedload(RecoverySession.customer),
            joinedload(RecoverySession.otp),
            joinedload(RecoverySession.challenges),
            joinedload(RecoverySession.authorization),
        )
    ).unique().one_or_none()
    if session is None:
        raise RecoveryError("session_not_found", "Recovery session not found", 404)
    return session


def refresh_expiry(session: RecoverySession) -> None:
    if session.status in {SessionStatus.AUTHORIZED, SessionStatus.LOCKED_OUT}:
        return
    if _ensure_aware(session.expires_at) <= _utcnow():
        session.status = SessionStatus.EXPIRED


def require_active_session(session: RecoverySession, customer: Customer) -> None:
    refresh_expiry(session)
    if is_customer_locked(customer):
        session.status = SessionStatus.LOCKED_OUT
        raise RecoveryError("locked_out", "Customer is locked out of PIN recovery", 403)
    if session.status == SessionStatus.EXPIRED:
        raise RecoveryError("session_expired", "Recovery session has expired", 410)


def start_recovery(db: Session, customer_id: str, settings: Settings) -> dict:
    customer = mock_banking.get_customer(db, customer_id)
    if customer is None:
        raise RecoveryError("unknown_customer", "Customer not found", 404)
    if is_customer_locked(customer):
        raise RecoveryError("locked_out", "Customer is locked out of PIN recovery", 403)

    now = _utcnow()
    session = RecoverySession(
        id=f"demo-session-{uuid.uuid4().hex[:12]}",
        customer_id=customer.id,
        purpose="PIN_RESET",
        status=SessionStatus.OTP_PENDING,
        created_at=now,
        expires_at=now + timedelta(minutes=settings.session_ttl_minutes),
        otp_verified=False,
        current_challenge_index=0,
        required_challenges=settings.required_challenges,
    )
    db.add(session)
    db.flush()
    otp = otp_service.create_otp_for_session(db, session, settings)
    db.commit()

    payload = {
        "session_id": session.id,
        "purpose": session.purpose,
        "status": session.status,
        "expires_at": session.expires_at,
        "demo_otp": otp.code if settings.demo_expose_otp else None,
    }
    return payload


def verify_otp(db: Session, session_id: str, otp_code: str, settings: Settings) -> dict:
    session = load_session(db, session_id)
    customer = session.customer
    require_active_session(session, customer)

    if session.otp_verified or session.status != SessionStatus.OTP_PENDING:
        raise RecoveryError(
            "invalid_state",
            "OTP verification is not allowed in the current session state",
            409,
        )
    if session.otp is None:
        raise RecoveryError("otp_missing", "OTP record missing for session", 500)

    if otp_code.strip() != session.otp.code:
        db.commit()
        return {
            "session_id": session.id,
            "status": session.status,
            "otp_verified": False,
            "message": "Incorrect OTP",
        }

    session.otp.verified = True
    session.otp_verified = True
    session.status = SessionStatus.IDENTITY_PENDING
    identity_service.create_challenge_plan(db, session, settings)
    db.commit()

    return {
        "session_id": session.id,
        "status": session.status,
        "otp_verified": True,
        "message": "OTP verified",
    }


def get_challenge(db: Session, session_id: str) -> dict:
    session = load_session(db, session_id)
    require_active_session(session, session.customer)

    if not session.otp_verified or session.status not in {
        SessionStatus.IDENTITY_PENDING,
        SessionStatus.AUTHORIZED,
    }:
        raise RecoveryError(
            "invalid_state",
            "Identity challenges are not available before OTP verification",
            409,
        )

    challenge = identity_service.active_challenge(session)
    if challenge is None:
        raise RecoveryError("no_active_challenge", "No active identity challenge", 404)
    return identity_service.descriptor_for(challenge)


def _completed_count(session: RecoverySession) -> int:
    return sum(1 for c in session.challenges if c.status == ChallengeStatus.COMPLETED)


def _issue_authorization(db: Session, session: RecoverySession, settings: Settings) -> DemoAuthorization:
    now = _utcnow()
    auth = DemoAuthorization(
        session_id=session.id,
        token=secrets.token_urlsafe(24),
        issued_at=now,
        expires_at=now + timedelta(minutes=settings.demo_auth_ttl_minutes),
    )
    session.status = SessionStatus.AUTHORIZED
    db.add(auth)
    db.flush()
    return auth


def submit_answer(
    db: Session,
    session_id: str,
    challenge_id: str,
    answer: object,
    settings: Settings,
) -> dict:
    session = load_session(db, session_id)
    # Row-lock the customer so concurrent incorrect answers cannot under-count failures.
    customer = db.scalars(
        select(Customer).where(Customer.id == session.customer_id).with_for_update()
    ).one()
    session.customer = customer
    require_active_session(session, customer)

    if not session.otp_verified or session.status != SessionStatus.IDENTITY_PENDING:
        raise RecoveryError(
            "invalid_state",
            "Answers cannot be submitted before OTP verification",
            409,
        )

    challenge = identity_service.active_challenge(session)
    if challenge is None:
        raise RecoveryError("no_active_challenge", "No active identity challenge", 404)

    if challenge.id != challenge_id:
        raise RecoveryError(
            "stale_challenge",
            "Challenge ID is stale, unknown, or already consumed",
            409,
        )

    outcome = identity_service.classify_answer(challenge.challenge_type, answer, customer)
    message: str
    authorization_issued = False
    current: dict | None = identity_service.descriptor_for(challenge)

    if outcome == AnswerOutcome.INCOMPLETE:
        message = "Answer is incomplete; please clarify and resubmit"
    elif outcome == AnswerOutcome.INCORRECT:
        # Atomic increment under the row lock so concurrent failures cannot under-count.
        db.execute(
            update(Customer)
            .where(Customer.id == customer.id)
            .values(failed_answer_count=Customer.failed_answer_count + 1)
        )
        db.refresh(customer)
        message = "Incorrect answer"
        if customer.failed_answer_count >= settings.lockout_threshold:
            customer.locked_out_at = _utcnow()
            session.status = SessionStatus.LOCKED_OUT
            current = None
            message = "Incorrect answer; customer locked out"
    else:
        challenge.status = ChallengeStatus.COMPLETED
        session.current_challenge_index += 1
        message = "Answer accepted"
        if _completed_count(session) >= session.required_challenges:
            _issue_authorization(db, session, settings)
            authorization_issued = True
            current = None
            message = "All challenges completed; demo authorization issued"
        else:
            nxt = identity_service.active_challenge(session)
            current = identity_service.descriptor_for(nxt) if nxt else None

    db.commit()
    session = load_session(db, session_id)

    return {
        "session_id": session.id,
        "outcome": outcome.value,
        "status": session.status,
        "message": message,
        "current_challenge": current,
        "authorization_issued": authorization_issued or session.authorization is not None,
    }


def get_status(db: Session, session_id: str) -> dict:
    session = load_session(db, session_id)
    refresh_expiry(session)
    db.commit()

    locked = is_customer_locked(session.customer) or session.status == SessionStatus.LOCKED_OUT
    current = None
    if (
        session.otp_verified
        and session.status == SessionStatus.IDENTITY_PENDING
        and not locked
        and session.status != SessionStatus.EXPIRED
    ):
        challenge = identity_service.active_challenge(session)
        if challenge:
            current = identity_service.descriptor_for(challenge)

    return {
        "session_id": session.id,
        "purpose": session.purpose,
        "status": session.status,
        "expires_at": session.expires_at,
        "otp_verified": session.otp_verified,
        "required_challenges": session.required_challenges,
        "completed_challenges": _completed_count(session),
        "locked_out": locked,
        "authorization_issued": session.authorization is not None,
        "current_challenge": current,
    }


def authorize_demo(db: Session, session_id: str) -> dict:
    session = load_session(db, session_id)
    refresh_expiry(session)
    db.commit()

    if session.authorization is None:
        raise RecoveryError(
            "not_authorized",
            "Demo authorization has not been issued for this session",
            403,
        )
    return {
        "session_id": session.id,
        "authorization_token": session.authorization.token,
        "expires_at": session.authorization.expires_at,
        "status": session.status,
    }


# Test helpers (not exposed via public API)

def reset_customer_lockout(db: Session, customer_id: str) -> None:
    customer = mock_banking.get_customer(db, customer_id)
    if customer is None:
        return
    customer.failed_answer_count = 0
    customer.locked_out_at = None
    db.commit()
