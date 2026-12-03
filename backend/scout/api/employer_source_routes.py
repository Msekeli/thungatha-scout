from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg.errors import UniqueViolation

from scout.api.employer_api_dependencies import (
    get_employer_service,
    get_employer_source_activation_service,
    get_employer_source_update_service,
)
from scout.employer_sources.employer_source_update_service import (
    EmployerSourceUpdate,
    EmployerSourceUpdateService,
)
from scout.employers.employer_contracts import EmployerSourceCreate
from scout.employers.employer_source_activation_contract import EmployerSourceActivation
from scout.employers.employer_service import EmployerService
from scout.employers.employer_source_activation_service import (
    EmployerSourceActivationService,
)
from scout.vacancy_ingestion.adapter_registry import (
    RegistryValidationError,
    validate_source_config,
)

router = APIRouter()


@router.get("/{employer_id}/sources")
def list_employer_sources(
    employer_id: UUID,
    service: EmployerService = Depends(get_employer_service),
) -> list[dict[str, Any]]:
    if service.get_employer(employer_id) is None:
        raise HTTPException(status_code=404, detail="Employer not found.")
    return service.list_sources(employer_id)


@router.post("/{employer_id}/sources", status_code=status.HTTP_201_CREATED)
def create_employer_source(
    employer_id: UUID,
    payload: EmployerSourceCreate,
    service: EmployerService = Depends(get_employer_service),
) -> dict[str, Any]:
    if payload.employer_id != employer_id:
        raise HTTPException(status_code=422, detail="Employer IDs must match.")
    if service.get_employer(employer_id) is None:
        raise HTTPException(status_code=404, detail="Employer not found.")
    try:
        validate_source_config(payload.adapter_key, payload.adapter_config)
    except RegistryValidationError as exception:
        raise HTTPException(status_code=422, detail=str(exception)) from exception
    return service.create_source(payload)


@router.put("/{employer_id}/sources/{source_id}")
def update_employer_source(
    employer_id: UUID,
    source_id: UUID,
    payload: EmployerSourceUpdate,
    service: EmployerSourceUpdateService = Depends(get_employer_source_update_service),
) -> dict[str, Any]:
    try:
        validate_source_config(payload.adapter_key, payload.adapter_config)
        source = service.update_configuration(employer_id, source_id, payload)
    except RegistryValidationError as exception:
        raise HTTPException(status_code=422, detail=str(exception)) from exception
    except UniqueViolation as exception:
        raise HTTPException(
            status_code=409, detail="That source URL is already registered."
        ) from exception
    if source is None:
        raise HTTPException(status_code=404, detail="Employer source not found.")
    return source


@router.post("/{employer_id}/sources/{source_id}/activate")
def activate_employer_source(
    employer_id: UUID,
    source_id: UUID,
    payload: EmployerSourceActivation,
    service: EmployerSourceActivationService = Depends(
        get_employer_source_activation_service
    ),
) -> dict[str, Any]:
    try:
        evidence_note = payload.require_all_confirmations()
        source = service.activate(employer_id, source_id, evidence_note)
    except ValueError as exception:
        raise HTTPException(status_code=422, detail=str(exception)) from exception
    if source is None:
        raise HTTPException(status_code=404, detail="Employer source not found.")
    return source
