from contextlib import contextmanager

from fastapi.testclient import TestClient
from vacancy_api_test_service import FakeExtractionService

from scout.api.vacancies import get_extraction_service
from scout.main import app
from scout.settings import Settings, get_settings


@contextmanager
def vacancy_client():
    app.dependency_overrides[get_extraction_service] = FakeExtractionService
    app.dependency_overrides[get_settings] = lambda: Settings(
        app_env="test", scout_export_api_key=None
    )
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
