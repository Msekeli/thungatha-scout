import asyncio
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

from scout.vacancy_ingestion import vacancy_chunk_persistence as persistence
from scout.vacancy_ingestion import vacancy_chunk_writer as module
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Connection:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def transaction(self):
        return nullcontext()


def vacancy(identifier, description="Role", published_at=None):
    return NormalizedVacancy(
        external_job_id=identifier,
        title="Engineer",
        description=description,
        location_text="Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=published_at,
        source_updated_at=None,
        raw_payload={"id": identifier, "requirements": ["Python"]},
    )


def test_recurring_writer_uses_insert_only_and_tracks_duplicate_outcomes(monkeypatch):
    writes, progress = [], []

    class Vacancies:
        def __init__(self, _connection):
            pass

        def insert_new_batch(self, *_args, **_kwargs):
            writes.append("insert-only")
            return SimpleNamespace(
                inserted=1,
                skipped_existing=1,
                excluded_freshness=1,
                unknown_dates=1,
                excluded_location=0,
            )

        def upsert_batch(self, *_args, **_kwargs):
            raise AssertionError("Recurring extraction must not upsert.")

    class Runs:
        def __init__(self, _connection):
            pass

        def update_progress(self, *args):
            progress.append(args)

    monkeypatch.setattr(persistence, "VacancyRepository", Vacancies)
    monkeypatch.setattr(persistence, "ExtractionRunRepository", Runs)
    writer = module.VacancyChunkWriter(
        Connection,
        {
            "employer_id": uuid4(),
            "source_url": "https://example.com",
            "adapter_key": "test",
        },
        uuid4(),
        uuid4(),
        10,
        insert_only=True,
    )
    asyncio.run(writer.write([vacancy("one"), vacancy("two"), vacancy("three", "")]))
    assert writes == ["insert-only"]
    assert writer.received == 3
    assert writer.inserted == 1 and writer.updated == 0
    assert writer.skipped_existing == 1 and writer.unchanged == 1
    assert writer.excluded_freshness == 1 and writer.unknown_dates == 1
    assert progress == [(3, 1, 0, 1, 1)]
    diagnostic = writer.diagnostics()
    assert diagnostic["quality"]["missing_both_dates"] == 3
    assert diagnostic["quality"]["missing_description"] == 1
    assert diagnostic["quality"]["payload_has_requirements_key"] == 3


def test_quality_diagnostics_distinguish_invalid_dates_from_missing_dates():
    from scout.vacancy_ingestion.vacancy_extraction_quality_diagnostics import (
        VacancyExtractionQualityDiagnostics,
    )

    diagnostics = VacancyExtractionQualityDiagnostics()
    diagnostics.record(vacancy("invalid-date", published_at="not-a-date"))
    snapshot = diagnostics.snapshot()

    assert snapshot["missing_published_at"] == 0
    assert snapshot["invalid_published_at"] == 1
    assert snapshot["missing_both_dates"] == 1
