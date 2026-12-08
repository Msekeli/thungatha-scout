import asyncio
from contextlib import nullcontext
from uuid import uuid4

from scout.vacancy_ingestion import vacancy_chunk_persistence as persistence_module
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


def test_writer_keeps_locations_and_counts_freshness_exclusions(monkeypatch):
    persisted_locations = []
    progress = []

    class Vacancies:
        excluded_location = 1

        def __init__(self, _connection):
            pass

        def upsert_batch(self, _employer, _source, _url, batch, **_kwargs):
            persisted_locations.extend(item.location_text for item in batch)
            return 0, 0

    class Runs:
        def __init__(self, _connection):
            pass

        def update_progress(self, *_args):
            progress.append(_args)

    monkeypatch.setattr(persistence_module, "VacancyRepository", Vacancies)
    monkeypatch.setattr(persistence_module, "ExtractionRunRepository", Runs)
    monkeypatch.setattr(
        persistence_module, "is_vacancy_fresh", lambda published, *_: published != "old"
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
                vacancy("international", "London, United Kingdom"),
                vacancy("unknown", "Unclassified"),
                vacancy("missing", None),
            ]
        )
        await writer.finish()

    asyncio.run(run())
    assert writer.received == 4
    assert writer.unchanged == 2
    assert writer.excluded_location == 1
    assert writer.excluded_freshness == 1
    persistence = writer.diagnostics()["persistence"]
    assert persistence["location_excluded"] == 1
    assert persistence["freshness_excluded"] == 1
    assert persisted_locations == [
        "Cape Town",
        "London, United Kingdom",
        "Unclassified",
        None,
    ]
