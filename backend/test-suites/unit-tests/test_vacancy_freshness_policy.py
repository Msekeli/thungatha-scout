from datetime import UTC, datetime, timedelta

from scout.persistence.vacancy_freshness_policy import (
    effective_vacancy_date,
    is_vacancy_fresh,
    parse_source_date,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


def test_exactly_35_days_old_is_included_and_older_is_excluded():
    boundary = NOW - timedelta(days=35)
    assert is_vacancy_fresh(boundary, None, NOW)
    assert not is_vacancy_fresh(boundary - timedelta(microseconds=1), None, NOW)


def test_valid_published_date_takes_precedence_over_newer_update():
    old = NOW - timedelta(days=36)
    recent = NOW - timedelta(days=2)
    assert not is_vacancy_fresh(old, recent, NOW)


def test_invalid_or_missing_published_date_falls_back_to_source_update():
    recent = NOW - timedelta(days=2)
    old = NOW - timedelta(days=36)
    assert effective_vacancy_date("not-a-date", recent) == recent
    assert is_vacancy_fresh("not-a-date", recent, NOW)
    assert not is_vacancy_fresh("", old, NOW)


def test_unknown_dates_are_admitted_and_classified():
    assert effective_vacancy_date(None, "invalid") is None
    assert effective_vacancy_date(None, None) is None
    assert is_vacancy_fresh(None, "invalid", NOW)
    assert parse_source_date("   ") is None


def test_naive_source_dates_are_treated_as_utc():
    value = datetime(2026, 12, 3, 12, 0)
    assert parse_source_date(value) == value.replace(tzinfo=UTC)
