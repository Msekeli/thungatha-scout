from datetime import datetime, timedelta, timezone

from scout.persistence.vacancy_freshness_policy import is_vacancy_fresh

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)
DISCOVERED = NOW - timedelta(days=1)


def test_recent_publication_qualifies_without_update_date() -> None:
    assert is_vacancy_fresh(NOW - timedelta(days=29), None, DISCOVERED, NOW)


def test_recent_update_overrides_old_publication_date() -> None:
    assert is_vacancy_fresh(
        NOW - timedelta(days=365), NOW - timedelta(days=5), DISCOVERED, NOW
    )


def test_latest_employer_date_controls_expiry() -> None:
    assert not is_vacancy_fresh(
        NOW - timedelta(days=40), NOW - timedelta(days=36), DISCOVERED, NOW
    )


def test_missing_employer_dates_use_immutable_discovery_date() -> None:
    assert is_vacancy_fresh(None, None, NOW - timedelta(days=34), NOW)
    assert not is_vacancy_fresh(None, None, NOW - timedelta(days=36), NOW)


def test_exactly_35_days_is_still_eligible() -> None:
    assert is_vacancy_fresh(NOW - timedelta(days=35), None, DISCOVERED, NOW)


def test_recent_publication_is_not_made_stale_by_old_update() -> None:
    assert is_vacancy_fresh(
        NOW - timedelta(days=3), NOW - timedelta(days=90), DISCOVERED, NOW
    )
