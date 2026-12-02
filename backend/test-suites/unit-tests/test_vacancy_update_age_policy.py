from datetime import datetime, timedelta, timezone

from scout.persistence.vacancy_ingestion_operations import (
    is_eligible_by_update_date,
)


def test_missing_update_date_is_allowed() -> None:
    assert is_eligible_by_update_date(None)


def test_update_date_within_35_days_is_allowed() -> None:
    updated_at = datetime.now(timezone.utc) - timedelta(days=34)
    assert is_eligible_by_update_date(updated_at)


def test_update_date_older_than_35_days_is_rejected() -> None:
    updated_at = datetime.now(timezone.utc) - timedelta(days=36)
    assert not is_eligible_by_update_date(updated_at)


def test_update_date_exactly_35_days_old_is_allowed() -> None:
    updated_at = datetime.now(timezone.utc) - timedelta(days=35)
    assert is_eligible_by_update_date(updated_at)
