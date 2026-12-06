from tests.test_helpers import (
    advance_to_identity,
    correct_answer_for,
    start_session,
)
from app.models import Customer, SessionChallenge


def _wrong_complete_answer(challenge_type: str) -> object:
    return {
        "date_of_birth": "01/01/90",
        "registered_name": "Someone Else",
        "last_transaction_amount": "1.00",
        "nid_number": "9999999999",
        "passport_number": "Z0000000",
    }[challenge_type]


def test_three_failures_lock_customer_across_sessions(client, db_session):
    session_id, challenge = advance_to_identity(client, db_session, "cust-002")
    for _ in range(3):
        response = client.post(
            f"/api/pin-recovery/{session_id}/answer",
            json={
                "challenge_id": challenge["challenge_id"],
                "answer": _wrong_complete_answer(challenge["challenge_type"]),
            },
        )
        assert response.status_code == 200

    customer = db_session.get(Customer, "cust-002")
    db_session.refresh(customer)
    assert customer.locked_out_at is not None
    assert customer.failed_answer_count >= 3

    restart = start_session(client, "cust-002")
    assert restart.status_code == 403
    assert restart.json()["detail"]["code"] == "locked_out"


def test_early_authorize_demo_rejected(client, db_session):
    started = start_session(client, "cust-001")
    session_id = started.json()["session_id"]
    response = client.post(f"/api/pin-recovery/{session_id}/authorize-demo")
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "not_authorized"


def test_incomplete_answers_do_not_lock(client, db_session, unlock_customer):
    unlock_customer("cust-001")
    session_id, challenge = advance_to_identity(client, db_session, "cust-001")
    for _ in range(5):
        response = client.post(
            f"/api/pin-recovery/{session_id}/answer",
            json={"challenge_id": challenge["challenge_id"], "answer": ""},
        )
        assert response.json()["outcome"] == "incomplete"

    customer = db_session.get(Customer, "cust-001")
    db_session.refresh(customer)
    assert customer.failed_answer_count == 0
    assert customer.locked_out_at is None


def test_authorize_demo_idempotent_after_success(client, db_session):
    session_id, challenge = advance_to_identity(client, db_session, "cust-003")
    # Complete all required challenges
    for _ in range(3):
        current = client.get(f"/api/pin-recovery/{session_id}/challenge")
        assert current.status_code == 200
        descriptor = current.json()
        row = db_session.get(SessionChallenge, descriptor["challenge_id"])
        assert row is not None
        answer = correct_answer_for(db_session, row)
        result = client.post(
            f"/api/pin-recovery/{session_id}/answer",
            json={"challenge_id": descriptor["challenge_id"], "answer": answer},
        )
        assert result.status_code == 200
        assert result.json()["outcome"] == "correct"

    first = client.post(f"/api/pin-recovery/{session_id}/authorize-demo")
    second = client.post(f"/api/pin-recovery/{session_id}/authorize-demo")
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["authorization_token"] == second.json()["authorization_token"]
