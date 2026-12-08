import asyncio
from contextlib import nullcontext
from uuid import uuid4

from scout.vacancy_ingestion import vacancy_chunk_persistence as persistence
from scout.vacancy_ingestion import vacancy_chunk_writer as module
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


def test_streamed_batches_are_chunked_and_deduplicated_without_side_work(monkeypatch):
    writes, progress, deletes = [], [], []

    class VacancyRepository:
        excluded_location = 0

        def __init__(self, connection):
            pass

        def upsert_batch(self, employer, source, url, batch, now):
            writes.append([item.external_job_id for item in batch])
            return len(batch), 0

        def delete_expired_vacancies(self, source_id):
            deletes.append(source_id)

    class RunRepository:
        def __init__(self, connection):
            pass

        def update_progress(
            self, run, received, inserted, updated, unchanged, freshness
        ):
            progress.append((received, inserted, updated, unchanged, freshness))

    monkeypatch.setattr(persistence, "VacancyRepository", VacancyRepository)
    monkeypatch.setattr(persistence, "ExtractionRunRepository", RunRepository)
    writer = module.VacancyChunkWriter(
        FakeConnection,
        {"employer_id": uuid4(), "source_url": "https://jobs.example"},
        uuid4(),
        uuid4(),
        2,
    )

    async def run():
        await writer.write([vacancy("one"), vacancy("two"), vacancy("three")])
        await writer.write([vacancy("two"), vacancy("four")])

    asyncio.run(run())
    assert writes == [["one", "two"], ["three"], ["four"]]
    assert progress == [(2, 2, 0, 0, 0), (3, 3, 0, 0, 0), (4, 4, 0, 0, 0)]
    assert writer.received == 4 and writer.duplicates == 1
    assert deletes == []
