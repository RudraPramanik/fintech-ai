from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.harness.graph import parse_decision
from app.harness.provider import (
    FakeLLMProvider,
    MalformedOutputError,
    ProviderError,
    create_provider,
)
from app.harness.schemas import ConversationDecision


def test_valid_structured_decision_accepted():
    decision = parse_decision(
        {
            "intent": "help_request",
            "response_message": "Here is how recovery works.",
        }
    )
    assert decision.intent == "help_request"


def test_malformed_structured_output_rejected():
    with pytest.raises(ValidationError):
        parse_decision({"intent": "not_a_real_intent", "response_message": "x"})


def test_fake_provider_scripted_queue():
    provider = FakeLLMProvider(
        [
            ConversationDecision(
                intent="irrelevant",
                response_message="Not related to PIN recovery.",
            )
        ]
    )
    decision = provider.classify(
        user_message="tell me a joke",
        sanitized_context={"status": "OTP_PENDING"},
        system_prompt="test",
    )
    assert decision.intent == "irrelevant"
    assert len(provider.calls) == 1


def test_fake_provider_timeout_style_failure():
    provider = FakeLLMProvider(fail_with=ProviderError("timeout"))
    with pytest.raises(ProviderError):
        provider.classify(
            user_message="help",
            sanitized_context={},
            system_prompt="test",
        )


def test_create_provider_fake_by_default():
    settings = Settings(llm_provider="fake")
    provider = create_provider(settings)
    assert isinstance(provider, FakeLLMProvider)


def test_openai_provider_requires_api_key():
    settings = Settings(llm_provider="openai", llm_api_key=None)
    with pytest.raises(ValueError, match="LLM_API_KEY"):
        create_provider(settings)
