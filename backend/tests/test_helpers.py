from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, OtpChallenge, RecoverySession, SessionChallenge
from app.services.identity_service import classify_answer
from app.services.mock_banking import get_expected_values


def start_session(client, customer_id: str = "cust-001", **extra):
    payload = {"customer_id": customer_id, **extra}
    return client.post("/api/pin-recovery/start", json=payload)


def verify_otp(client, session_id: str, otp: str, **extra):
    return client.post(
        f"/api/pin-recovery/{session_id}/otp/verify",
        json={"otp": otp, **extra},
    )


def get_otp_from_db(db: Session, session_id: str) -> str:
    otp = db.scalars(
        select(OtpChallenge).where(OtpChallenge.session_id == session_id)
    ).one()
    return otp.code


def correct_answer_for(db: Session, challenge: SessionChallenge) -> object:
    session = db.get(RecoverySession, challenge.session_id)
    assert session is not None
    customer = db.get(Customer, session.customer_id)
    assert customer is not None
    expected = get_expected_values(customer)
    ctype = challenge.challenge_type
    if ctype == "date_of_birth":
        dob: date = expected["date_of_birth"]  # type: ignore[assignment]
        return dob.strftime("%d/%m/%y")
    if ctype == "registered_name":
        return expected["registered_name"]
    if ctype == "last_transaction_amount":
        amount: Decimal = expected["last_transaction_amount"]  # type: ignore[assignment]
        return f"{amount:.2f}"
    if ctype == "nid_number":
        return expected["nid_number"]
    if ctype == "passport_number":
        return expected["passport_number"]
    raise AssertionError(f"unknown challenge type {ctype}")


def advance_to_identity(client, db: Session, customer_id: str = "cust-001"):
    started = start_session(client, customer_id)
    assert started.status_code == 200, started.text
    session_id = started.json()["session_id"]
    otp = started.json().get("demo_otp") or get_otp_from_db(db, session_id)
    verified = verify_otp(client, session_id, otp)
    assert verified.status_code == 200, verified.text
    assert verified.json()["otp_verified"] is True
    challenge = client.get(f"/api/pin-recovery/{session_id}/challenge")
    assert challenge.status_code == 200, challenge.text
    return session_id, challenge.json()


def assert_no_secrets(payload: dict) -> None:
    blob = str(payload).lower()
    forbidden = ["0123456789", "a1234567", "rudra himangshoo", "1250.50"]
    # Expected secrets for cust-001 must not leak in sanitized payloads.
    for item in forbidden:
        assert item not in blob
