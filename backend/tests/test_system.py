"""System info endpoint tests, including secret-leak checks."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import Settings


def test_system_info_returns_safe_fields(client: TestClient, settings: Settings) -> None:
    response = client.get("/api/v1/system/info")
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "name": "APEX",
        "full_name": "Multi-Agent AI Software Development System",
        "version": settings.app_version,
        "environment": "test",
        "api_version": "v1",
        "stage": "foundation",
    }


def test_system_info_does_not_leak_secrets(client: TestClient, settings: Settings) -> None:
    raw = client.get("/api/v1/system/info").text.lower()
    forbidden = ("password", "postgres", "redis://", "localhost", settings.postgres_host.lower())
    for token in forbidden:
        assert token not in raw
    assert set(client.get("/api/v1/system/info").json()) == {
        "name", "full_name", "version", "environment", "api_version", "stage"
    }
    secret = settings.postgres_password.get_secret_value()
    if secret:
        assert secret not in raw
