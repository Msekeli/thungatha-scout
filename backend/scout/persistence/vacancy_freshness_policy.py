from datetime import datetime, timedelta, timezone

MAX_VACANCY_AGE_DAYS = 35
FRESHNESS_SQL = (
    "v.published_at IS NOT NULL AND v.source_updated_at IS NOT NULL "
    "AND v.published_at >= NOW() - INTERVAL '35 days' "
    "AND v.source_updated_at >= NOW() - INTERVAL '35 days'"
)


def parse_source_date(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    parsed = (
        value
        if isinstance(value, datetime)
        else datetime.fromisoformat(value.replace("Z", "+00:00"))
    )
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def is_vacancy_fresh(
    published_at: str | datetime | None,
    source_updated_at: str | datetime | None,
    now: datetime | None = None,
) -> bool:
    published = parse_source_date(published_at)
    updated = parse_source_date(source_updated_at)
    if published is None or updated is None:
        return False
    current = parse_source_date(now or datetime.now(timezone.utc))
    cutoff = current - timedelta(days=MAX_VACANCY_AGE_DAYS)
    return published >= cutoff and updated >= cutoff
