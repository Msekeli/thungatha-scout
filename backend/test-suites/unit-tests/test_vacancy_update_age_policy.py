from datetime import UTC, datetime, timedelta

from scout.persistence.vacancy_freshness_policy import (
    FRESHNESS_SQL,
    is_vacancy_fresh,
    parse_source_date,
)
from scout.persistence.vacancy_metrics_read_operations import (
    VacancyMetricsReadOperations,
)
from scout.persistence.vacancy_page_read_operations import AGE_FILTERS

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def test_fresh_published_date_qualifies_regardless_of_update_date() -> None:
    recent = NOW - timedelta(days=10)
    assert is_vacancy_fresh(recent, None, NOW)
    assert is_vacancy_fresh(recent, NOW - timedelta(days=2), NOW)
    assert is_vacancy_fresh(recent, NOW - timedelta(days=60), NOW)


def test_old_published_date_requires_fresh_update_date() -> None:
    old = NOW - timedelta(days=60)
    assert is_vacancy_fresh(old, NOW - timedelta(days=5), NOW)
    assert not is_vacancy_fresh(old, NOW - timedelta(days=40), NOW)
    assert not is_vacancy_fresh(old, None, NOW)


def test_missing_published_date_uses_update_date_or_retains_undated() -> None:
    assert is_vacancy_fresh(None, NOW - timedelta(days=5), NOW)
    assert not is_vacancy_fresh(None, NOW - timedelta(days=36), NOW)
    assert is_vacancy_fresh(None, None, NOW)


def test_thirty_five_days_or_older_is_excluded() -> None:
    exactly_35 = NOW - timedelta(days=35)
    just_under_35 = NOW - timedelta(days=35) + timedelta(minutes=1)
    assert not is_vacancy_fresh(exactly_35, None, NOW)
    assert not is_vacancy_fresh(None, exactly_35, NOW)
    assert not is_vacancy_fresh(exactly_35, exactly_35, NOW)
    assert is_vacancy_fresh(just_under_35, None, NOW)
    assert is_vacancy_fresh(NOW - timedelta(days=50), just_under_35, NOW)


def test_unparseable_date_strings_fall_back_safely() -> None:
    assert parse_source_date("") is None
    assert parse_source_date("Posted Today") is None
    assert is_vacancy_fresh("Posted Today", None, NOW)


def test_sql_freshness_matches_python_rules_and_metrics_avoid_global_delete() -> None:
    assert "v.published_at IS NULL AND v.source_updated_at IS NULL" in FRESHNESS_SQL
    assert "v.published_at IS NOT NULL AND v.published_at >" in FRESHNESS_SQL
    assert "v.source_updated_at IS NOT NULL AND v.source_updated_at >" in FRESHNESS_SQL
    assert ">=" not in FRESHNESS_SQL
    assert (
        AGE_FILTERS["undated"]
        == "v.published_at IS NULL AND v.source_updated_at IS NULL"
    )

    queries: list[str] = []

    class FakeResult:
        def fetchone(self):
            return {
                "total_active": 1,
                "companies_total": 1,
                "new_last_24_hours": 1,
                "fresh_vacancies": 0,
                "recent_vacancies": 0,
                "aging_vacancies": 0,
                "stale_vacancies": 0,
                "undated_vacancies": 1,
            }

    class FakeConnection:
        def execute(self, query, parameters=None):
            queries.append(query)
            return FakeResult()

    metrics = VacancyMetricsReadOperations()
    metrics._connection = FakeConnection()
    result = metrics.get_dashboard_metrics()
    assert result["undated_vacancies"] == 1
    assert all("DELETE" not in query.upper() for query in queries)
    assert FRESHNESS_SQL in queries[0]
    assert "0 AS undated_vacancies" not in queries[0]
