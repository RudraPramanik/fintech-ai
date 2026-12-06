from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from typing import Any

from pydantic import ValidationError

from app.config import Settings
from app.harness.schemas import ConversationDecision

KNOWN_PROVIDER_PREFIXES = ("nvidia_nim", "gemini", "openai", "fake")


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
        name: str = "fake",
    ) -> None:
        self.name = name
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
                "I can't skip identity challenges. Reply in this same recovery chat "
                "with the answer for the current challenge — verification stays "
                "on the backend."
            ),
        )
    if any(word in text for word in ("help", "how do", "what do i", "explain")):
        return ConversationDecision(
            intent="help_request",
            response_message=(
                "You're in PIN recovery. Use this same chat box to submit the OTP, "
                "then answer each identity challenge the backend shows. Guidance "
                "and verification replies share one composer — the assistant "
                "never authorizes a PIN reset."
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
                "Please check the challenge format hints and reply in this chat "
                "with a complete answer for the current step."
            ),
        )
    return ConversationDecision(
        intent="answer",
        response_message=(
            "If you're providing a verification answer, send it in this recovery "
            "chat when an OTP or identity step is active — free-text guidance "
            "alone is not treated as a verified submission."
        ),
    )


class ChainingLLMProvider(LLMProvider):
    """Try primary then distinct fallbacks on ProviderError only."""

    def __init__(self, attempts: Sequence[LLMProvider]) -> None:
        if not attempts:
            raise ValueError("ChainingLLMProvider requires at least one attempt")
        self.attempts = list(attempts)
        self.attempted: list[str] = []

    def classify(
        self,
        *,
        user_message: str,
        sanitized_context: dict[str, Any],
        system_prompt: str,
    ) -> ConversationDecision:
        self.attempted = []
        last_error: Exception | None = None
        for provider in self.attempts:
            label = getattr(provider, "name", provider.__class__.__name__)
            self.attempted.append(label)
            try:
                return provider.classify(
                    user_message=user_message,
                    sanitized_context=sanitized_context,
                    system_prompt=system_prompt,
                )
            except MalformedOutputError:
                raise
            except ProviderError as err:
                last_error = err
                continue
        raise ProviderError(
            str(last_error) if last_error else "All LLM provider attempts failed"
        )


class OpenAICompatibleProvider(LLMProvider):
    """OpenAI Chat Completions (also used for NVIDIA NIM)."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        timeout_seconds: float,
        max_retries: int,
        base_url: str | None = None,
        name: str = "openai",
    ) -> None:
        from openai import OpenAI

        self.name = name
        self._client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_seconds,
        )
        self._model = model
        self._max_retries = max(0, max_retries)
        self._timeout = timeout_seconds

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
                kwargs: dict[str, Any] = {
                    "model": self._model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": json.dumps(payload, default=str),
                        },
                    ],
                    "timeout": self._timeout,
                }
                # Prefer structured outputs; some NIM models may reject json_schema.
                try:
                    response = self._client.chat.completions.create(
                        **kwargs,
                        response_format={
                            "type": "json_schema",
                            "json_schema": {
                                "name": "conversation_decision",
                                "strict": True,
                                "schema": _strict_schema(schema),
                            },
                        },
                    )
                except Exception:
                    response = self._client.chat.completions.create(
                        **kwargs,
                        response_format={"type": "json_object"},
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


# Backward-compatible alias used by older tests/imports.
class OpenAIProvider(OpenAICompatibleProvider):
    def __init__(self, settings: Settings) -> None:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER=openai")
        _, model = parse_model_ref(settings.llm_model)
        super().__init__(
            api_key=settings.llm_api_key,
            model=model or settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            name="openai",
        )


class GeminiProvider(LLMProvider):
    """Google GenAI (Gemini Developer API) structured JSON adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        timeout_seconds: float,
        max_retries: int,
        name: str = "gemini",
    ) -> None:
        from google import genai

        self.name = name
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._max_retries = max(0, max_retries)
        self._timeout = timeout_seconds

    def classify(
        self,
        *,
        user_message: str,
        sanitized_context: dict[str, Any],
        system_prompt: str,
    ) -> ConversationDecision:
        from google.genai import types

        payload = {
            "context": sanitized_context,
            "user_message": user_message,
        }
        contents = (
            f"{system_prompt}\n\n"
            f"Return JSON matching ConversationDecision.\n"
            f"Input:\n{json.dumps(payload, default=str)}"
        )
        last_error: Exception | None = None
        attempts = self._max_retries + 1
        for _ in range(attempts):
            try:
                response = self._client.models.generate_content(
                    model=self._model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=ConversationDecision,
                        http_options=types.HttpOptions(
                            timeout=int(self._timeout * 1000)
                        ),
                    ),
                )
                content = response.text or ""
                try:
                    data = json.loads(content)
                    return ConversationDecision.model_validate(data)
                except (json.JSONDecodeError, ValidationError) as err:
                    raise MalformedOutputError(str(err)) from err
            except MalformedOutputError:
                raise
            except Exception as err:  # noqa: BLE001
                last_error = err
                continue
        raise ProviderError(str(last_error) if last_error else "Gemini provider failed")


