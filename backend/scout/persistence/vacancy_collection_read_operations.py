from typing import Any
from uuid import UUID

from scout.persistence.vacancy_freshness_policy import (
    EFFECTIVE_VACANCY_DATE_SQL,
    FRESHNESS_SQL,
)


class VacancyCollectionReadOperations:
    def list_for_employer(
        self, employer_id: UUID, limit: int = 200, offset: int = 0
    ) -> list[dict[str, Any]]:
        return self._list_active(employer_id, limit, offset)

    def list_all(self, limit: int = 200, offset: int = 0) -> list[dict[str, Any]]:
        return self._list_active(None, limit, offset)

    def _list_active(
        self, employer_id: UUID | None, limit: int, offset: int
    ) -> list[dict[str, Any]]:
        employer_filter = " AND v.employer_id = %s" if employer_id else ""
        parameters: list[Any] = [employer_id] if employer_id else []
        parameters.extend((limit, offset))
        return self._connection.execute(
            f"""
            SELECT v.id, v.employer_id, v.source_id, v.external_job_id,
                   v.title, v.location_text, v.department, v.office,
                   v.source_url, v.application_url, v.published_at,
                   v.source_updated_at, v.first_seen_at, v.last_seen_at,
                   v.last_checked_at, v.status, v.created_at, v.updated_at,
                   v.archived_at, v.archived_reason,
                   s.adapter_key, e.name AS employer_name,
                   e.website_url AS employer_website_url,
                   s.employer_careers_url, e.logo_url AS employer_logo_url,
                   e.logo_source_url AS employer_logo_source_url,
                   e.logo_type AS employer_logo_type
            FROM vacancies v JOIN employer_sources s ON s.id = v.source_id
            JOIN employers e ON e.id = v.employer_id
            WHERE v.status = 'active' AND v.archived_at IS NULL
              AND ({FRESHNESS_SQL}) {employer_filter}
            ORDER BY {EFFECTIVE_VACANCY_DATE_SQL} DESC NULLS LAST,
                     v.created_at DESC
            LIMIT %s OFFSET %s
            """,
            parameters,
        ).fetchall()
