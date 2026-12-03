from scout.persistence.vacancy_freshness_policy import FRESHNESS_SQL


class VacancyMetricsReadOperations:
    def get_dashboard_metrics(self) -> dict[str, int]:
        row = self._connection.execute(
            f"""
            SELECT COUNT(*) AS total_active,
                (SELECT COUNT(*) FROM employers) AS companies_total,
                COUNT(*) FILTER (WHERE v.first_seen_at >= NOW() - INTERVAL '24 hours')
                    AS new_last_24_hours,
                COUNT(*) FILTER (WHERE GREATEST(v.published_at, v.source_updated_at)
                    > NOW() - INTERVAL '8 days') AS fresh_vacancies,
                COUNT(*) FILTER (WHERE GREATEST(v.published_at, v.source_updated_at)
                    <= NOW() - INTERVAL '8 days'
                    AND GREATEST(v.published_at, v.source_updated_at)
                    > NOW() - INTERVAL '15 days') AS recent_vacancies,
                COUNT(*) FILTER (WHERE GREATEST(v.published_at, v.source_updated_at)
                    <= NOW() - INTERVAL '15 days'
                    AND GREATEST(v.published_at, v.source_updated_at)
                    >= NOW() - INTERVAL '31 days') AS aging_vacancies,
                COUNT(*) FILTER (WHERE GREATEST(v.published_at, v.source_updated_at)
                    < NOW() - INTERVAL '31 days') AS stale_vacancies,
                COUNT(*) FILTER (
                    WHERE v.published_at IS NULL AND v.source_updated_at IS NULL
                ) AS undated_vacancies
            FROM vacancies v
            WHERE v.status = 'active' AND v.archived_at IS NULL
              AND ({FRESHNESS_SQL})
            """
        ).fetchone()
        keys = (
            "total_active",
            "companies_total",
            "new_last_24_hours",
            "fresh_vacancies",
            "recent_vacancies",
            "aging_vacancies",
            "stale_vacancies",
            "undated_vacancies",
        )
        return {key: row[key] for key in keys}
