import base64

from groq import Groq

from scout.ai.ai_provider import vision_model_enabled
from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse


class GroqAdapter:
    name = "groq"

    def model_for(self, settings) -> str:
        return settings.groq_model or ""

    def supports(self, request: AIRequest, settings) -> bool:
        model = self.model_for(settings)
        configured = bool(settings.groq_api_key and model)
        return configured and (
            request.image is None or vision_model_enabled(self.name, model, settings)
        )

    def generate(self, request: AIRequest, settings) -> AIResponse:
        model = self.model_for(settings)
        key = settings.groq_api_key.get_secret_value()
        content = [{"type": "text", "text": request.prompt}]
        if request.image is not None:
            encoded = base64.b64encode(request.image).decode("ascii")
            mime = request.image_mime_type or "image/png"
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{encoded}"},
                }
            )
        payload = {
            "model": model,
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": content if request.image else request.prompt,
                }
            ],
        }
        if request.output_schema:
            payload["response_format"] = {"type": "json_object"}
        result = Groq(
            api_key=key, timeout=settings.ai_timeout_seconds
        ).chat.completions.create(**payload)
        text = result.choices[0].message.content or ""
        usage = (
            {
                "input_tokens": result.usage.prompt_tokens,
                "output_tokens": result.usage.completion_tokens,
            }
            if result.usage
            else None
        )
        return AIResponse(text, self.name, model, usage=usage)
