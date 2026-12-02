import asyncio

from scout.ai.ai_cache_keys import build_ai_cache_key
from scout.ai.provider_registry import enabled_provider_names
from scout.employer_branding.logo_ai_clients import (
    LogoAssessment,
    assess_logo_with_ai,
)
from scout.settings import get_settings

_CACHE: dict[str, LogoAssessment] = {}


class LogoAIUnavailable(RuntimeError):
    pass


async def assess_logo_image(image: bytes, mime: str, employer: str) -> LogoAssessment:
    settings = get_settings()
    if not enabled_provider_names(settings):
        raise LogoAIUnavailable("AI logo verification is disabled")
    digest = build_ai_cache_key(
        "employer-logo-assessment",
        "logo-vision-v1",
        "logo-assessment-v1",
        image,
        (employer.casefold(), mime),
    )
    if digest in _CACHE:
        return _CACHE[digest]
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(assess_logo_with_ai, image, mime, employer, settings),
            timeout=settings.ai_timeout_seconds,
        )
    except Exception as error:
        raise LogoAIUnavailable(type(error).__name__) from error
    _CACHE[digest] = result
    if len(_CACHE) > 128:
        _CACHE.pop(next(iter(_CACHE)))
    return result
