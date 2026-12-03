import asyncio
from contextlib import nullcontext
from uuid import uuid4

from scout.vacancy_ingestion import vacancy_chunk_writer as writer_module
from scout.vacancy_ingestion import vacancy_chunk_writer_enrichment as enrichment_module
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class Connection:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def transaction(self):
        return nullcontext()


def vacancy(identifier, location="Cape Town"):
    return NormalizedVacancy(
        external_job_id=identifier,
        title="Engineer",
        description="Role",
        location_text=location,
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=identifier,
        source_updated_at=None,
        raw_payload={"id": identifier},
    )


def test_writer_separates_unchanged_and_excluded_outcomes(monkeypatch):
    class Vacancies:
        def __init__(self, _connection):
            pass

        def upsert_batch(self, *_args, **_kwargs):
            return 0, 0

    class Runs:
        def __init__(self, _connection):
            pass

        def update_progress(self, *_args):
            pass

    monkeypatch.setattr(writer_module, "VacancyRepository", Vacancies)
    monkeypatch.setattr(writer_module, "ExtractionRunRepository", Runs)
    monkeypatch.setattr(
        writer_module, "is_vacancy_fresh", lambda published, *_: published != "old"
    )
    monkeypatch.setattr(
        writer_module, "is_south_african_location", lambda value: value != "Outside"
    )
    monkeypatch.setattr(
        enrichment_module, "enrich_vacancies", lambda _factory, items: items
    )
    writer = writer_module.VacancyChunkWriter(
        Connection,
        {"employer_id": uuid4(), "source_url": "https://example.com"},
        uuid4(),
        uuid4(),
        10,
    )

    async def run():
        await writer.write(
            [
                vacancy("old"),
                vacancy("outside", "Outside"),
                vacancy("same"),
            ]
        )
        await writer.finish()

    asyncio.run(run())
    assert writer.received == 3
    assert writer.unchanged == 1
    assert writer.excluded_freshness == 1
    assert writer.excluded_location == 1
