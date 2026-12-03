import json
from datetime import UTC, datetime, timedelta

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
from scout.vacancy_ingestion.adapters.greenhouse.greenhouse_vacancy_mapper import (
    map_greenhouse_job,
)
from scout.vacancy_ingestion.adapters.lever.lever_vacancy_mapper import (
    map_lever_posting,
)
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_vacancy_mapper import (
    map_teamtailor_job,
)
from scout.vacancy_ingestion.adapters.workable.workable_job_mapper import (
    map_workable_job,
)
from scout.vacancy_ingestion.adapters.workday.workday_vacancy_mapper import (
    map_workday_vacancy,
)
from scout.vacancy_ingestion.crawling.career_page_fingerprint import parse_job_postings

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def test_greenhouse_and_career_page_dates_follow_freshness_policy() -> None:
    recent = (NOW - timedelta(days=4)).isoformat()
    old = (NOW - timedelta(days=50)).isoformat()
    gh_rescued = map_greenhouse_job(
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
    assert is_vacancy_fresh(gh_rescued.published_at, gh_rescued.source_updated_at, NOW)
    assert is_vacancy_fresh(gh_undated.published_at, gh_undated.source_updated_at, NOW)
    assert not is_vacancy_fresh(cp_old.published_at, cp_old.source_updated_at, NOW)


def test_lever_teamtailor_workable_and_workday_follow_freshness_policy() -> None:
    recent_day = (NOW - timedelta(days=3)).date().isoformat()
    old_day = (NOW - timedelta(days=45)).date().isoformat()
    lever_job = map_lever_posting(
        {
            "id": "lv-1",
            "text": "Dev",
            "applyUrl": "https://jobs.lever.co/acme/1/apply",
            "hostedUrl": "https://jobs.lever.co/acme/1",
        }
    )
    tt_fresh = map_teamtailor_job(
        {
            "guid": "tt-1",
            "title": "Dev",
            "link": "https://acme.teamtailor.com/jobs/1",
            "pubDate": "Tue, 01 Dec 2026 10:00:00 GMT",
        }
    )
    wk_fresh = map_workable_job(
        {
            "shortcode": "WK1",
            "title": "Dev",
            "url": "https://apply.workable.com/acme/j/WK1",
            "published_on": recent_day,
        }
    )
    wd_old = map_workday_vacancy(
        {"externalPath": "/job/Cape-Town/Dev_1"},
        {"jobPostingInfo": {"title": "Dev", "startDate": old_day}},
        "acme.wd3.myworkdayjobs.com",
        "acme",
    )
    wd_undated = map_workday_vacancy(
        {"externalPath": "/job/Cape-Town/Dev_2"},
        {"jobPostingInfo": {"title": "Dev", "startDate": "Posted Today"}},
        "acme.wd3.myworkdayjobs.com",
        "acme",
    )
    for vacancy in (lever_job, tt_fresh, wk_fresh, wd_undated):
        assert is_vacancy_fresh(vacancy.published_at, vacancy.source_updated_at, NOW)
    assert not is_vacancy_fresh(wd_old.published_at, wd_old.source_updated_at, NOW)
