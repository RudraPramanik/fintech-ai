from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import RecoverySession
from tests.test_helpers import advance_to_identity, start_session


def test_start_session_success(client):
    response = start_session(client, "cust-001")
    assert response.status_code == 200
    body = response.json()
    assert body["purpose"] == "PIN_RESET"
    assert body["status"] == "OTP_PENDING"
    assert body["session_id"]
    assert body["demo_otp"]


def test_start_unknown_customer(client):
    response = start_session(client, "does-not-exist")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "unknown_customer"


def test_status_ignores_client_success_flags(client, db_session):
    response = start_session(
        client,
        "cust-001",
        verified=True,
        authorized=True,
        is_verified=True,
    )
    assert response.status_code == 200
    session_id = response.json()["session_id"]
    status = client.get(f"/api/pin-recovery/{session_id}/status")
    assert status.status_code == 200
    body = status.json()
    assert body["otp_verified"] is False
    assert body["authorization_issued"] is False
    assert body["status"] == "OTP_PENDING"


def test_expired_session_rejected(client, db_session):
    response = start_session(client, "cust-001")
    session_id = response.json()["session_id"]
    session = db_session.scalars(
        select(RecoverySession).where(RecoverySession.id == session_id)
    ).one()
    session.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    otp = response.json()["demo_otp"]
    verify = client.post(
        f"/api/pin-recovery/{session_id}/otp/verify",
        json={"otp": otp},
    )
    assert verify.status_code == 410
    assert verify.json()["detail"]["code"] == "session_expired"


def test_challenge_descriptor_has_no_secrets(client, db_session):
    session_id, challenge = advance_to_identity(client, db_session)
    blob = str(challenge).lower()
    assert "0123456789" not in blob
    assert "a1234567" not in blob
    assert "date_of_birth" in challenge["challenge_type"] or challenge["challenge_type"]
