from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from scout.vacancy_ingestion.extraction_batch_history import list_recent_batches
from scout.vacancy_ingestion.extraction_batch_errors import (
    ActiveExtractionBatchError,
    InvalidExtractionBatchTransition,
)
from scout.vacancy_ingestion.extraction_batch_service import (
    ExtractionBatchService,
    get_extraction_batch_service,
)

router = APIRouter(prefix="/extraction-batches", tags=["extraction batches"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def start_batch(
    idempotency_key: str = Header(
        alias="Idempotency-Key", min_length=1, max_length=200
    ),
    service: ExtractionBatchService = Depends(get_extraction_batch_service),
) -> dict[str, Any]:
    try:
        return await service.start(idempotency_key)
    except ActiveExtractionBatchError as error:
        raise HTTPException(
            status_code=409, detail={"message": str(error), "active_batch": error.batch}
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("")
def list_batches(limit: int = Query(default=20, ge=1, le=100)) -> list[dict[str, Any]]:
    return list_recent_batches(limit)


@router.get("/current")
def get_current_batch(
    service: ExtractionBatchService = Depends(get_extraction_batch_service),
) -> dict[str, Any] | None:
    return service.current()


@router.get("/{batch_id}")
def get_batch(
    batch_id: UUID,
    service: ExtractionBatchService = Depends(get_extraction_batch_service),
) -> dict[str, Any]:
    batch = service.get(batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Extraction batch not found.")
    return batch


@router.post("/{batch_id}/pause", status_code=status.HTTP_202_ACCEPTED)
def pause_batch(
    batch_id: UUID,
    service: ExtractionBatchService = Depends(get_extraction_batch_service),
) -> dict[str, Any]:
    try:
        batch = service.pause(batch_id)
    except InvalidExtractionBatchTransition as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if batch is None:
        raise HTTPException(status_code=404, detail="Extraction batch not found.")
    return batch


@router.post("/{batch_id}/resume", status_code=status.HTTP_202_ACCEPTED)
async def resume_batch(
    batch_id: UUID,
    service: ExtractionBatchService = Depends(get_extraction_batch_service),
) -> dict[str, Any]:
    try:
        batch = await service.resume(batch_id)
    except InvalidExtractionBatchTransition as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if batch is None:
        raise HTTPException(status_code=404, detail="Extraction batch not found.")
    return batch


@router.post("/{batch_id}/cancel", status_code=status.HTTP_202_ACCEPTED)
async def cancel_batch(
    batch_id: UUID,
    service: ExtractionBatchService = Depends(get_extraction_batch_service),
) -> dict[str, Any]:
    try:
        batch = await service.cancel(batch_id)
    except InvalidExtractionBatchTransition as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if batch is None:
        raise HTTPException(status_code=404, detail="Extraction batch not found.")
    return batch
