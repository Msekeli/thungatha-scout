from fastapi.testclient import TestClient
from vacancy_api_test_service import FakeExtractionService

from scout.api.vacancies import get_extraction_service
from scout.main import app
from scout.settings import Settings, get_settings


def test_export_requires_the_configured_server_to_server_key() -> None:
    settings = Settings(
        app_env="production",
        scout_export_api_key="test-export-key",
    )
    app.dependency_overrides[get_extraction_service] = FakeExtractionService
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        with TestClient(app) as client:
            missing_key = client.get("/api/v1/vacancies/export")
            invalid_key = client.get(
                "/api/v1/vacancies/export",
                headers={"X-Scout-Export-Key": "wrong-key"},
            )
            valid_key = client.get(
                "/api/v1/vacancies/export",
                headers={"X-Scout-Export-Key": "test-export-key"},
            )
    finally:
        app.dependency_overrides.clear()

    assert missing_key.status_code == 401
    assert invalid_key.status_code == 401
    assert valid_key.status_code == 200


def test_export_fails_closed_in_production_without_a_key() -> None:
    settings = Settings(app_env="production", scout_export_api_key=None)
    app.dependency_overrides[get_extraction_service] = FakeExtractionService
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/vacancies/export")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
