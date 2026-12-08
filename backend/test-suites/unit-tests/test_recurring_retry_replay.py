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


def vacancy(identifier):
    return NormalizedVacancy(
        external_job_id=identifier,
        title="Engineer",
        description="Role",
        location_text="Cape Town",
        department=None,
        office=None,
        application_url="https://example.com/apply",
        published_at=None,
        source_updated_at=None,
        raw_payload={"id": identifier},
    )


def test_retry_replay_skips_vacancies_already_committed(monkeypatch):
    writes = []

    class Vacancies:
        def __init__(self, _connection):
            pass

        def insert_new_batch(self, _employer, _source, _url, items, **_kwargs):
            writes.extend(item.external_job_id for item in items)
            return SimpleNamespace(
                inserted=len(items),
                excluded_location=0,
                skipped_existing=0,
                excluded_freshness=0,
                unknown_dates=0,
            )

    class Runs:
        def __init__(self, _connection):
            pass

        def update_progress(self, *_args):
            pass

    monkeypatch.setattr(persistence, "VacancyRepository", Vacancies)
    monkeypatch.setattr(persistence, "ExtractionRunRepository", Runs)
    writer = module.VacancyChunkWriter(
        Connection,
        {"employer_id": uuid4(), "source_url": "https://example.com"},
        uuid4(),
        uuid4(),
        10,
        insert_only=True,
    )

    asyncio.run(writer.write([vacancy("committed"), vacancy("new")]))
    asyncio.run(writer.write([vacancy("committed"), vacancy("new")]))

    assert writes == ["committed", "new"]
    assert writer.inserted == 2
    assert writer.duplicates == 2
