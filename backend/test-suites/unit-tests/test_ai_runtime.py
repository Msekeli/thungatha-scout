from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse
from scout.ai.ai_runtime import (
    AIExecutionError,
    AIUnavailable,
    execute_ai_request,
)


class Answer(BaseModel):
    value: str


class FakeProvider:
    def __init__(self, name, text=None, error=None):
        self.name = name
        self.text = text
        self.error = error
        self.calls = 0

    def supports(self, request, settings):
        if request.image is None:
            return True
        return f"{self.name}:vision" in settings.ai_vision_models.split(",")

    def generate(self, request, settings):
        self.calls += 1
        if self.error:
            raise self.error
        return AIResponse(self.text, self.name, "test-model")


def configured_settings(**overrides):
    values = {
        "ai_enabled_providers": "groq,gemini",
        "ai_primary_provider": "groq",
        "ai_fallback_enabled": True,
        "ai_vision_models": "",
        "ai_max_input_characters": 30000,
        "ai_max_image_bytes": 5000000,
        "ai_max_output_tokens": 2048,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_retryable_primary_failure_uses_configured_fallback():
    primary = FakeProvider("groq", error=TimeoutError())
    fallback = FakeProvider("gemini", text='{"value":"valid"}')
    result = execute_ai_request(
        AIRequest("Return a value", output_schema=Answer),
        configured_settings(),
        {"groq": primary, "gemini": fallback},
    )
    assert result.structured_output == Answer(value="valid")
    assert (primary.calls, fallback.calls) == (1, 1)


def test_invalid_structured_output_does_not_trigger_fallback():
    primary = FakeProvider("groq", text="not-json")
    fallback = FakeProvider("gemini", text='{"value":"valid"}')
    with pytest.raises(AIExecutionError):
        execute_ai_request(
            AIRequest("Return JSON", output_schema=Answer),
            configured_settings(),
            {"groq": primary, "gemini": fallback},
        )
    assert (primary.calls, fallback.calls) == (1, 0)


def test_image_request_requires_explicit_model_capability():
    provider = FakeProvider("gemini", text='{"value":"valid"}')
    with pytest.raises(AIUnavailable):
        execute_ai_request(
            AIRequest(
                "Inspect image",
                image=b"image",
                image_mime_type="image/png",
                output_schema=Answer,
            ),
            configured_settings(
                ai_enabled_providers="gemini", ai_primary_provider="gemini"
            ),
            {"gemini": provider},
        )
    assert provider.calls == 0


def test_disabled_runtime_does_not_call_providers():
    provider = FakeProvider("groq", text='{"value":"valid"}')
    settings = configured_settings(
        ai_enabled_providers="",
        ai_primary_provider="groq",
        ai_fallback_enabled=False,
    )
    with pytest.raises(AIUnavailable):
        execute_ai_request(AIRequest("Hello"), settings, {"groq": provider})
    assert provider.calls == 0


def test_request_limits_are_enforced_before_provider_execution():
    provider = FakeProvider("groq", text="ok")
    settings = configured_settings(ai_max_input_characters=4)
    with pytest.raises(AIExecutionError):
        execute_ai_request(AIRequest("prompt too long"), settings, {"groq": provider})
    assert provider.calls == 0


def test_output_tokens_are_capped_by_runtime_configuration():
    provider = FakeProvider("groq", text="ok")
    settings = configured_settings(ai_max_output_tokens=256)
    execute_ai_request(
        AIRequest("prompt", max_output_tokens=4096), settings, {"groq": provider}
    )
    assert provider.calls == 1