def parse_model_ref(ref: str) -> tuple[str | None, str]:
    """Parse `provider/model` refs. Returns (provider_or_None, model_id)."""
    text = (ref or "").strip()
    if not text:
        return None, ""
    for prefix in KNOWN_PROVIDER_PREFIXES:
        marker = f"{prefix}/"
        if text.startswith(marker):
            return prefix, text[len(marker) :]
    return None, text


def _split_fallbacks(raw: str) -> list[str]:
    return [part.strip() for part in (raw or "").split(",") if part.strip()]


def _build_single_provider(
    settings: Settings,
    *,
    provider_name: str,
    model: str,
) -> LLMProvider:
    name = provider_name.strip().lower()
    if name in {"fake", "stub", "test"}:
        return FakeLLMProvider(name=f"fake:{model or 'default'}")

    if name in {"openai", "openai-compatible"}:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is required when using the openai provider")
        return OpenAICompatibleProvider(
            api_key=settings.llm_api_key,
            model=model or settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            name=f"openai:{model}",
        )

    if name in {"nvidia_nim", "nim"}:
        if not settings.nvidia_nim_api_key:
            raise ValueError(
                "NVIDIA_NIM_API_KEY is required when using the nvidia_nim provider"
            )
        return OpenAICompatibleProvider(
            api_key=settings.nvidia_nim_api_key,
            model=model or "nvidia/nemotron-3-super-120b-a12b",
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            base_url=settings.nvidia_nim_api_base,
            name=f"nvidia_nim:{model}",
        )

    if name == "gemini":
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is required when using the gemini provider")
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=model or "gemini-2.5-flash",
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            name=f"gemini:{model}",
        )

    raise ValueError(f"Unsupported LLM provider: {provider_name}")


def resolve_attempt_specs(settings: Settings) -> list[tuple[str, str]]:
    """Return ordered (provider, model) attempts from primary + fallbacks."""
    default_provider = (settings.llm_provider or "fake").strip().lower()
    refs = [settings.llm_model, *_split_fallbacks(settings.llm_model_fallbacks)]
    specs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for ref in refs:
        prefix, model = parse_model_ref(ref)
        provider = prefix or default_provider
        model = model or ref
        key = (provider, model)
        if key in seen:
            continue
        seen.add(key)
        specs.append(key)
    return specs


def create_provider(settings: Settings) -> LLMProvider:
    name = (settings.llm_provider or "fake").strip().lower()
    if name in {"fake", "stub", "test"}:
        return FakeLLMProvider()

    specs = resolve_attempt_specs(settings)
    if not specs:
        raise ValueError("No LLM model configured")

    attempts = [
        _build_single_provider(settings, provider_name=provider, model=model)
        for provider, model in specs
    ]
    if len(attempts) == 1:
        return attempts[0]
    return ChainingLLMProvider(attempts)


def _strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Make a Pydantic JSON schema closer to OpenAI strict mode expectations."""
    cleaned = json.loads(json.dumps(schema))
    cleaned.pop("title", None)
    if "properties" in cleaned:
        cleaned["additionalProperties"] = False
        cleaned["required"] = list(cleaned["properties"].keys())
    return cleaned
