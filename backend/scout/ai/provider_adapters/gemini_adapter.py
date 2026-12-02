from scout.ai.ai_provider import secret_is_configured, vision_model_enabled
from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse


class GeminiAdapter:
    name = "gemini"

    def model_for(self, settings) -> str:
        return settings.gemini_model or ""

    def supports(self, request: AIRequest, settings) -> bool:
        model = self.model_for(settings)
        configured = secret_is_configured(settings.gemini_api_key) and bool(model)
        return configured and (
            request.image is None or vision_model_enabled(self.name, model, settings)
        )

    def generate(self, request: AIRequest, settings) -> AIResponse:
        from google import genai
        from google.genai import types

        model = self.model_for(settings)
        client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(timeout=settings.ai_timeout_seconds * 1000),
        )
        contents = request.prompt
        if request.image is not None:
            contents = [
                request.prompt,
                types.Part.from_bytes(
                    data=request.image, mime_type=request.image_mime_type or "image/png"
                ),
            ]
        config = types.GenerateContentConfig(
            response_mime_type="application/json" if request.output_schema else None,
            response_schema=request.output_schema,
            max_output_tokens=request.max_output_tokens,
            temperature=request.temperature,
        )
        result = client.models.generate_content(
            model=model, contents=contents, config=config
        )
        metadata = result.usage_metadata
        usage = None
        if metadata:
            usage = {
                "input_tokens": metadata.prompt_token_count,
                "output_tokens": metadata.candidates_token_count,
            }
        return AIResponse(result.text or "", self.name, model, usage=usage)
