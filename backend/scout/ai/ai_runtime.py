import logging
from time import perf_counter

from pydantic import ValidationError

from scout.ai.ai_execution_controls import (
    AIConcurrencyLimit,
    ai_execution_slot,
    generate_with_retries,
    is_retryable,
)
from scout.ai.ai_errors import AIExecutionError, AIUnavailable
from scout.ai.ai_request import AIRequest
from scout.ai.ai_request_validation import validate_ai_request
from scout.ai.ai_response import AIResponse
from scout.ai.provider_registry import build_provider_registry, ordered_provider_names
from scout.settings import get_settings

logger = logging.getLogger(__name__)



def execute_ai_request(
    request: AIRequest, settings=None, providers: dict | None = None
) -> AIResponse:
    settings = settings or get_settings()
    request = validate_ai_request(request, settings)
    registry = providers if providers is not None else build_provider_registry()
    names = ordered_provider_names(settings)
    candidates = [
        registry[name]
        for name in names
        if name in registry and registry[name].supports(request, settings)
    ]
    if not candidates:
        raise AIUnavailable("No enabled provider supports this AI request")
    try:
        with ai_execution_slot(settings):
            return _execute_candidates(request, settings, candidates)
    except AIConcurrencyLimit as error:
        raise AIExecutionError(str(error)) from error


def _execute_candidates(request, settings, candidates) -> AIResponse:
    for index, provider in enumerate(candidates):
        started = perf_counter()
        try:
            result, retries = generate_with_retries(provider, request, settings)
            structured = (
                request.output_schema.model_validate_json(result.text)
                if request.output_schema
                else None
            )
            latency = round((perf_counter() - started) * 1000)
            response = AIResponse(
                result.text,
                result.provider,
                result.model,
                structured,
                result.usage,
                latency,
                index > 0,
                retries,
            )
            logger.info(
                "ai_request_succeeded provider=%s model=%s latency_ms=%s "
                "fallback_used=%s retries=%s",
                response.provider,
                response.model,
                latency,
                index > 0,
                retries,
            )
            return response
        except ValidationError as error:
            raise AIExecutionError("AI returned invalid structured output") from error
        except Exception as error:
            if not is_retryable(error) or not settings.ai_fallback_enabled:
                raise AIExecutionError(
                    f"{provider.name} failed ({type(error).__name__})"
                ) from error
            if index == len(candidates) - 1:
                raise AIExecutionError(
                    f"{provider.name} failed ({type(error).__name__})"
                ) from error
    raise AIUnavailable("No AI provider completed the request")
