import asyncio
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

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
            )

        def upsert_batch(self, *_args, **_kwargs):
            raise AssertionError("Recurring extraction must not upsert.")

    class Runs:
        def __init__(self, _connection):
            pass

        def update_progress(self, *args):
            progress.append(args)

    monkeypatch.setattr(module, "VacancyRepository", Vacancies)
    monkeypatch.setattr(module, "ExtractionRunRepository", Runs)
    writer = module.VacancyChunkWriter(
        Connection,
        {"employer_id": uuid4(), "source_url": "https://example.com"},
        uuid4(),
        uuid4(),
        10,
        insert_only=True,
    )

    asyncio.run(writer.write([vacancy("one"), vacancy("two"), vacancy("three")]))

    assert writes == ["insert-only"]
    assert writer.received == 3
    assert writer.inserted == 1 and writer.updated == 0
    assert writer.skipped_existing == 1 and writer.unchanged == 1
    assert writer.excluded_freshness == 1 and writer.unknown_dates == 1
    assert progress == [(3, 1, 0, 1, 1)]


def test_retry_replay_skips_vacancies_already_committed(monkeypatch):
    writes = []

    class Vacancies:
        def __init__(self, _connection):
            pass

        def insert_new_batch(self, _employer, _source, _url, items, **_kwargs):
            writes.extend(item.external_job_id for item in items)
            return SimpleNamespace(
                inserted=len(items),
                skipped_existing=0,
                excluded_freshness=0,
                unknown_dates=0,
            )

    class Runs:
        def __init__(self, _connection):
            pass

        def update_progress(self, *_args):
            pass

    monkeypatch.setattr(module, "VacancyRepository", Vacancies)
    monkeypatch.setattr(module, "ExtractionRunRepository", Runs)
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
