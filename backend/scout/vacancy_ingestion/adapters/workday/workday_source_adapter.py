import asyncio
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult
from scout.vacancy_ingestion.adapters.workday.workday_cxs_client import WorkdayCxsClient
from scout.vacancy_ingestion.adapters.workday.workday_vacancy_mapper import (
    map_workday_vacancy,
)


class WorkdaySourceAdapter:
    def __init__(self, client: WorkdayCxsClient | None = None) -> None:
        self._client = client or WorkdayCxsClient()

    async def close(self) -> None:
        await self._client.close()

    async def retrieve(self, source_config: Mapping[str, Any]) -> ATSAdapterResult:
        batches = []
        result = await self.retrieve_stream(
            source_config, lambda batch: _append(batches, batch)
        )
        return replace(result, vacancies=[item for batch in batches for item in batch])

    async def retrieve_stream(self, source_config, on_batch) -> ATSAdapterResult:
        listing = await self._client.list_jobs(source_config)
        host = f"{source_config['host_prefix']}.myworkdayjobs.com"
        site, locale = source_config["site"], source_config.get("locale", "en-US")
        errors, failures, seen_ids = [], [], set()
        for offset in range(0, len(listing.postings), 20):
            jobs = listing.postings[offset : offset + 20]
            results = await asyncio.gather(
                *[
                    _retrieve_one(self._client, source_config, job, host, site, locale)
                    for job in jobs
                ]
            )
            vacancies = []
            for vacancy, error, failure in results:
                if error:
                    errors.append(error)
                    if failure in {"blocked", "rate_limited", "transient_failure"}:
                        failures.append(failure)
                elif vacancy.external_job_id in seen_ids:
                    errors.append("Duplicate Workday vacancy identifier.")
                else:
                    seen_ids.add(vacancy.external_job_id)
                    vacancies.append(vacancy)
            if vacancies:
                await on_batch(vacancies)
        complete = listing.complete and not errors
        outcome = failures[0] if failures else listing.outcome
        if errors and outcome in {"success", "empty"}:
            outcome = "partial"
        detail = listing.detail or (
            f"{len(errors)} Workday postings could not be normalized or detailed."
            if errors
            else None
        )
        return ATSAdapterResult(
            outcome, [], listing.pages_fetched, complete, detail, listing.total
        )


async def _retrieve_one(client, config, job, host, site, locale):
    path = job.get("externalPath")
    if not isinstance(path, str):
        return None, "Missing externalPath.", "malformed"
    detail = await client.get_detail(config, path)
    if detail.posting is None:
        return None, detail.detail, detail.outcome
    try:
        vacancy = map_workday_vacancy(job, detail.posting, host, site, locale)
        if not vacancy.description:
            return None, "Missing job description.", "malformed"
        return vacancy, None, None
    except (KeyError, TypeError, ValueError) as error:
        return None, str(error), "malformed"


async def _append(batches, batch):
    batches.append(batch)
