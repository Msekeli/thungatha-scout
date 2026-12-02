from collections.abc import Callable
from dataclasses import replace
from typing import Any
from uuid import UUID

from psycopg.connection import Connection

from scout.vacancy_ingestion.career_page_observation_persistence import (
    persist_crawl_observations,
)
from scout.vacancy_ingestion.career_page_source_matching import match_existing_source
from scout.vacancy_ingestion.career_page_source_dispatch import dispatch_existing_source
from scout.vacancy_ingestion.career_page_staged_vacancy_persistence import (
    finish_crawl_run,
    persist_staged_crawl,
)
from scout.vacancy_ingestion.career_page_vacancy_persistence import finish_crawl_run
from scout.vacancy_ingestion.career_page_vacancy_staging_repository import (
    CareerPageVacancyStagingRepository,
)
from scout.vacancy_ingestion.extraction_source_eligibility import get_extraction_source
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapter
from scout.vacancy_ingestion.crawling.career_page_crawler import CareerPageCrawler
from scout.persistence.database_connection import get_database_connection
from scout.persistence.employer_source_repository import EmployerSourceRepository
from scout.persistence.extraction_run_repository import ExtractionRunRepository


class CareerPageExtractionService:
    def __init__(
        self,
        connection_factory: Callable[[], Connection] | None = None,
        adapter_factories: dict[str, Callable[[], ATSAdapter]] | None = None,
        crawler_factory: Callable[[], CareerPageCrawler] | None = None,
    ) -> None:
        self._connection_factory = connection_factory or get_database_connection
        self._adapter_factories = adapter_factories
        self._crawler_factory = crawler_factory or CareerPageCrawler

    async def extract_source(
        self,
        source_id: UUID,
        batch_id: UUID | None = None,
        batch_source_id: UUID | None = None,
    ) -> dict[str, Any]:
        with self._connection_factory() as connection:
            repository = EmployerSourceRepository(connection)
            source = get_extraction_source(repository, source_id, batch_id)
            sources = repository.list_for_employer(source["employer_id"])
        with self._connection_factory() as connection, connection.transaction():
            CareerPageVacancyStagingRepository(connection).delete_expired()
            run_id = ExtractionRunRepository(connection).create(
                source_id, batch_id, batch_source_id
            )
        try:
            duplicate_detected = False

            async def stage_batch(vacancies):
                nonlocal duplicate_detected
                with self._connection_factory() as connection, connection.transaction():
                    inserted = CareerPageVacancyStagingRepository(connection).add_batch(
                        run_id, vacancies
                    )
                    duplicate_detected = duplicate_detected or inserted != len(
                        vacancies
                    )

            result = await self._crawler_factory().crawl(
                source["adapter_config"].get("start_url") or source["source_url"],
                on_batch=stage_batch,
            )
            if duplicate_detected:
                result = replace(
                    result,
                    complete=False,
                    detail="Duplicate vacancy identifiers were found across crawl pages.",
                )
            persist_crawl_observations(self._connection_factory, source_id, result)
            match = match_existing_source(sources, result.observations)
            if match:
                return await dispatch_existing_source(
                    self._connection_factory,
                    self._adapter_factories,
                    match,
                    run_id,
                    batch_id,
                    batch_source_id,
                )
            detected = next(
                (
                    page.platform_key
                    for page in result.observations
                    if page.platform_key
                ),
                None,
            )
            if detected:
                return finish_crawl_run(
                    self._connection_factory,
                    run_id,
                    "not_found",
                    f"Detected {detected}, but no matching registered source exists.",
                )
            return await persist_staged_crawl(
                self._connection_factory, source, source_id, run_id, result
            )
        except Exception as error:
            return finish_crawl_run(
                self._connection_factory,
                run_id,
                "transient_failure",
                f"Crawl failed ({type(error).__name__}).",
            )
