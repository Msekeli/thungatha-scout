import asyncio
import logging
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import (
    ATSAdapter,
    ATSAdapterResult,
    VacancyBatchHandler,
)
from scout.vacancy_ingestion.extraction_error_diagnostics import safe_exception_detail

logger = logging.getLogger(__name__)


class BatchPersistenceError(RuntimeError):
    pass


async def retrieve_adapter_result(
    adapter: ATSAdapter, source_config: Mapping[str, Any]
) -> ATSAdapterResult:
    try:
        result = await adapter.retrieve(source_config)
    except ValueError as exception:
        result = _failure("malformed", "Invalid adapter configuration", exception)
    except Exception as exception:  # noqa: BLE001
        result = _failure("transient_failure", "Adapter retrieval failed", exception)
    return await _close_adapter(adapter, result)


async def retrieve_adapter_stream(
    adapter, source_config, on_batch: VacancyBatchHandler
):
    async def emit(vacancies):
        try:
            await on_batch(vacancies)
        except Exception as exception:
            raise BatchPersistenceError(
                f"Vacancy batch persistence failed: {safe_exception_detail(exception)}"
            ) from exception

    try:
        stream = getattr(adapter, "retrieve_stream", None)
        if callable(stream):
            result = await stream(source_config, emit)
        else:
            result = await adapter.retrieve(source_config)
            if result.vacancies:
                await emit(result.vacancies)
            result = replace(result, vacancies=[])
    except asyncio.CancelledError:
        await _close_cancelled_adapter(adapter)
        raise
    except BatchPersistenceError:
        await _close_cancelled_adapter(adapter)
        raise
    except ValueError as exception:
        result = _failure("malformed", "Invalid adapter configuration", exception)
    except Exception as exception:  # noqa: BLE001
        result = _failure("transient_failure", "Adapter retrieval failed", exception)
    return await _close_adapter(adapter, result)


async def _close_cancelled_adapter(adapter) -> None:
    try:
        await asyncio.wait_for(adapter.close(), timeout=5)
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "Adapter close failed during cancellation (%s).", type(error).__name__
        )


async def _close_adapter(adapter, result):
    try:
        await adapter.close()
    except Exception as exception:  # noqa: BLE001
        if result.outcome in ("success", "empty"):
            return _failure(
                "transient_failure",
                "Adapter cleanup failed",
                exception,
                result.pages_fetched,
            )
    return result


def _failure(outcome, message, exception, pages=0):
    return ATSAdapterResult(
        outcome,
        [],
        pages,
        False,
        f"{message} ({type(exception).__name__}): {exception}",
    )
