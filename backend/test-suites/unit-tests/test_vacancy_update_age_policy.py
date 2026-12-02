from datetime import datetime, timedelta, timezone

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


def test_both_employer_dates_within_35_days_qualify() -> None:
    assert is_vacancy_fresh(NOW - timedelta(days=34), NOW - timedelta(days=2), NOW)


def test_missing_publication_date_is_rejected() -> None:
    assert not is_vacancy_fresh(None, NOW - timedelta(days=2), NOW)


def test_missing_update_date_is_rejected() -> None:
    assert not is_vacancy_fresh(NOW - timedelta(days=2), None, NOW)


def test_old_publication_is_rejected_even_if_recently_updated() -> None:
    assert not is_vacancy_fresh(
        NOW - timedelta(days=60), NOW - timedelta(days=5), NOW
    )


def test_old_update_is_rejected_even_if_recently_published() -> None:
    assert not is_vacancy_fresh(
        NOW - timedelta(days=5), NOW - timedelta(days=60), NOW
    )


def test_exactly_35_days_is_eligible_for_both_dates() -> None:
    assert is_vacancy_fresh(
        NOW - timedelta(days=35), NOW - timedelta(days=35), NOW
    )


def test_date_older_than_35_days_is_rejected() -> None:
    assert not is_vacancy_fresh(
        NOW - timedelta(days=36), NOW - timedelta(days=1), NOW
    )
