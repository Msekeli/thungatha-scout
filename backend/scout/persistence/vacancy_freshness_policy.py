from datetime import UTC, datetime, timedelta

MAX_VACANCY_AGE_DAYS = 35
EFFECTIVE_VACANCY_DATE_SQL = (
    "CASE "
    "WHEN v.published_at IS NULL THEN v.source_updated_at "
    "WHEN v.published_at >= NOW() - INTERVAL '35 days' THEN v.published_at "
    "ELSE COALESCE(v.source_updated_at, v.published_at) "
    "END"
)
FRESHNESS_SQL = (
    f"({EFFECTIVE_VACANCY_DATE_SQL} IS NULL OR "
    f"{EFFECTIVE_VACANCY_DATE_SQL} >= NOW() "
    f"- INTERVAL '{MAX_VACANCY_AGE_DAYS} days')"
)


def parse_source_date(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return None
    else:
        return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed


def effective_vacancy_date(
    published_at: str | datetime | None,
    source_updated_at: str | datetime | None,
    now: datetime | None = None,
) -> datetime | None:
    published = parse_source_date(published_at)
    updated = parse_source_date(source_updated_at)
    if published is None:
        return updated
    current = parse_source_date(now or datetime.now(UTC)) or datetime.now(UTC)
    cutoff = current - timedelta(days=MAX_VACANCY_AGE_DAYS)
    if published >= cutoff:
        return published
    return updated or published


def is_vacancy_fresh(
    published_at: str | datetime | None,
    source_updated_at: str | datetime | None,
    now: datetime | None = None,
) -> bool:
    effective_date = effective_vacancy_date(published_at, source_updated_at, now)
    if effective_date is None:
        return True
    current = parse_source_date(now or datetime.now(UTC)) or datetime.now(UTC)
    cutoff = current - timedelta(days=MAX_VACANCY_AGE_DAYS)
    return effective_date >= cutoff
