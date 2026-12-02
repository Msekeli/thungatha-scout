from scout.ai.provider_adapters.gemini_adapter import GeminiAdapter
from scout.ai.provider_adapters.groq_adapter import GroqAdapter
from scout.ai.provider_adapters.ollama_adapter import OllamaAdapter

PROVIDER_TYPES = {
    "ollama": OllamaAdapter,
    "gemini": GeminiAdapter,
    "groq": GroqAdapter,
}


def enabled_provider_names(settings) -> tuple[str, ...]:
    if not getattr(settings, "ai_enabled", False):
        return ()
    configured = [
        item.strip().lower()
        for item in getattr(settings, "ai_enabled_providers", "").split(",")
        if item.strip()
    ]
    if not configured:
        configured = [
            name
            for name, enabled in (
                ("ollama", getattr(settings, "ollama_local_enabled", False)),
                ("gemini", getattr(settings, "gemini_enabled", False)),
                ("groq", getattr(settings, "groq_enabled", False)),
            )
            if enabled
        ]
    if not configured:
        configured = [getattr(settings, "ai_primary_provider", "ollama")]
    return tuple(dict.fromkeys(name for name in configured if name in PROVIDER_TYPES))


def ordered_provider_names(settings) -> tuple[str, ...]:
    enabled = enabled_provider_names(settings)
    primary = getattr(settings, "ai_primary_provider", "ollama")
    ordered = ([primary] if primary in enabled else []) + [
        name for name in enabled if name != primary
    ]
    fallback = getattr(settings, "ai_fallback_enabled", True)
    return tuple(ordered if fallback else ordered[:1])


def build_provider_registry():
    return {name: adapter() for name, adapter in PROVIDER_TYPES.items()}
