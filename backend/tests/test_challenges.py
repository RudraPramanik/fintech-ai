from sqlalchemy import select

import pytest

from app.models import Customer, SessionChallenge
from app.services.identity_service import AnswerOutcome, classify_answer
from app.services.mock_banking import SYNTHETIC_CUSTOMERS
from tests.test_helpers import (
    advance_to_identity,
    correct_answer_for,
    start_session,
)


@pytest.fixture
def customer(db_session) -> Customer:
    return db_session.get(Customer, "cust-001")


def _wrong_complete_answer(challenge_type: str) -> object:
    return {
        "date_of_birth": "01/01/90",
        "registered_name": "Someone Else",
        "last_transaction_amount": "1.00",
        "nid_number": "9999999999",
        "passport_number": "Z0000000",
    }[challenge_type]


def test_classify_all_challenge_types_correct(customer):
    raw = SYNTHETIC_CUSTOMERS[0]
    assert (
        classify_answer("date_of_birth", raw.date_of_birth.strftime("%d/%m/%y"), customer)
        == AnswerOutcome.CORRECT
    )
    assert classify_answer("registered_name", raw.registered_name, customer) == AnswerOutcome.CORRECT
    assert (
        classify_answer("last_transaction_amount", f"{raw.last_transaction_amount:.2f}", customer)
        == AnswerOutcome.CORRECT
    )
    assert classify_answer("nid_number", raw.nid_number, customer) == AnswerOutcome.CORRECT
    assert (
        classify_answer("passport_number", raw.passport_number, customer) == AnswerOutcome.CORRECT
    )


def test_incomplete_dob_and_empty_answer(customer):
    assert classify_answer("date_of_birth", "15/03", customer) == AnswerOutcome.INCOMPLETE
    assert classify_answer("date_of_birth", "", customer) == AnswerOutcome.INCOMPLETE
    assert classify_answer("registered_name", "", customer) == AnswerOutcome.INCOMPLETE
    assert classify_answer("nid_number", "0123", customer) == AnswerOutcome.INCOMPLETE


def test_incorrect_complete_answers(customer):
    assert classify_answer("date_of_birth", "01/01/90", customer) == AnswerOutcome.INCORRECT
    assert classify_answer("registered_name", "Someone Else", customer) == AnswerOutcome.INCORRECT
    assert classify_answer("last_transaction_amount", "1.00", customer) == AnswerOutcome.INCORRECT
    assert classify_answer("nid_number", "9999999999", customer) == AnswerOutcome.INCORRECT
    assert classify_answer("passport_number", "Z0000000", customer) == AnswerOutcome.INCORRECT


def test_partial_dob_or_empty_does_not_fail_counter(client, db_session):
    session_id, challenge = advance_to_identity(client, db_session)
    answer = "15/03" if challenge["challenge_type"] == "date_of_birth" else ""
    response = client.post(
        f"/api/pin-recovery/{session_id}/answer",
        json={"challenge_id": challenge["challenge_id"], "answer": answer},
    )
    assert response.status_code == 200
    assert response.json()["outcome"] == "incomplete"

    customer = db_session.get(Customer, "cust-001")
    db_session.refresh(customer)
    assert customer.failed_answer_count == 0


def test_correct_and_incorrect_answer_paths(client, db_session):
    session_id, challenge = advance_to_identity(client, db_session)
    challenge_row = db_session.get(SessionChallenge, challenge["challenge_id"])
    assert challenge_row is not None

    wrong = client.post(
        f"/api/pin-recovery/{session_id}/answer",
        json={
            "challenge_id": challenge["challenge_id"],
            "answer": _wrong_complete_answer(challenge["challenge_type"]),
        },
    )
    assert wrong.status_code == 200
    assert wrong.json()["outcome"] == "incorrect"

    current = client.get(f"/api/pin-recovery/{session_id}/challenge")
    assert current.status_code == 200
    assert current.json()["challenge_id"] == challenge["challenge_id"]

    answer = correct_answer_for(db_session, challenge_row)
    ok = client.post(
        f"/api/pin-recovery/{session_id}/answer",
        json={"challenge_id": challenge["challenge_id"], "answer": answer},
    )
    assert ok.status_code == 200
    assert ok.json()["outcome"] == "correct"


def test_stale_challenge_id_rejected(client, db_session):
    session_id, challenge = advance_to_identity(client, db_session)
    response = client.post(
        f"/api/pin-recovery/{session_id}/answer",
        json={"challenge_id": "challenge-does-not-exist", "answer": "x"},
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "stale_challenge"


def test_answer_before_otp_rejected(client):
    started = start_session(client)
    session_id = started.json()["session_id"]
    response = client.post(
        f"/api/pin-recovery/{session_id}/answer",
        json={"challenge_id": "challenge-x", "answer": "x"},
    )
    assert response.status_code == 409


def test_challenge_plan_persisted_once(client, db_session):
    session_id, _ = advance_to_identity(client, db_session)
    first = client.get(f"/api/pin-recovery/{session_id}/challenge").json()
    second = client.get(f"/api/pin-recovery/{session_id}/challenge").json()
    assert first["challenge_id"] == second["challenge_id"]
    rows = db_session.scalars(
        select(SessionChallenge).where(SessionChallenge.session_id == session_id)
    ).all()
    assert len(rows) == 3
