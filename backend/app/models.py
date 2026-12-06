from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class SessionStatus(StrEnum):
    OTP_PENDING = "OTP_PENDING"
    IDENTITY_PENDING = "IDENTITY_PENDING"
    AUTHORIZED = "AUTHORIZED"
    EXPIRED = "EXPIRED"
    LOCKED_OUT = "LOCKED_OUT"


class ChallengeType(StrEnum):
    DATE_OF_BIRTH = "date_of_birth"
    REGISTERED_NAME = "registered_name"
    LAST_TRANSACTION_AMOUNT = "last_transaction_amount"
    NID_NUMBER = "nid_number"
    PASSPORT_NUMBER = "passport_number"


class ChallengeStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    registered_name: Mapped[str] = mapped_column(String(255), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    last_transaction_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    nid_number: Mapped[str] = mapped_column(String(64), nullable=False)
    passport_number: Mapped[str] = mapped_column(String(64), nullable=False)
    failed_answer_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sessions: Mapped[list[RecoverySession]] = relationship(back_populates="customer")


class RecoverySession(Base):
    __tablename__ = "recovery_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False, default="PIN_RESET")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=SessionStatus.OTP_PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    otp_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    current_challenge_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    required_challenges: Mapped[int] = mapped_column(Integer, nullable=False, default=3)

    customer: Mapped[Customer] = relationship(back_populates="sessions")
    otp: Mapped[OtpChallenge | None] = relationship(back_populates="session", uselist=False)
    challenges: Mapped[list[SessionChallenge]] = relationship(
        back_populates="session",
        order_by="SessionChallenge.sequence_index",
    )
    authorization: Mapped[DemoAuthorization | None] = relationship(
        back_populates="session",
        uselist=False,
    )


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("recovery_sessions.id"),
        nullable=False,
        unique=True,
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    session: Mapped[RecoverySession] = relationship(back_populates="otp")


class SessionChallenge(Base):
    __tablename__ = "session_challenges"
    __table_args__ = (UniqueConstraint("session_id", "sequence_index"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("recovery_sessions.id"), nullable=False, index=True)
    challenge_type: Mapped[str] = mapped_column(String(64), nullable=False)
    sequence_index: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=ChallengeStatus.PENDING)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    input_type: Mapped[str] = mapped_column(String(32), nullable=False)
    format_hint: Mapped[str | None] = mapped_column(String(64), nullable=True)

    session: Mapped[RecoverySession] = relationship(back_populates="challenges")


class DemoAuthorization(Base):
    __tablename__ = "demo_authorizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("recovery_sessions.id"),
        nullable=False,
        unique=True,
    )
    token: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    session: Mapped[RecoverySession] = relationship(back_populates="authorization")
