from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StartRecoveryRequest(BaseModel):
    customer_id: str = Field(min_length=1)
    # Client-supplied success flags must be ignored by the backend.
    verified: bool | None = None
    authorized: bool | None = None
    is_verified: bool | None = None


class ChallengeDescriptor(BaseModel):
    challenge_id: str
    challenge_type: str
    question: str
    input_type: str
    format: str | None = None


class StartRecoveryResponse(BaseModel):
    session_id: str
    purpose: str
    status: str
    expires_at: datetime
    demo_otp: str | None = None


class OtpVerifyRequest(BaseModel):
    otp: str = Field(min_length=1)
    verified: bool | None = None
    authorized: bool | None = None


class OtpVerifyResponse(BaseModel):
    session_id: str
    status: str
    otp_verified: bool
    message: str


class AnswerRequest(BaseModel):
    challenge_id: str = Field(min_length=1)
    answer: Any = None
    verified: bool | None = None
    authorized: bool | None = None


class AnswerResponse(BaseModel):
    session_id: str
    outcome: str
    status: str
    message: str
    current_challenge: ChallengeDescriptor | None = None
    authorization_issued: bool = False


class SessionStatusResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str
    purpose: str
    status: str
    expires_at: datetime
    otp_verified: bool
    required_challenges: int
    completed_challenges: int
    locked_out: bool
    authorization_issued: bool
    current_challenge: ChallengeDescriptor | None = None


class AuthorizeDemoResponse(BaseModel):
    session_id: str
    authorization_token: str
    expires_at: datetime
    status: str
