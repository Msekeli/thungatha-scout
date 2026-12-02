from contextlib import asynccontextmanager

from fastapi import FastAPI

from scout.vacancy_ingestion.extraction_batch_service import (
    get_extraction_batch_service,
)


@asynccontextmanager
async def application_lifespan(app: FastAPI):
    yield
    await get_extraction_batch_service().shutdown()
