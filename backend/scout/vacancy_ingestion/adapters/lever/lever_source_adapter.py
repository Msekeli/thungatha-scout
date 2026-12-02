from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import httpx

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult
from scout.vacancy_ingestion.adapters.lever.lever_postings_client import (
    LeverPostingsClient,
)
from scout.vacancy_ingestion.adapters.lever.lever_vacancy_mapper import (
    map_lever_posting,
)


class LeverSourceAdapter:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = LeverPostingsClient(client)

    async def retrieve(self, source_config: Mapping[str, Any]) -> ATSAdapterResult:
        batches = []
        result = await self.retrieve_stream(
            source_config, lambda batch: _append(batches, batch)
        )
        vacancies = [vacancy for batch in batches for vacancy in batch]
        return replace(result, vacancies=vacancies)

    async def retrieve_stream(self, source_config, on_batch) -> ATSAdapterResult:
        slug, region = source_config.get("slug"), source_config.get("region")
        if not isinstance(slug, str) or not isinstance(region, str):
            raise TypeError(
                "Lever source configuration requires string slug and region."
            )
        mapping_errors = 0
        emitted = 0

        async def map_page(jobs):
            nonlocal mapping_errors, emitted
            vacancies = []
            for job in jobs:
                try:
                    vacancies.append(map_lever_posting(job))
                except (KeyError, TypeError, ValueError):
                    mapping_errors += 1
            if vacancies:
                emitted += len(vacancies)
                await on_batch(vacancies)

        result = await self._client.retrieve_stream(slug, region, map_page)
        outcome, complete, detail = result.outcome, result.complete, result.detail
        if mapping_errors:
            if outcome in {"success", "empty"}:
                outcome = "partial"
            complete, detail = (
                False,
                f"{mapping_errors} Lever postings failed normalization.",
            )
        return ATSAdapterResult(
            outcome, [], result.pages_fetched, complete, detail, emitted
        )

    async def close(self) -> None:
        await self._client.close()


async def _append(batches, batch):
    batches.append(batch)
