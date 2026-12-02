from contextlib import nullcontext
from types import SimpleNamespace

from scout.vacancy_ingestion import vacancy_ai_enrichment as enrichment
from scout.vacancy_ingestion.vacancy_description_contracts import (
    VacancyDescriptionSections,
)


class CachedConnection:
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
        return {
            "structured_content": {
                "requirements": [
                    {
                        "text": "Degree in Computer Science",
                        "evidence": "Degree in Computer Science",
                    }
                ],
                "preferred_qualifications": [],
                "benefits": [
                    {"text": "Medical aid", "evidence": "Medical aid"}
                ],
            }
        }


def test_cached_condensation_skips_provider_request(monkeypatch):
    settings = SimpleNamespace(
        ai_enabled=True,
        ai_enabled_providers="groq,gemini",
        ai_max_input_characters=30000,
    )
    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(
        enrichment,
        "request_sections",
        lambda *_args: (_ for _ in ()).throw(AssertionError("cache should be used")),
    )
    description = (
        "Degree in Computer Science. Medical aid. "
        + "Unstructured vacancy details " * 30
    )
    result = enrichment.enrich_description(CachedConnection(), description)
    assert "Degree in Computer Science" in result
    assert "Medical aid" in result


def test_unsupported_ai_evidence_preserves_original_description(monkeypatch):
    description = "Unstructured vacancy details " * 30
    settings = SimpleNamespace(
        ai_enabled=True,
        ai_enabled_providers="groq,gemini",
        ai_max_input_characters=30000,
    )
    sections = VacancyDescriptionSections(
        requirements=[
            {"text": "Remote work", "evidence": "Remote work is available"}
        ]
    )
    monkeypatch.setattr(enrichment, "get_settings", lambda: settings)
    monkeypatch.setattr(enrichment, "request_sections", lambda *_args: sections)
    assert enrichment.enrich_description(CachedConnection(), description) == description
