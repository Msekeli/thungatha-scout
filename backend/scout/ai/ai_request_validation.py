from dataclasses import replace

from scout.ai.ai_errors import AIExecutionError
from scout.ai.ai_request import AIRequest


def validate_ai_request(request: AIRequest, settings) -> AIRequest:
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
