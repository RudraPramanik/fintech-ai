from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.harness.graph import parse_decision
from app.harness.provider import (
    ChainingLLMProvider,
    FakeLLMProvider,
    MalformedOutputError,
    ProviderError,
    create_provider,
    parse_model_ref,
    resolve_attempt_specs,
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


def test_parse_model_ref_prefixes():
    assert parse_model_ref("nvidia_nim/nvidia/nemotron-3-super-120b-a12b") == (
        "nvidia_nim",
        "nvidia/nemotron-3-super-120b-a12b",
    )
    assert parse_model_ref("gemini/gemini-2.5-flash") == ("gemini", "gemini-2.5-flash")
    assert parse_model_ref("gpt-4o-mini") == (None, "gpt-4o-mini")


def test_resolve_attempt_specs_primary_and_distinct_fallback():
    settings = Settings(
        llm_provider="nvidia_nim",
        llm_model="nvidia_nim/nvidia/nemotron-3-super-120b-a12b",
        llm_model_fallbacks="gemini/gemini-2.5-flash",
    )
    specs = resolve_attempt_specs(settings)
    assert specs == [
        ("nvidia_nim", "nvidia/nemotron-3-super-120b-a12b"),
        ("gemini", "gemini-2.5-flash"),
    ]


def test_chaining_provider_falls_back_on_provider_error():
    primary = FakeLLMProvider(
        fail_with=ProviderError("primary down"),
        name="primary",
    )
    fallback = FakeLLMProvider(
        [
            ConversationDecision(
                intent="help_request",
                response_message="Fallback help.",
            )
        ],
        name="fallback",
    )
    chain = ChainingLLMProvider([primary, fallback])
    decision = chain.classify(
        user_message="help",
        sanitized_context={},
        system_prompt="test",
    )
    assert decision.intent == "help_request"
    assert chain.attempted == ["primary", "fallback"]


def test_chaining_provider_does_not_fallback_on_malformed():
    primary = FakeLLMProvider(
        fail_with=MalformedOutputError("bad json"),
        name="primary",
    )
    fallback = FakeLLMProvider(
        [
            ConversationDecision(
                intent="help_request",
                response_message="should not run",
            )
        ],
        name="fallback",
    )
    chain = ChainingLLMProvider([primary, fallback])
    with pytest.raises(MalformedOutputError):
        chain.classify(
            user_message="help",
            sanitized_context={},
            system_prompt="test",
        )
    assert chain.attempted == ["primary"]


def test_exhausted_fallbacks_raise_provider_error():
    chain = ChainingLLMProvider(
        [
            FakeLLMProvider(fail_with=ProviderError("a"), name="a"),
            FakeLLMProvider(fail_with=ProviderError("b"), name="b"),
        ]
    )
    with pytest.raises(ProviderError):
        chain.classify(
            user_message="help",
            sanitized_context={},
            system_prompt="test",
        )


def test_nvidia_nim_requires_key():
    settings = Settings(
        llm_provider="nvidia_nim",
        llm_model="nvidia_nim/nvidia/nemotron-3-super-120b-a12b",
        nvidia_nim_api_key=None,
    )
    with pytest.raises(ValueError, match="NVIDIA_NIM_API_KEY"):
        create_provider(settings)


def test_gemini_requires_key():
    settings = Settings(
        llm_provider="gemini",
        llm_model="gemini/gemini-2.5-flash",
        gemini_api_key=None,
    )
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        create_provider(settings)
