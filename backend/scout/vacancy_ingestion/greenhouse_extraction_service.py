"""Backward-compatible exports for the shared source extraction service."""

from scout.vacancy_ingestion.source_extraction_errors import (
    SourceNotFoundError,
    UnsupportedAdapterError,
)
from scout.vacancy_ingestion.source_extraction_service import (
    SourceExtractionService as GreenhouseExtractionService,
)

__all__ = [
    "GreenhouseExtractionService",
    "SourceNotFoundError",
    "UnsupportedAdapterError",
]
