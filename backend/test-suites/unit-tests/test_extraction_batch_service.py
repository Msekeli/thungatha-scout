import asyncio
from types import SimpleNamespace

import pytest

from scout.vacancy_ingestion.extraction_batch_service import ExtractionBatchService


@pytest.mark.asyncio
async def test_idempotent_start_returns_existing_batch_without_launching_worker(monkeypatch):
    result = {"id": "existing-batch", "state": "running"}
    service = ExtractionBatchService(SimpleNamespace())
    launched = []
    service._create_batch = lambda key: (None, None, result)
    service._tasks.launch = lambda batch, token: launched.append(batch)

    response = await service.start("same-request")

    assert response is result
    assert launched == []


@pytest.mark.asyncio
async def test_new_start_launches_worker(monkeypatch):
    batch = {"id": "new-batch", "state": "running"}
    token = object()
    result = {"id": "new-batch", "state": "running"}
    service = ExtractionBatchService(SimpleNamespace())
    launched = []
    service._create_batch = lambda key: (batch, token, result)
    service._tasks.launch = lambda value, worker_token: launched.append(
        (value, worker_token)
    )

    response = await service.start("new-request")

    assert response is result
    assert launched == [(batch, token)]
