from uuid import UUID

from scout.persistence.vacancy_freshness_policy import FRESHNESS_SQL


class VacancyRetentionOperations:
    def delete_expired_vacancies(self, source_id: UUID) -> int:
        result = self._connection.execute(
            f"DELETE FROM vacancies v WHERE v.source_id = %s AND NOT ({FRESHNESS_SQL})",
            (source_id,),
        )
        return result.rowcount
