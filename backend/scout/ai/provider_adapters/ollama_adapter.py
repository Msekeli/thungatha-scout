import base64

import httpx

from scout.ai.ai_provider import vision_model_enabled
from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse


class OllamaAdapter:
    name = "ollama"

    def model_for(self, settings) -> str:
        return settings.ollama_local_model or ""

    def supports(self, request: AIRequest, settings) -> bool:
        model = self.model_for(settings)
        configured = bool(settings.ollama_local_enabled and model)
        return configured and (
            request.image is None or vision_model_enabled(self.name, model, settings)
        )

    def generate(self, request: AIRequest, settings) -> AIResponse:
        model = self.model_for(settings)
        message = {"role": "user", "content": request.prompt}
        if request.image is not None:
            message["images"] = [base64.b64encode(request.image).decode("ascii")]
        payload = {
            "model": model,
            "messages": [message],
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_output_tokens,
            },
        }
        if request.output_schema:
            payload["format"] = request.output_schema.model_json_schema()
        response = httpx.post(
            f"{settings.ollama_local_base_url.rstrip('/')}/api/chat",
            json=payload,
            timeout=settings.ai_timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        usage = {
            "input_tokens": data.get("prompt_eval_count", 0),
            "output_tokens": data.get("eval_count", 0),
        }
        text = data.get("message", {}).get("content", "")
        if not text:
            raise ValueError("Ollama returned an empty response")
        return AIResponse(text, self.name, model, usage=usage)
