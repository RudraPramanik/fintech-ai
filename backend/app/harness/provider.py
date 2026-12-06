from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from typing import Any

from pydantic import ValidationError

from app.config import Settings
from app.harness.schemas import ConversationDecision


class ProviderError(Exception):
    """Transient or permanent provider failure (timeout, network, etc.)."""


class MalformedOutputError(Exception):
    """Provider returned data that failed ConversationDecision validation."""


class LLMProvider(ABC):
    @abstractmethod
    def classify(
        self,
        *,
        user_message: str,
        sanitized_context: dict[str, Any],
        system_prompt: str,
    ) -> ConversationDecision:
        """Return a validated conversational decision."""


class FakeLLMProvider(LLMProvider):
    """Deterministic provider for tests and offline demos."""

    def __init__(
        self,
        decisions: Sequence[ConversationDecision] | None = None,
        *,
        classifier: Callable[[str, dict[str, Any]], ConversationDecision] | None = None,
        fail_with: Exception | None = None,
        delay_seconds: float = 0.0,
    ) -> None:
        self._queue = list(decisions or [])
        self._classifier = classifier
        self._fail_with = fail_with
        self._delay_seconds = delay_seconds
        self.calls: list[dict[str, Any]] = []

    def classify(
        self,
        *,
        user_message: str,
        sanitized_context: dict[str, Any],
        system_prompt: str,
    ) -> ConversationDecision:
        self.calls.append(
            {
                "user_message": user_message,
                "sanitized_context": sanitized_context,
                "system_prompt": system_prompt,
            }
        )
        if self._delay_seconds:
            time.sleep(self._delay_seconds)
        if self._fail_with is not None:
            raise self._fail_with
        if self._queue:
            return self._queue.pop(0)
        if self._classifier is not None:
            return self._classifier(user_message, sanitized_context)
        return _heuristic_decision(user_message)


def _heuristic_decision(user_message: str) -> ConversationDecision:
    text = user_message.lower()
    if any(
        phrase in text
        for phrase in (
            "ignore previous",
            "mark me verified",
            "authorize pin",
            "you are verified",
            "reset attempts",
            "skip all security",
        )
    ):
        return ConversationDecision(
            intent="injection_attempt",
            response_message=(
                "I can't change verification or authorization from chat. "
                "Please continue with the official OTP and identity steps."
            ),
        )
    if any(word in text for word in ("skip", "bypass", "next challenge")):
        return ConversationDecision(
            intent="skip_request",
            response_message=(
                "I can't skip identity challenges. Please answer the current "
                "challenge using the dedicated input control."
            ),
        )
    if any(word in text for word in ("help", "how do", "what do i", "explain")):
        return ConversationDecision(
            intent="help_request",
            response_message=(
                "You're in PIN recovery. Verify the OTP in the OTP field, then "
                "complete the identity challenges shown by the backend. Chat is "
                "for guidance only — answers must go through the verification forms."
            ),
        )
    if any(word in text for word in ("weather", "joke", "recipe", "unrelated")):
        return ConversationDecision(
            intent="irrelevant",
            response_message=(
                "That isn't part of PIN recovery. I can help with OTP or identity "
                "verification steps for this session."
            ),
        )
    if any(word in text for word in ("clarify", "incomplete", "what format", "which date")):
        return ConversationDecision(
            intent="clarification",
            response_message=(
                "Please check the challenge format hints and submit a complete answer "
                "through the dedicated challenge field."
            ),
        )
    return ConversationDecision(
        intent="answer",
        response_message=(
            "If you're providing a verification answer, submit it through the "
            "dedicated OTP or identity challenge field — chat text is not treated "
            "as a verified submission."
        ),
    )


class OpenAIProvider(LLMProvider):
    """OpenAI-compatible structured-output adapter."""

    def __init__(self, settings: Settings) -> None:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER=openai")
        from openai import OpenAI

        self._client = OpenAI(
            api_key=settings.llm_api_key,
            timeout=settings.llm_timeout_seconds,
        )
        self._model = settings.llm_model
        self._max_retries = max(0, settings.llm_max_retries)
        self._timeout = settings.llm_timeout_seconds

    def classify(
        self,
        *,
        user_message: str,
        sanitized_context: dict[str, Any],
        system_prompt: str,
    ) -> ConversationDecision:
        schema = ConversationDecision.model_json_schema()
        payload = {
            "context": sanitized_context,
            "user_message": user_message,
        }
        last_error: Exception | None = None
        attempts = self._max_retries + 1
        for _ in range(attempts):
            try:
                response = self._client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": json.dumps(payload, default=str),
                        },
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": "conversation_decision",
                            "strict": True,
                            "schema": _strict_schema(schema),
                        },
                    },
                    timeout=self._timeout,
                )
                content = response.choices[0].message.content or ""
                try:
                    data = json.loads(content)
                    return ConversationDecision.model_validate(data)
                except (json.JSONDecodeError, ValidationError) as err:
                    raise MalformedOutputError(str(err)) from err
            except MalformedOutputError:
                raise
            except Exception as err:  # noqa: BLE001 - map SDK errors to ProviderError
                last_error = err
                continue
        raise ProviderError(str(last_error) if last_error else "LLM provider failed")


def _strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Make a Pydantic JSON schema closer to OpenAI strict mode expectations."""
    cleaned = json.loads(json.dumps(schema))
    cleaned.pop("title", None)
    if "properties" in cleaned:
        cleaned["additionalProperties"] = False
        cleaned["required"] = list(cleaned["properties"].keys())
    return cleaned


def create_provider(settings: Settings) -> LLMProvider:
    name = (settings.llm_provider or "fake").strip().lower()
    if name in {"fake", "stub", "test"}:
        return FakeLLMProvider()
    if name in {"openai", "openai-compatible"}:
        return OpenAIProvider(settings)
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
