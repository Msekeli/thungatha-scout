ALTER TABLE vacancies DROP CONSTRAINT vacancies_status_check;

ALTER TABLE vacancies ADD CONSTRAINT vacancies_status_check
CHECK (status IN (
    'active', 'possibly_expired', 'expired', 'removed',
    'unavailable', 'needs_review', 'excluded_location'
));
