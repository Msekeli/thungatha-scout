from scout.employer_sources.employer_source_update_service import (
    EmployerSourceUpdateService,
)
from scout.employers.employer_service import EmployerService
from scout.employers.employer_source_activation_service import (
    EmployerSourceActivationService,
)


def get_employer_service() -> EmployerService:
    return EmployerService()


def get_employer_source_update_service() -> EmployerSourceUpdateService:
    return EmployerSourceUpdateService()


def get_employer_source_activation_service() -> EmployerSourceActivationService:
    return EmployerSourceActivationService()
