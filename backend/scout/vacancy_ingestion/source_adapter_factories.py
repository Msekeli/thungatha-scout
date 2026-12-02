from collections.abc import Callable

from scout.vacancy_ingestion.adapters.ats_adapter_contracts import ATSAdapter
from scout.vacancy_ingestion.adapters.greenhouse.greenhouse_source_adapter import (
    GreenhouseSourceAdapter,
)
from scout.vacancy_ingestion.adapters.lever.lever_source_adapter import (
    LeverSourceAdapter,
)
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_source_adapter import (
    TeamtailorSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workable.workable_source_adapter import (
    WorkableSourceAdapter,
)
from scout.vacancy_ingestion.adapters.workday.workday_source_adapter import (
    WorkdaySourceAdapter,
)


def create_source_adapter_factories() -> dict[str, Callable[[], ATSAdapter]]:
    return {
        "greenhouse": GreenhouseSourceAdapter,
        "lever": LeverSourceAdapter,
        "teamtailor": TeamtailorSourceAdapter,
        "workable": WorkableSourceAdapter,
        "workday": WorkdaySourceAdapter,
    }
