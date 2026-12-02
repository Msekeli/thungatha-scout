import json
from dataclasses import asdict
from uuid import UUID

from psycopg.types.json import Jsonb

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import NormalizedVacancy


class CareerPageVacancyStagingRepository:
    def __init__(self, connection) -> None:
        self._connection = connection

    def add_batch(self, run_id: UUID, vacancies: list[NormalizedVacancy]) -> int:
        rows = [
            (run_id, item.external_job_id, Jsonb(asdict(item), dumps=_json_dumps))
            for item in vacancies
        ]
        if not rows:
            return 0
        cursor = self._connection.executemany(
            "INSERT INTO career_page_vacancy_staging "
            "(extraction_run_id, external_job_id, vacancy_payload) "
            "VALUES (%s, %s, %s) ON CONFLICT DO NOTHING RETURNING id",
            rows,
        )
        return cursor.rowcount

    def read_after(self, run_id: UUID, after_id: int, limit: int) -> list[dict]:
        return self._connection.execute(
            "SELECT id, vacancy_payload FROM career_page_vacancy_staging "
            "WHERE extraction_run_id = %s AND id > %s ORDER BY id LIMIT %s",
            (run_id, after_id, limit),
        ).fetchall()

    def delete_run(self, run_id: UUID) -> None:
        self._connection.execute(
            "DELETE FROM career_page_vacancy_staging WHERE extraction_run_id = %s",
            (run_id,),
        )

    def delete_expired(self) -> None:
        self._connection.execute(
            "DELETE FROM career_page_vacancy_staging "
            "WHERE created_at < NOW() - INTERVAL '7 days'"
        )


def _json_dumps(value) -> str:
    return json.dumps(value, default=str)


def normalized_vacancy(payload: dict) -> NormalizedVacancy:
    return NormalizedVacancy(**payload)
