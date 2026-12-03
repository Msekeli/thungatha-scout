from datetime import UTC, datetime, timedelta

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh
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

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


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
