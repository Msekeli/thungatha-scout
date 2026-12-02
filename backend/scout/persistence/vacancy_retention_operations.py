from typing import Any


class VacancyRetentionOperations:
    def delete_expired_vacancies(self) -> int:
        result = self._connection.execute(
            """
            DELETE FROM vacancies
            WHERE COALESCE(
                GREATEST(published_at, source_updated_at), first_seen_at
            ) < NOW() - INTERVAL '35 days'
            """
        )
        return result.rowcount
