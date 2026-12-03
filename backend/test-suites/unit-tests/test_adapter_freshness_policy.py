import json
from datetime import UTC, datetime, timedelta

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.vacancy_ingestion.adapters.greenhouse.greenhouse_vacancy_mapper import (
    map_greenhouse_job,
)
from scout.vacancy_ingestion.crawling.career_page_fingerprint import parse_job_postings

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def test_greenhouse_and_career_page_dates_follow_freshness_policy() -> None:
    recent = (NOW - timedelta(days=4)).isoformat()
    old = (NOW - timedelta(days=50)).isoformat()
    gh_old_publication = map_greenhouse_job(
        {
            "id": 1,
            "title": "Engineer",
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
            "first_published": old,
            "updated_at": recent,
        }
    )
    gh_undated = map_greenhouse_job(
        {
            "id": 2,
            "title": "Analyst",
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/2",
        }
    )
    cp_script = json.dumps(
        {
            "@type": "JobPosting",
            "title": "Designer",
            "url": "https://acme.example/jobs/3",
            "datePosted": old,
            "dateModified": old,
        }
    )
    cp_old = parse_job_postings([cp_script], "https://acme.example/careers")[0]
    assert not is_vacancy_fresh(
        gh_old_publication.published_at, gh_old_publication.source_updated_at, NOW
    )
    assert is_vacancy_fresh(gh_undated.published_at, gh_undated.source_updated_at, NOW)
    assert not is_vacancy_fresh(cp_old.published_at, cp_old.source_updated_at, NOW)
