import asyncio
import logging

from scout.ai.ai_cache import InMemoryAIResultCache
from scout.ai.ai_cache_keys import build_ai_cache_key
from scout.ai.provider_registry import enabled_provider_names
from scout.employer_branding.logo_ai_clients import (
    LogoAssessment,
    assess_logo_with_ai,
)
from scout.settings import get_settings

_CACHE = InMemoryAIResultCache(max_entries=128)
logger = logging.getLogger(__name__)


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
    cached = _CACHE.get(digest, LogoAssessment)
    if cached is not None:
        logger.debug("logo_ai_cache_hit")
        return cached
    logger.debug("logo_ai_cache_miss")
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(assess_logo_with_ai, image, mime, employer, settings),
            timeout=settings.ai_timeout_seconds,
        )
    except Exception as error:
        raise LogoAIUnavailable(type(error).__name__) from error
    _CACHE.set(digest, "logo-vision-v1", result)
    return result
