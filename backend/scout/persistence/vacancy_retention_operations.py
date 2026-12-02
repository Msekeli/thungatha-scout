from typing import Any

from scout.persistence.vacancy_freshness_policy import FRESHNESS_SQL


class VacancyRetentionOperations:
    def delete_expired_vacancies(self) -> int:
        result = self._connection.execute(
            f"DELETE FROM vacancies v WHERE NOT ({FRESHNESS_SQL})"
        )
        return result.rowcount
