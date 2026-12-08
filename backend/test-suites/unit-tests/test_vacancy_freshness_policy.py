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


def test_recent_publication_date_is_primary_even_if_update_is_old():
    recent = NOW - timedelta(days=2)
    old = NOW - timedelta(days=90)
    assert effective_vacancy_date(recent, old, NOW) == recent
    assert is_vacancy_fresh(recent, old, NOW)


def test_old_publication_takes_precedence_over_recent_update_date():
    old = NOW - timedelta(days=90)
    recent = NOW - timedelta(days=2)
    assert effective_vacancy_date(old, recent, NOW) == old
    assert not is_vacancy_fresh(old, recent, NOW)


def test_old_publication_without_recent_update_remains_old():
    old = NOW - timedelta(days=90)
    older_update = NOW - timedelta(days=120)
    assert effective_vacancy_date(old, None, NOW) == old
    assert effective_vacancy_date(old, older_update, NOW) == old
    assert not is_vacancy_fresh(old, older_update, NOW)


def test_missing_publication_uses_update_date_when_available():
    recent = NOW - timedelta(days=2)
    assert effective_vacancy_date(None, recent, NOW) == recent
    assert is_vacancy_fresh(None, recent, NOW)


def test_missing_publication_with_old_update_remains_stale():
    old = NOW - timedelta(days=90)
    assert effective_vacancy_date(None, old, NOW) == old
    assert not is_vacancy_fresh(None, old, NOW)


def test_invalid_dates_fall_back_without_inventing_freshness():
    recent = NOW - timedelta(days=2)
    old = NOW - timedelta(days=90)
    assert effective_vacancy_date(recent, "invalid", NOW) == recent
    assert effective_vacancy_date(old, "invalid", NOW) == old
    assert not is_vacancy_fresh(old, "invalid", NOW)


def test_unknown_dates_are_admitted_and_classified():
    assert effective_vacancy_date(None, "invalid", NOW) is None
    assert effective_vacancy_date(None, None, NOW) is None
    assert is_vacancy_fresh(None, "invalid", NOW)
    assert parse_source_date("   ") is None


def test_naive_source_dates_are_treated_as_utc():
    value = datetime(2026, 12, 3, 12, 0)
    assert parse_source_date(value) == value.replace(tzinfo=UTC)
