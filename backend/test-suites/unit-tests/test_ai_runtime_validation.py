from types import SimpleNamespace

import pytest

from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse
from scout.ai.ai_runtime import AIExecutionError, execute_ai_request


class CapturingProvider:
    name = "groq"

    def __init__(self):
        self.request = None

    def supports(self, request, settings):
        return True

    def generate(self, request, settings):
        self.request = request
        return AIResponse("ok", self.name, "test-model")


def settings(**overrides):
    values = {
        "ai_enabled_providers": "groq",
        "ai_primary_provider": "groq",
        "ai_fallback_enabled": False,
        "ai_max_input_characters": 10,
        "ai_max_image_bytes": 100,
        "ai_max_output_tokens": 128,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_prompt_limit_is_checked_before_provider_execution():
    provider = CapturingProvider()
    with pytest.raises(AIExecutionError):
        execute_ai_request(
            AIRequest("prompt is too long"), settings(), {"groq": provider}
        )
    assert provider.request is None


def test_output_token_limit_is_applied_before_provider_execution():
    provider = CapturingProvider()
    execute_ai_request(
        AIRequest("short", max_output_tokens=4096), settings(), {"groq": provider}
    )
    assert provider.request.max_output_tokens == 128


def test_image_size_and_mime_are_validated():
    provider = CapturingProvider()
    with pytest.raises(AIExecutionError):
        execute_ai_request(
            AIRequest("image", image=b"x" * 101, image_mime_type="image/png"),
            settings(),
            {"groq": provider},
        )
    assert provider.request is None


class RateLimitedProvider(CapturingProvider):
    def generate(self, request, settings):
        error = RuntimeError("provider throttled")
        error.response = SimpleNamespace(status_code=429)
        raise error


class GeminiProvider(CapturingProvider):
    name = "gemini"


def test_http_rate_limit_uses_configured_fallback():
    from scout.ai.ai_runtime import execute_ai_request

    primary = RateLimitedProvider()
    fallback = GeminiProvider()
    result = execute_ai_request(
        AIRequest("short"),
        settings(
            ai_enabled_providers="groq,gemini",
            ai_fallback_enabled=True,
        ),
        {"groq": primary, "gemini": fallback},
    )
    assert result.provider == "gemini"
    assert result.fallback_used is True
