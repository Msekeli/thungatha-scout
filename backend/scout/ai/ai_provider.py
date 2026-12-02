from typing import Protocol

from scout.ai.ai_request import AIRequest
from scout.ai.ai_response import AIResponse


class AIProvider(Protocol):
    name: str

    def supports(self, request: AIRequest, settings) -> bool: ...
    def generate(self, request: AIRequest, settings) -> AIResponse: ...


def secret_is_configured(secret) -> bool:
    if secret is None:
        return False
    value = secret.get_secret_value() if hasattr(secret, "get_secret_value") else secret
    return bool(str(value).strip())


def vision_model_enabled(provider: str, model: str, settings) -> bool:
    configured = getattr(settings, "ai_vision_models", "")
    allowed = {
        item.strip().casefold() for item in configured.split(",") if item.strip()
    }
    return f"{provider}:{model}".casefold() in allowed
