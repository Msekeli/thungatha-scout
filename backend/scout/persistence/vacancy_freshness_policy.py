from datetime import datetime, timedelta, timezone

MAX_VACANCY_AGE_DAYS = 35
EMPLOYER_DATE_SQL = "GREATEST(v.published_at, v.source_updated_at)"
EFFECTIVE_DATE_SQL = f"COALESCE({EMPLOYER_DATE_SQL}, v.first_seen_at)"
FRESHNESS_SQL = (
    f"{EFFECTIVE_DATE_SQL} >= NOW() - INTERVAL '{MAX_VACANCY_AGE_DAYS} days'"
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


def effective_vacancy_date(
    published_at: str | datetime | None,
    source_updated_at: str | datetime | None,
    first_seen_at: datetime,
) -> datetime:
    employer_dates = [
        date
        for date in (
            parse_source_date(published_at),
            parse_source_date(source_updated_at),
        )
        if date is not None
    ]
    if employer_dates:
        return max(employer_dates)
    return parse_source_date(first_seen_at)


def is_vacancy_fresh(
    published_at: str | datetime | None,
    source_updated_at: str | datetime | None,
    first_seen_at: datetime,
    now: datetime | None = None,
) -> bool:
    current = parse_source_date(now or datetime.now(timezone.utc))
    deadline = effective_vacancy_date(
        published_at, source_updated_at, first_seen_at
    ) + timedelta(days=MAX_VACANCY_AGE_DAYS)
    return deadline >= current
