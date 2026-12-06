from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/pin_reset_harness"
    )
    test_database_url: str | None = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/pin_reset_harness_test"
    )
    session_ttl_minutes: int = 30
    otp_length: int = 6
    required_challenges: int = 3
    lockout_threshold: int = 3
    demo_expose_otp: bool = True
    demo_auth_ttl_minutes: int = 15

    # Conversational harness (Milestone 2). Default provider is fake for safe local/CI use.
    llm_provider: str = "fake"
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 15.0
    llm_max_retries: int = 2
    llm_fallback_message: str = (
        "I'm having trouble reaching the assistant right now. "
        "Your recovery session is unchanged — please continue using the "
        "dedicated OTP or identity verification fields, or try again shortly."
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
