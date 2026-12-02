"""Backward-compatible exports for the shared source extraction service."""

from scout.vacancy_ingestion.source_extraction_service import (
    SourceExtractionService as GreenhouseExtractionService,
)
from scout.vacancy_ingestion.source_extraction_service import (
    SourceNotFoundError,
    UnsupportedAdapterError,
)

__all__ = [
    "GreenhouseExtractionService",
    "SourceNotFoundError",
    "UnsupportedAdapterError",
]
