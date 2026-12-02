from scout.vacancy_ingestion.adapters.lever.lever_source_adapter import (
    LeverSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workable.workable_source_adapter import (
    WorkableSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workday.workday_source_adapter import (
    WorkdaySourceAdapter,
)
from scout.vacancy_ingestion.source_extraction_service import SourceExtractionService
from scout.vacancy_ingestion.source_preview_service import SourcePreviewService

from scout.vacancy_ingestion.adapters.workable.workable_source_adapter import (
    WorkableSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workday.workday_source_adapter import (
    WorkdaySourceAdapter,
)
from scout.vacancy_ingestion.source_extraction_service import SourceExtractionService
from scout.vacancy_ingestion.source_preview_service import SourcePreviewService

    LeverSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workable.workable_source_adapter import (
    WorkableSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workday.workday_source_adapter import (
    WorkdaySourceAdapter,
)


def test_lever_is_registered_in_the_shared_extraction_service() -> None:
    service = SourceExtractionService(connection_factory=lambda: None)
    assert service._adapter_factories["lever"] is LeverSourceAdapter


def test_workable_is_registered_in_both_services() -> None:
    extraction = SourceExtractionService(connection_factory=lambda: None)
    preview = SourcePreviewService(connection_factory=lambda: None)
    assert extraction._adapter_factories["workable"] is WorkableSourceAdapter
    assert preview._adapter_factories["workable"] is WorkableSourceAdapter


def test_workday_is_registered_in_both_services() -> None:
    extraction = SourceExtractionService(connection_factory=lambda: None)
    preview = SourcePreviewService(connection_factory=lambda: None)
    assert extraction._adapter_factories["workday"] is WorkdaySourceAdapter
    assert preview._adapter_factories["workday"] is WorkdaySourceAdapter


def test_career_page_source_configuration_is_registered() -> None:
    from scout.vacancy_ingestion.adapter_registry import validate_source_config

    validate_source_config("career_page", {"start_url": "https://example.com/careers"})
