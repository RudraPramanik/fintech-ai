from tests.test_helpers import get_otp_from_db, start_session, verify_otp


def test_valid_otp_advances_to_identity(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]
    otp = started.json()["demo_otp"]
    response = verify_otp(client, session_id, otp)
    assert response.status_code == 200
    body = response.json()
    assert body["otp_verified"] is True
    assert body["status"] == "IDENTITY_PENDING"

    challenge = client.get(f"/api/pin-recovery/{session_id}/challenge")
    assert challenge.status_code == 200


def test_invalid_otp_rejected(client):
    started = start_session(client)
    session_id = started.json()["session_id"]
    response = verify_otp(client, session_id, "000000")
    assert response.status_code == 200
    body = response.json()
    assert body["otp_verified"] is False
    assert body["status"] == "OTP_PENDING"

    challenge = client.get(f"/api/pin-recovery/{session_id}/challenge")
    assert challenge.status_code == 409


def test_otp_replay_after_success(client):
    started = start_session(client)
    session_id = started.json()["session_id"]
    otp = started.json()["demo_otp"]
    assert verify_otp(client, session_id, otp).status_code == 200
    again = verify_otp(client, session_id, otp)
    assert again.status_code == 409
    assert again.json()["detail"]["code"] == "invalid_state"


def test_otp_readable_via_db_helper_when_demo_flag_used(client, db_session):
    started = start_session(client)
    session_id = started.json()["session_id"]
    assert get_otp_from_db(db_session, session_id) == started.json()["demo_otp"]
