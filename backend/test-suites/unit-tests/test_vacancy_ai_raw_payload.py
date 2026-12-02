from scout.vacancy_ingestion import vacancy_ai_enrichment as enrichment
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


def test_condensation_preserves_original_provider_payload(monkeypatch):
    raw_payload = {"description": "The complete source description"}
    vacancy = NormalizedVacancy(
        external_job_id="job-1",
        title="Software Developer",
        description="Original normalized description",
        location_text="Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload=raw_payload,
    )
    monkeypatch.setattr(
        enrichment, "enabled_provider_names", lambda _settings: ["ollama"]
    )
    monkeypatch.setattr(
        enrichment, "enrich_description", lambda *_args: "<p>Condensed</p>"
    )
    result = enrichment.enrich_vacancies(None, [vacancy])[0]
    assert result.description == "<p>Condensed</p>"
    assert result.raw_payload == raw_payload
