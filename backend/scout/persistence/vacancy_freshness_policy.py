from datetime import UTC, datetime, timedelta

MAX_VACANCY_AGE_DAYS = 35
FRESHNESS_SQL = (
    "((v.published_at IS NULL AND v.source_updated_at IS NULL) "
    "OR (v.published_at IS NOT NULL "
    "AND v.published_at > NOW() - INTERVAL '35 days') "
    "OR (v.source_updated_at IS NOT NULL "
    "AND v.source_updated_at > NOW() - INTERVAL '35 days'))"
)


def parse_source_date(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        text = value.strip()
        if not text:
            return None
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed


def is_vacancy_fresh(
    published_at: str | datetime | None,
    source_updated_at: str | datetime | None,
    now: datetime | None = None,
) -> bool:
    published = parse_source_date(published_at)
    updated = parse_source_date(source_updated_at)
    if published is None and updated is None:
        return True
    current = parse_source_date(now or datetime.now(UTC)) or datetime.now(UTC)
    cutoff = current - timedelta(days=MAX_VACANCY_AGE_DAYS)
    if published is not None and published > cutoff:
        return True
    return updated is not None and updated > cutoff
