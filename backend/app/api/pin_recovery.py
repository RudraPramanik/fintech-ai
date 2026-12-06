from fastapi import APIRouter, HTTPException

from app.api.deps import AppSettings, DbSession, LLM
from app.harness.schemas import ConversationRequest, ConversationResponse
from app.harness import service as conversation_service
from app.schemas.pin_recovery import (
    AnswerRequest,
    AnswerResponse,
    AuthorizeDemoResponse,
    ChallengeDescriptor,
    OtpVerifyRequest,
    OtpVerifyResponse,
    SessionStatusResponse,
    StartRecoveryRequest,
    StartRecoveryResponse,
)
from app.services.errors import RecoveryError
from app.services import recovery_service

router = APIRouter(prefix="/api/pin-recovery", tags=["pin-recovery"])


def _raise(err: RecoveryError) -> None:
    raise HTTPException(
        status_code=err.status_code,
        detail={"code": err.code, "message": err.message},
    )


@router.post("/start", response_model=StartRecoveryResponse)
def start_recovery(body: StartRecoveryRequest, db: DbSession, settings: AppSettings):
    # Intentionally ignore body.verified / authorized / is_verified
    try:
        result = recovery_service.start_recovery(db, body.customer_id, settings)
        return StartRecoveryResponse(**result)
    except RecoveryError as err:
        _raise(err)


@router.post("/{session_id}/otp/verify", response_model=OtpVerifyResponse)
def verify_otp(
    session_id: str,
    body: OtpVerifyRequest,
    db: DbSession,
    settings: AppSettings,
):
    try:
        result = recovery_service.verify_otp(db, session_id, body.otp, settings)
        return OtpVerifyResponse(**result)
    except RecoveryError as err:
        _raise(err)


@router.get("/{session_id}/challenge", response_model=ChallengeDescriptor)
def get_challenge(session_id: str, db: DbSession):
    try:
        result = recovery_service.get_challenge(db, session_id)
        return ChallengeDescriptor(**result)
    except RecoveryError as err:
        _raise(err)


@router.post("/{session_id}/answer", response_model=AnswerResponse)
def submit_answer(
    session_id: str,
    body: AnswerRequest,
    db: DbSession,
    settings: AppSettings,
):
    try:
        result = recovery_service.submit_answer(
            db,
            session_id,
            body.challenge_id,
            body.answer,
            settings,
        )
        current = result.get("current_challenge")
        return AnswerResponse(
            session_id=result["session_id"],
            outcome=result["outcome"],
            status=result["status"],
            message=result["message"],
            current_challenge=ChallengeDescriptor(**current) if current else None,
            authorization_issued=result["authorization_issued"],
        )
    except RecoveryError as err:
        _raise(err)


@router.get("/{session_id}/status", response_model=SessionStatusResponse)
def get_status(session_id: str, db: DbSession):
    try:
        result = recovery_service.get_status(db, session_id)
        current = result.get("current_challenge")
        return SessionStatusResponse(
            session_id=result["session_id"],
            purpose=result["purpose"],
            status=result["status"],
            expires_at=result["expires_at"],
            otp_verified=result["otp_verified"],
            required_challenges=result["required_challenges"],
            completed_challenges=result["completed_challenges"],
            locked_out=result["locked_out"],
            authorization_issued=result["authorization_issued"],
            current_challenge=ChallengeDescriptor(**current) if current else None,
        )
    except RecoveryError as err:
        _raise(err)


@router.post("/{session_id}/authorize-demo", response_model=AuthorizeDemoResponse)
def authorize_demo(session_id: str, db: DbSession):
    try:
        result = recovery_service.authorize_demo(db, session_id)
        return AuthorizeDemoResponse(**result)
    except RecoveryError as err:
        _raise(err)


@router.post("/{session_id}/conversation", response_model=ConversationResponse)
def conversation(
    session_id: str,
    body: ConversationRequest,
    db: DbSession,
    settings: AppSettings,
    provider: LLM,
):
    # Intentionally ignore body.verified / authorized / is_verified
    try:
        return conversation_service.handle_conversation(
            db,
            session_id,
            body.message,
            settings,
            provider,
        )
    except RecoveryError as err:
        _raise(err)
