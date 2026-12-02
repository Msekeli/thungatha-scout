from contextlib import nullcontext
from types import SimpleNamespace

from scout.vacancy_ingestion import vacancy_ai_enrichment as enrichment
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


def test_well_structured_description_skips_ai() -> None:
    description = "Responsibilities: deliver work. Requirements: experience. " * 20
    assert enrichment.needs_enrichment(description) is False


def test_short_description_skips_ai() -> None:
    assert enrichment.needs_enrichment("A short job description.") is False


def test_provider_failure_returns_original_description(monkeypatch) -> None:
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
        ai_max_concurrency=2,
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
            return nullcontext()

    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(
        enrichment,
        "request_sections",
        lambda *_args: (_ for _ in ()).throw(RuntimeError("provider unavailable")),
    )
    assert enrichment.enrich_description(Connection(), description) == description


def test_enrichment_preserves_vacancy_order(monkeypatch) -> None:
    vacancies = [
        NormalizedVacancy(
            external_job_id=str(index),
            title="Developer",
            description=f"description {index}",
            location_text="Cape Town",
            department=None,
            office=None,
            application_url="https://example.com/job",
            published_at=None,
            source_updated_at=None,
            raw_payload={},
        )
        for index in range(4)
    ]
    settings = SimpleNamespace(ai_max_concurrency=2)
    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(
        enrichment, "enabled_provider_names", lambda _settings: ["ollama"]
    )
    monkeypatch.setattr(
        enrichment,
        "enrich_description",
        lambda _factory, value: f"condensed {value}",
    )
    result = enrichment.enrich_vacancies(lambda: None, vacancies)
    assert [item.description for item in result] == [
        f"condensed description {index}" for index in range(4)
    ]
