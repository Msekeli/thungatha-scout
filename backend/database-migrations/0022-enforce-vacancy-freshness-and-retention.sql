-- Permanently remove vacancies missing either employer date or older than 35 days.
DELETE FROM vacancies
WHERE published_at IS NULL
   OR source_updated_at IS NULL
   OR published_at < NOW() - INTERVAL '35 days'
   OR source_updated_at < NOW() - INTERVAL '35 days';
