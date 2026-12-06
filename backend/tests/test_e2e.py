from tests.test_helpers import advance_to_identity, correct_answer_for, start_session
from app.models import SessionChallenge


def test_happy_path_start_otp_challenges_authorize(client, db_session):
    session_id, _ = advance_to_identity(client, db_session, "cust-001")

    for _ in range(3):
        challenge = client.get(f"/api/pin-recovery/{session_id}/challenge")
        assert challenge.status_code == 200
        descriptor = challenge.json()
        assert "expected" not in descriptor
        row = db_session.get(SessionChallenge, descriptor["challenge_id"])
        assert row is not None
        result = client.post(
            f"/api/pin-recovery/{session_id}/answer",
            json={
                "challenge_id": descriptor["challenge_id"],
                "answer": correct_answer_for(db_session, row),
                "verified": True,
                "authorized": True,
            },
        )
        assert result.status_code == 200
        assert result.json()["outcome"] == "correct"

    status = client.get(f"/api/pin-recovery/{session_id}/status")
    assert status.status_code == 200
    body = status.json()
    assert body["status"] == "AUTHORIZED"
    assert body["authorization_issued"] is True
    assert body["completed_challenges"] == 3
    assert body["otp_verified"] is True

    auth = client.post(f"/api/pin-recovery/{session_id}/authorize-demo")
    assert auth.status_code == 200
    assert auth.json()["authorization_token"]
