import asyncio
import hashlib

from scout.employer_branding.logo_ai_clients import (
    LogoAssessment,
    classify_with_provider,
)
from scout.settings import get_settings

_CACHE: dict[str, LogoAssessment] = {}


class LogoAIUnavailable(RuntimeError):
    pass


def _retryable(error: Exception) -> bool:
    status = getattr(error, "status_code", None) or getattr(error, "code", None)
    try:
        status = int(status)
    except (TypeError, ValueError):
        status = None
    return isinstance(error, (TimeoutError, ConnectionError)) or status in {
        408,
        409,
        425,
        429,
        500,
        502,
        503,
        504,
    }


def _provider_error(provider: str, error: Exception) -> str:
    status = getattr(error, "status_code", None) or getattr(error, "code", None)
    suffix = f" HTTP {status}" if status else ""
    return f"{provider}: {type(error).__name__}{suffix}"


async def assess_logo_image(image: bytes, mime: str, employer: str) -> LogoAssessment:
    settings = get_settings()
    enabled = {
        item.strip()
        for item in settings.ai_enabled_providers.split(",")
        if item.strip()
    }
    if settings.gemini_enabled:
        enabled.add("gemini")
    if settings.groq_enabled:
        enabled.add("groq")
    if not (settings.ai_enabled or enabled):
        raise LogoAIUnavailable("AI logo verification is disabled")
    digest = hashlib.sha256(
        b"logo-vision-v1" + employer.casefold().encode() + mime.encode() + image
    ).hexdigest()
    if digest in _CACHE:
        return _CACHE[digest]
    providers = [settings.ai_primary_provider]
    if settings.ai_fallback_enabled:
        providers.append("groq" if providers[0] == "gemini" else "gemini")
    if enabled:
        providers = [provider for provider in providers if provider in enabled]
    errors = []
    for provider in providers:
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    classify_with_provider, provider, image, mime, employer, settings
                ),
                timeout=settings.ai_timeout_seconds,
            )
            _CACHE[digest] = result
            if len(_CACHE) > 128:
                _CACHE.pop(next(iter(_CACHE)))
            return result
        except Exception as error:  # noqa: BLE001 - isolate optional provider failures
            errors.append(_provider_error(provider, error))
            if not _retryable(error):
                break
    raise LogoAIUnavailable("; ".join(errors) or "No AI provider available")
