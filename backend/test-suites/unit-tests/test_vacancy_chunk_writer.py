import asyncio
from contextlib import nullcontext
from uuid import uuid4

from scout.vacancy_ingestion import vacancy_chunk_writer as module
from scout.vacancy_ingestion import vacancy_chunk_writer_enrichment as enrichment_module
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def transaction(self):
        return nullcontext()


def vacancy(identifier):
    return NormalizedVacancy(
        external_job_id=identifier,
        title="Engineer",
        description="Description",
        location_text="Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"id": identifier},
    )


def test_streamed_batches_are_chunked_and_deduplicated(monkeypatch):
    writes, progress, cleanup = [], [], []

    class VacancyRepository:
        def __init__(self, connection):
            pass

        def upsert_batch(self, employer, source, url, batch, cleanup_expired):
            writes.append([item.external_job_id for item in batch])
            return len(batch), 0

        def delete_expired_vacancies(self, deleted_source_id):
            cleanup.append(deleted_source_id)

    class RunRepository:
        def __init__(self, connection):
            pass

        def update_progress(
            self, run, received, inserted, updated, unchanged, freshness, location
        ):
            progress.append(
                (received, inserted, updated, unchanged, freshness, location)
            )

    monkeypatch.setattr(module, "VacancyRepository", VacancyRepository)
    monkeypatch.setattr(module, "ExtractionRunRepository", RunRepository)
    monkeypatch.setattr(
        enrichment_module, "enrich_vacancies", lambda _factory, batch: batch
    )
    source_id = uuid4()
    writer = module.VacancyChunkWriter(
        FakeConnection,
        {"employer_id": uuid4(), "source_url": "https://jobs.example"},
        source_id,
        uuid4(),
        2,
    )

    async def run():
        await writer.write([vacancy("one"), vacancy("two"), vacancy("three")])
        await writer.write([vacancy("two"), vacancy("four")])
        await writer.finish()

    asyncio.run(run())
    assert writes == [["one", "two"], ["three"], ["four"]]
    assert progress == [(2, 2, 0, 0, 0, 0), (3, 3, 0, 0, 0, 0), (4, 4, 0, 0, 0, 0)]
    assert writer.received == 4 and writer.duplicates == 1
    assert cleanup == []
    writer.cleanup_after_complete_inventory()
    assert cleanup == [source_id]
