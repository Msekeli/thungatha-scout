from datetime import datetime, timedelta, timezone

from scout.persistence.vacancy_ingestion_operations import (
    is_eligible_by_update_date,
)


def test_missing_update_date_is_allowed() -> None:
    assert is_eligible_by_update_date(None)


def test_update_date_within_35_days_is_allowed() -> None:
    now = datetime(2026, 12, 2, tzinfo=timezone.utc)
    assert is_eligible_by_update_date(now - timedelta(days=34), now)


def test_update_date_older_than_35_days_is_rejected() -> None:
    now = datetime(2026, 12, 2, tzinfo=timezone.utc)
    assert not is_eligible_by_update_date(now - timedelta(days=36), now)


def test_update_date_exactly_35_days_old_is_allowed() -> None:
    now = datetime(2026, 12, 2, tzinfo=timezone.utc)
    assert is_eligible_by_update_date(now - timedelta(days=35), now)
