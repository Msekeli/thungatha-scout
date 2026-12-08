from scout.vacancy_ingestion.vacancy_extraction_quality_diagnostics import (
    VacancyExtractionQualityDiagnostics,
)
from test_recurring_vacancy_chunk_writer import vacancy


def test_quality_diagnostics_distinguish_invalid_dates_from_missing_dates():
    diagnostics = VacancyExtractionQualityDiagnostics()
    diagnostics.record(vacancy("invalid-date", published_at="not-a-date"))
    snapshot = diagnostics.snapshot()

    assert snapshot["missing_published_at"] == 0
    assert snapshot["invalid_published_at"] == 1
    assert snapshot["missing_both_dates"] == 1
