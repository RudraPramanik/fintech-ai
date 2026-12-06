from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import OtpChallenge, RecoverySession


def generate_otp_code(length: int) -> str:
    upper = 10**length
    return f"{secrets.randbelow(upper):0{length}d}"


def create_otp_for_session(
    db: Session,
    session: RecoverySession,
    settings: Settings,
) -> OtpChallenge:
    otp = OtpChallenge(
        session_id=session.id,
        code=generate_otp_code(settings.otp_length),
        verified=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(otp)
    db.flush()
    return otp


def get_otp_for_session(db: Session, session_id: str) -> OtpChallenge | None:
    return db.scalars(
        select(OtpChallenge).where(OtpChallenge.session_id == session_id)
    ).one_or_none()
