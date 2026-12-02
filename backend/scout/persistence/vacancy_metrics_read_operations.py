from scout.persistence.vacancy_freshness_policy import EFFECTIVE_DATE_SQL, FRESHNESS_SQL


class VacancyMetricsReadOperations:
    def get_dashboard_metrics(self) -> dict[str, int]:
        self._connection.execute(
            """
            DELETE FROM vacancies
            WHERE COALESCE(
                GREATEST(published_at, source_updated_at), first_seen_at
            ) < NOW() - INTERVAL '35 days'
            """
        )
        row = self._connection.execute(
            f"""
            SELECT COUNT(*) AS total_active,
                (SELECT COUNT(*) FROM employers) AS companies_total,
                COUNT(*) FILTER (WHERE first_seen_at >= NOW() - INTERVAL '24 hours')
                    AS new_last_24_hours,
                COUNT(*) FILTER (WHERE {EFFECTIVE_DATE_SQL}
                    > NOW() - INTERVAL '8 days') AS fresh_vacancies,
                COUNT(*) FILTER (WHERE {EFFECTIVE_DATE_SQL}
                    <= NOW() - INTERVAL '8 days'
                    AND {EFFECTIVE_DATE_SQL} > NOW() - INTERVAL '15 days')
                    AS recent_vacancies,
                COUNT(*) FILTER (WHERE {EFFECTIVE_DATE_SQL}
                    <= NOW() - INTERVAL '15 days'
                    AND {EFFECTIVE_DATE_SQL} >= NOW() - INTERVAL '31 days')
                    AS aging_vacancies,
                COUNT(*) FILTER (WHERE {EFFECTIVE_DATE_SQL}
                    < NOW() - INTERVAL '31 days') AS stale_vacancies,
                COUNT(*) FILTER (WHERE source_updated_at IS NULL
                    AND published_at IS NULL) AS undated_vacancies
            FROM vacancies
            WHERE status = 'active' AND archived_at IS NULL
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
