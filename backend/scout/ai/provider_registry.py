from scout.ai.provider_adapters.gemini_adapter import GeminiAdapter
from scout.ai.provider_adapters.groq_adapter import GroqAdapter
from scout.ai.provider_adapters.ollama_adapter import OllamaAdapter

PROVIDER_TYPES = {
    "ollama": OllamaAdapter,
    "gemini": GeminiAdapter,
    "groq": GroqAdapter,
}


def enabled_provider_names(settings) -> tuple[str, ...]:
    configured = [
        item.strip().lower()
        for item in settings.ai_enabled_providers.split(",")
        if item.strip()
    ]
    if not configured:
        configured = [
            name
            for name, enabled in (
                ("ollama", settings.ollama_local_enabled),
                ("gemini", settings.gemini_enabled),
                ("groq", settings.groq_enabled),
            )
            if enabled
        ]
    if not configured and settings.ai_enabled:
        configured = [settings.ai_primary_provider]
    return tuple(dict.fromkeys(name for name in configured if name in PROVIDER_TYPES))


def ordered_provider_names(settings) -> tuple[str, ...]:
    enabled = enabled_provider_names(settings)
    primary = settings.ai_primary_provider
    ordered = ([primary] if primary in enabled else []) + [
        name for name in enabled if name != primary
    ]
    return tuple(ordered if settings.ai_fallback_enabled else ordered[:1])


def build_provider_registry():
    return {name: adapter() for name, adapter in PROVIDER_TYPES.items()}
