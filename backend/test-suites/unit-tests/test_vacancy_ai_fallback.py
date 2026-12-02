from types import SimpleNamespace

from scout.vacancy_ingestion import vacancy_ai_enrichment as enrichment


def test_retryable_primary_failure_uses_gemini_fallback(monkeypatch) -> None:
    description = "Unstructured vacancy details " * 30
    settings = SimpleNamespace(
        ai_enabled=True,
        ai_enabled_providers="groq,gemini",
        gemini_enabled=True,
        groq_enabled=True,
        ai_primary_provider="groq",
        ai_fallback_enabled=True,
        ai_max_input_characters=30000,
        ai_max_output_tokens=512,
        ai_timeout_seconds=2,
        groq_api_key="groq-key",
        groq_model="model",
        gemini_api_key="gemini-key",
        gemini_model="model",
    )

    class Connection:
        def __call__(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            return self

        def fetchone(self):
            return None

        def transaction(self):
            from contextlib import nullcontext

            return nullcontext()

    calls = []

    def request(provider, *_args):
        calls.append(provider)
        if provider == "groq":
            raise TimeoutError()
        return {"overview": "A role", "responsibilities": ["Deliver work"]}

    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(enrichment, "request_sections", request)
    result = enrichment.enrich_description(Connection(), description)
    assert calls == ["groq", "gemini"]
    assert "Deliver work" in result
