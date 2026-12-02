-- Permanently remove vacancies beyond the employer-date or Scout fallback limit.
-- GREATEST uses whichever employer date is available, preferring the latest.
-- first_seen_at is only the retention fallback when both employer dates are absent.
DELETE FROM vacancies
WHERE COALESCE(
    GREATEST(published_at, source_updated_at), first_seen_at
) < NOW() - INTERVAL '35 days';
