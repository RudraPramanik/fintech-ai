from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.harness.provider import LLMProvider, create_provider

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def get_llm_provider(settings: AppSettings) -> LLMProvider:
    return create_provider(settings)


LLM = Annotated[LLMProvider, Depends(get_llm_provider)]
