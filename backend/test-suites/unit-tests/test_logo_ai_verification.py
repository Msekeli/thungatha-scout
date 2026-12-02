import asyncio

import pytest

from scout.employer_branding import logo_ai_verification as verification
from scout.employer_branding.logo_ai_clients import LogoAssessment
from scout.settings import Settings


def settings() -> Settings:
    return Settings(
        ai_enabled=True,
        ai_enabled_providers="gemini,groq",
        ai_primary_provider="gemini",
        ai_fallback_enabled=True,
        ai_vision_models="gemini:vision,groq:vision",
        ai_timeout_seconds=2,
        gemini_api_key="test",
        gemini_model="vision",
        groq_api_key="test",
        groq_model="vision",
    )


def test_uses_shared_runtime_and_caches_result(monkeypatch) -> None:
    verification._CACHE.clear()
    monkeypatch.setattr(verification, "get_settings", settings)
    calls = []

    def assess(image, mime, employer, config):
        calls.append(config.ai_primary_provider)
        return LogoAssessment(is_logo=True, confidence=0.96, reason="Wordmark")

    monkeypatch.setattr(verification, "assess_logo_with_ai", assess)
    first = asyncio.run(verification.assess_logo_image(b"image", "image/png", "Damen"))
    second = asyncio.run(verification.assess_logo_image(b"image", "image/png", "Damen"))
    assert first == second
    assert calls == ["gemini"]


def test_disabled_ai_does_not_call_provider(monkeypatch) -> None:
    verification._CACHE.clear()
    monkeypatch.setattr(verification, "get_settings", lambda: Settings())
    with pytest.raises(verification.LogoAIUnavailable):
        asyncio.run(verification.assess_logo_image(b"image", "image/png", "Damen"))


def test_provider_error_does_not_expose_response_body(monkeypatch) -> None:
    verification._CACHE.clear()
    monkeypatch.setattr(verification, "get_settings", settings)

    def fail(*_args):
        raise RuntimeError("sensitive response body")

    monkeypatch.setattr(verification, "assess_logo_with_ai", fail)
    with pytest.raises(verification.LogoAIUnavailable) as error:
        asyncio.run(verification.assess_logo_image(b"image", "image/png", "Damen"))
    assert "RuntimeError" in str(error.value)
    assert "sensitive response body" not in str(error.value)
