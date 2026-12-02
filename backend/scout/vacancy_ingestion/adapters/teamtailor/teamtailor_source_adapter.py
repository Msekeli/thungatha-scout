from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import httpx

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_feed_client import (
    TeamtailorFeedClient,
)
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_url_parser import (
    parse_teamtailor_careers_url,
)
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_vacancy_mapper import (
    map_teamtailor_job,
)


class TeamtailorSourceAdapter:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = TeamtailorFeedClient(client)
        self.channel_title: str | None = None

    async def retrieve(self, source_config: Mapping[str, Any]) -> ATSAdapterResult:
        batches = []
        result = await self.retrieve_stream(
            source_config, lambda batch: _append(batches, batch)
        )
        return replace(result, vacancies=[item for batch in batches for item in batch])

    async def retrieve_stream(self, source_config, on_batch) -> ATSAdapterResult:
        careers_url = source_config.get("careers_url")
        if not isinstance(careers_url, str):
            raise ValueError("Teamtailor source configuration requires careers_url.")
        config, feed_url = parse_teamtailor_careers_url(careers_url)
        mapping_errors = emitted = 0

        async def map_page(jobs, title):
            nonlocal mapping_errors, emitted
            self.channel_title = title or self.channel_title
            vacancies = []
            for job in jobs:
                try:
                    vacancy = map_teamtailor_job(job)
                    payload = dict(vacancy.raw_payload)
                    payload["teamtailor_channel_title"] = self.channel_title
                    vacancies.append(replace(vacancy, raw_payload=payload))
                except (KeyError, TypeError, ValueError):
                    mapping_errors += 1
            if vacancies:
                emitted += len(vacancies)
                await on_batch(vacancies)

        result = await self._client.retrieve_stream(
            config["careers_url"], feed_url, map_page
        )
        outcome, complete, detail = result.outcome, result.complete, result.detail
        if mapping_errors:
            outcome = "partial" if outcome in {"success", "empty"} else outcome
            complete, detail = (
                False,
                f"{mapping_errors} Teamtailor vacancies failed normalization.",
            )
        return ATSAdapterResult(
            outcome, [], result.pages_fetched, complete, detail, emitted
        )

    async def close(self) -> None:
        await self._client.close()


async def _append(batches, batch):
    batches.append(batch)
