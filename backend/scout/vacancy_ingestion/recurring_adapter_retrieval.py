import asyncio
from dataclasses import replace

from scout.vacancy_ingestion.adapter_retrieval import retrieve_adapter_stream
from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapterResult


async def retrieve_recurring_adapter(factory, config, on_batch, settings):
    attempts = settings.extraction_retry_attempts + 1
    retry_outcomes = []
    timeouts = 0
    for attempt in range(attempts):
        try:
            result = await asyncio.wait_for(
                retrieve_adapter_stream(factory(), config, on_batch),
                timeout=settings.extraction_request_timeout_seconds,
            )
        except TimeoutError:
            timeouts += 1
            result = ATSAdapterResult(
                "transient_failure",
                [],
                0,
                False,
                "Adapter request exceeded the configured timeout.",
            )
        if result.outcome not in ("transient_failure", "rate_limited"):
            break
        retry_outcomes.append(result.outcome)
        if attempt + 1 < attempts:
            await asyncio.sleep(
                settings.extraction_retry_backoff_seconds * (attempt + 1)
            )
    diagnostics = {
        **result.diagnostics,
        "attempt_count": attempt + 1,
        "retry_count": attempt,
        "retry_outcomes": retry_outcomes,
        "timeout_count": timeouts,
        "request_timeout_seconds": settings.extraction_request_timeout_seconds,
    }
    return replace(result, diagnostics=diagnostics)
