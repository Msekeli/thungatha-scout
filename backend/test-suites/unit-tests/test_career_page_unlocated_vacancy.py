from uuid import uuid4

import pytest
from test_career_page_vacancy_persistence import _factory, _result

from scout.vacancy_ingestion import career_page_vacancy_persistence as vacancies


@pytest.mark.parametrize(
    "location",
    [
        "Cape Town, South Africa",
        "London, United Kingdom",
        "Unknown",
        "Unclassified",
        None,
        "",
    ],
)
def test_career_page_passes_every_location_to_shared_persistence(monkeypatch, location):
    persisted = []

    class VacancyStore:
        def __init__(self, connection):
            pass

        def upsert_batch(self, _employer, _source, _url, vacancies, **_kwargs):
            persisted.extend(vacancies)
            return len(vacancies), 0

    class RunStore:
        def __init__(self, connection):
            pass

        def finish(self, *args, **_kwargs):
            return {
                "outcome": args[1],
                "complete": args[5],
                "received": args[2],
            }

    monkeypatch.setattr(vacancies, "VacancyRepository", VacancyStore)
    monkeypatch.setattr(vacancies, "ExtractionRunRepository", RunStore)
    outcome = vacancies.persist_crawl_vacancies(
        _factory(),
        {"employer_id": uuid4(), "source_url": "https://employer.example/careers"},
        uuid4(),
        uuid4(),
        _result(True, location=location),
    )
    assert len(persisted) == 1
    assert persisted[0].location_text == location
    assert outcome == {"outcome": "success", "complete": True, "received": 1}
