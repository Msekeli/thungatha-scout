from contextlib import nullcontext
from types import SimpleNamespace

from scout.vacancy_ingestion import vacancy_ai_enrichment as enrichment
from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)


class FakeConnection:
    def __call__(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def transaction(self):
        return nullcontext()

    def execute(self, *_args):
        return self

    def fetchone(self):
        return None


def test_condensation_returns_only_three_candidate_sections(monkeypatch):
    settings = SimpleNamespace(
        ai_enabled=True,
        ai_enabled_providers="groq,gemini",
        ai_max_input_characters=30000,
    )
    sections = VacancyDescriptionSections(
        requirements=[
            {"text": "Diploma in IT", "evidence": "Diploma in IT"},
            {
                "text": "3+ years of .NET experience",
                "evidence": "3+ years of .NET experience",
            },
        ],
        preferred_qualifications=[
            {"text": "Azure experience", "evidence": "Azure experience"}
        ],
        benefits=[{"text": "Medical aid", "evidence": "Medical aid"}],
    )
    description = (
        "Diploma in IT. 3+ years of .NET experience. Azure experience. Medical aid. "
        + "Unstructured vacancy details " * 30
    )
    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(enrichment, "request_sections", lambda *_args: sections)
    result = enrichment.enrich_description(FakeConnection(), description)
    assert "Main requirements" in result
    assert "Nice-to-have requirements" in result
    assert "Benefits" in result
    assert "Responsibilities" not in result
    assert "Overview" not in result


def test_provider_failure_preserves_original_description(monkeypatch):
    description = "Unstructured vacancy details " * 30
    settings = SimpleNamespace(
        ai_enabled=True,
        ai_enabled_providers="groq,gemini",
        ai_max_input_characters=30000,
    )
    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(
        enrichment,
        "request_sections",
        lambda *_args: (_ for _ in ()).throw(TimeoutError()),
    )
    assert enrichment.enrich_description(FakeConnection(), description) == description
