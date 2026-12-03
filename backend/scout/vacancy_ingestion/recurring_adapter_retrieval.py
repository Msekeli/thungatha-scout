import asyncio

from scout.vacancy_ingestion.adapter_retrieval import retrieve_adapter_stream
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult


async def retrieve_recurring_adapter(factory, config, on_batch, settings):
    attempts = settings.extraction_retry_attempts + 1
    result = None
    for attempt in range(attempts):
        try:
            result = await asyncio.wait_for(
                retrieve_adapter_stream(factory(), config, on_batch),
                timeout=settings.extraction_request_timeout_seconds,
            )
        except TimeoutError:
            result = ATSAdapterResult(
                "transient_failure",
                [],
                0,
                False,
                "Adapter request exceeded the configured timeout.",
            )
        if result.outcome not in ("transient_failure", "rate_limited"):
            return result
        if attempt + 1 < attempts:
            await asyncio.sleep(
                settings.extraction_retry_backoff_seconds * (attempt + 1)
            )
    return result
