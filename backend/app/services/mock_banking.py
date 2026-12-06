from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer


@dataclass(frozen=True)
class SyntheticCustomer:
    id: str
    registered_name: str
    date_of_birth: date
    last_transaction_amount: Decimal
    nid_number: str
    passport_number: str


SYNTHETIC_CUSTOMERS: tuple[SyntheticCustomer, ...] = (
    SyntheticCustomer(
        id="cust-001",
        registered_name="Rudra Himangshoo",
        date_of_birth=date(1997, 11, 25),
        last_transaction_amount=Decimal("1250.50"),
        nid_number="0123456789",
        passport_number="A1234567",
    ),
    SyntheticCustomer(
        id="cust-002",
        registered_name="Ayesha Rahman",
        date_of_birth=date(1988, 11, 2),
        last_transaction_amount=Decimal("89.00"),
        nid_number="9988776655",
        passport_number="B7654321",
    ),
    SyntheticCustomer(
        id="cust-003",
        registered_name="Karim Hasan",
        date_of_birth=date(1995, 7, 21),
        last_transaction_amount=Decimal("4500.75"),
        nid_number="0011223344",
        passport_number="C9988776",
    ),
)


def seed_customers(db: Session) -> None:
    existing_ids = set(db.scalars(select(Customer.id)).all())
    for item in SYNTHETIC_CUSTOMERS:
        if item.id in existing_ids:
            continue
        db.add(
            Customer(
                id=item.id,
                registered_name=item.registered_name,
                date_of_birth=item.date_of_birth,
                last_transaction_amount=item.last_transaction_amount,
                nid_number=item.nid_number,
                passport_number=item.passport_number,
                failed_answer_count=0,
                locked_out_at=None,
            )
        )
    db.commit()


def get_customer(db: Session, customer_id: str) -> Customer | None:
    return db.get(Customer, customer_id)


def get_expected_values(customer: Customer) -> dict[str, object]:
    """Backend-only expected answers. Never serialize into API responses."""
    return {
        "date_of_birth": customer.date_of_birth,
        "registered_name": customer.registered_name,
        "last_transaction_amount": customer.last_transaction_amount,
        "nid_number": customer.nid_number,
        "passport_number": customer.passport_number,
    }
