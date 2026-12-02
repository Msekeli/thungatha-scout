from scout.ai.ai_request import AIRequest
from scout.ai.ai_runtime import execute_ai_request


def request_sections(prompt: str, settings, output_schema):
    response = execute_ai_request(
        AIRequest(
            prompt=prompt,
            output_schema=output_schema,
            max_output_tokens=settings.ai_max_output_tokens,
        ),
        settings,
    )
    if response.structured_output is None:
        raise ValueError("AI returned no structured vacancy description")
    return response.structured_output
