-- Keep vacancies with no employer-reported update date for manual review.
-- Archive only active vacancies with a known update date older than 35 days.
UPDATE vacancies
SET archived_at = NOW(),
    archived_reason = 'Automatically archived: employer update date older than 35 days',
    updated_at = NOW()
WHERE status = 'active'
  AND archived_at IS NULL
  AND source_updated_at IS NOT NULL
  AND source_updated_at < NOW() - INTERVAL '35 days';
