from __future__ import annotations

import re
import uuid
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from hashlib import sha256

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import (
    ChallengeStatus,
    ChallengeType,
    Customer,
    RecoverySession,
    SessionChallenge,
)
from app.services.mock_banking import get_expected_values


class AnswerOutcome(StrEnum):
    INCOMPLETE = "incomplete"
    INCORRECT = "incorrect"
    CORRECT = "correct"


CHALLENGE_META: dict[ChallengeType, dict[str, str | None]] = {
    ChallengeType.DATE_OF_BIRTH: {
        "question": "What is your date of birth?",
        "input_type": "date",
        "format": "DD/MM/YY",
    },
    ChallengeType.REGISTERED_NAME: {
        "question": "What is your registered full name?",
        "input_type": "text",
        "format": None,
    },
    ChallengeType.LAST_TRANSACTION_AMOUNT: {
        "question": "What was your last transaction amount?",
        "input_type": "decimal",
        "format": "0.00",
    },
    ChallengeType.NID_NUMBER: {
        "question": "What is your NID number?",
        "input_type": "numeric",
        "format": None,
    },
    ChallengeType.PASSPORT_NUMBER: {
        "question": "What is your passport number?",
        "input_type": "alphanumeric",
        "format": None,
    },
}

ALL_CHALLENGE_TYPES = list(ChallengeType)


def select_challenge_types(customer_id: str, required: int) -> list[ChallengeType]:
    required = max(1, min(required, len(ALL_CHALLENGE_TYPES)))
    digest = sha256(customer_id.encode("utf-8")).hexdigest()
    seed = int(digest[:8], 16)
    ordered = list(ALL_CHALLENGE_TYPES)
    # Deterministic Fisher-Yates using seed bits
    for i in range(len(ordered) - 1, 0, -1):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        j = seed % (i + 1)
        ordered[i], ordered[j] = ordered[j], ordered[i]
    return ordered[:required]


def create_challenge_plan(
    db: Session,
    session: RecoverySession,
    settings: Settings,
) -> list[SessionChallenge]:
    selected = select_challenge_types(session.customer_id, settings.required_challenges)
    challenges: list[SessionChallenge] = []
    for index, challenge_type in enumerate(selected):
        meta = CHALLENGE_META[challenge_type]
        challenges.append(
            SessionChallenge(
                id=f"challenge-{uuid.uuid4().hex[:12]}",
                session_id=session.id,
                challenge_type=challenge_type.value,
                sequence_index=index,
                status=ChallengeStatus.PENDING,
                question=str(meta["question"]),
                input_type=str(meta["input_type"]),
                format_hint=meta["format"],
            )
        )
    db.add_all(challenges)
    db.flush()
    return challenges


def active_challenge(session: RecoverySession) -> SessionChallenge | None:
    pending = [
        c
        for c in session.challenges
        if c.status == ChallengeStatus.PENDING
    ]
    if not pending:
        return None
    pending.sort(key=lambda c: c.sequence_index)
    current_index = session.current_challenge_index
    for challenge in pending:
        if challenge.sequence_index == current_index:
            return challenge
    return pending[0]


def descriptor_for(challenge: SessionChallenge) -> dict[str, str | None]:
    return {
        "challenge_id": challenge.id,
        "challenge_type": challenge.challenge_type,
        "question": challenge.question,
        "input_type": challenge.input_type,
        "format": challenge.format_hint,
    }


def _normalize_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).casefold()


def _parse_dob(raw: object) -> date | None | str:
    """Return date, None if incomplete, or 'invalid' if complete-but-bad."""
    if raw is None:
        return None
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw
    text = str(raw).strip()
    if not text:
        return None

    # Partial patterns: day only, day/month without year, etc.
    if re.fullmatch(r"\d{1,2}", text):
        return None
    if re.fullmatch(r"\d{1,2}/\d{1,2}", text):
        return None
    if re.fullmatch(r"\d{1,2}-\d{1,2}", text):
        return None

    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    # Looks complete-ish but unparsable → incorrect rather than incomplete
    if re.search(r"\d", text) and ("/" in text or "-" in text):
        return "invalid"
    return None


def classify_answer(
    challenge_type: str,
    raw_answer: object,
    customer: Customer,
) -> AnswerOutcome:
    expected = get_expected_values(customer)

    if challenge_type == ChallengeType.DATE_OF_BIRTH:
        parsed = _parse_dob(raw_answer)
        if parsed is None:
            return AnswerOutcome.INCOMPLETE
        if parsed == "invalid":
            return AnswerOutcome.INCORRECT
        assert isinstance(parsed, date)
        return (
            AnswerOutcome.CORRECT
            if parsed == expected["date_of_birth"]
            else AnswerOutcome.INCORRECT
        )

    if challenge_type == ChallengeType.REGISTERED_NAME:
        if raw_answer is None:
            return AnswerOutcome.INCOMPLETE
        text = str(raw_answer).strip()
        if not text:
            return AnswerOutcome.INCOMPLETE
        # Single token when expected has multiple parts → incomplete/ambiguous
        expected_name = str(expected["registered_name"])
        if " " in expected_name and " " not in text and len(text.split()) == 1:
            # Allow exact single-token match only if expected is also one token
            if _normalize_name(text) != _normalize_name(expected_name):
                return AnswerOutcome.INCOMPLETE
        return (
            AnswerOutcome.CORRECT
            if _normalize_name(text) == _normalize_name(expected_name)
            else AnswerOutcome.INCORRECT
        )

    if challenge_type == ChallengeType.LAST_TRANSACTION_AMOUNT:
        if raw_answer is None or str(raw_answer).strip() == "":
            return AnswerOutcome.INCOMPLETE
        text = str(raw_answer).strip().replace(",", "")
        if re.fullmatch(r"\d+\.", text) or text in {".", "-"}:
            return AnswerOutcome.INCOMPLETE
        if re.search(r"[A-Za-z]", text):
            return AnswerOutcome.INCOMPLETE
        try:
            amount = Decimal(text)
        except (InvalidOperation, ValueError):
            return AnswerOutcome.INCOMPLETE
        expected_amount = Decimal(expected["last_transaction_amount"]).quantize(Decimal("0.01"))
        return (
            AnswerOutcome.CORRECT
            if amount.quantize(Decimal("0.01")) == expected_amount
            else AnswerOutcome.INCORRECT
        )

    if challenge_type == ChallengeType.NID_NUMBER:
        if raw_answer is None:
            return AnswerOutcome.INCOMPLETE
        text = str(raw_answer).strip()
        if not text:
            return AnswerOutcome.INCOMPLETE
        if not text.isdigit():
            return AnswerOutcome.INCOMPLETE
        expected_nid = str(expected["nid_number"])
        if len(text) < len(expected_nid):
            return AnswerOutcome.INCOMPLETE
        return AnswerOutcome.CORRECT if text == expected_nid else AnswerOutcome.INCORRECT

    if challenge_type == ChallengeType.PASSPORT_NUMBER:
        if raw_answer is None:
            return AnswerOutcome.INCOMPLETE
        text = str(raw_answer).strip()
        if not text:
            return AnswerOutcome.INCOMPLETE
        expected_pp = str(expected["passport_number"])
        if len(text) < len(expected_pp):
            return AnswerOutcome.INCOMPLETE
        return AnswerOutcome.CORRECT if text == expected_pp else AnswerOutcome.INCORRECT

    return AnswerOutcome.INCORRECT
