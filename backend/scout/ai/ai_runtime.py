import logging
from dataclasses import replace
from time import perf_counter

from pydantic import ValidationError

from scout.ai.ai_execution_controls import (
    AIConcurrencyLimit,
    ai_execution_slot,
    generate_with_retries,
    is_retryable,
)
from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse
from scout.ai.provider_registry import build_provider_registry, ordered_provider_names
from scout.settings import get_settings

logger = logging.getLogger(__name__)


class AIUnavailable(RuntimeError):
    pass


class AIExecutionError(RuntimeError):
    pass


def _validate_request(request: AIRequest, settings) -> AIRequest:
    if not request.prompt.strip():
        raise AIExecutionError("AI prompt cannot be empty")
    if len(request.prompt) > settings.ai_max_input_characters:
        raise AIExecutionError("AI prompt exceeds the configured input limit")
    if request.image is not None:
        if not request.image_mime_type or not request.image_mime_type.startswith(
            "image/"
        ):
            raise AIExecutionError("AI image MIME type is invalid")
        if len(request.image) > settings.ai_max_image_bytes:
            raise AIExecutionError("AI image exceeds the configured size limit")
    return replace(
        request,
        max_output_tokens=min(request.max_output_tokens, settings.ai_max_output_tokens),
    )


def execute_ai_request(
    request: AIRequest, settings=None, providers: dict | None = None
) -> AIResponse:
    settings = settings or get_settings()
    request = _validate_request(request, settings)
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
