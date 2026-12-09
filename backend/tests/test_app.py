"""Application startup and liveness tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_application_starts_and_lifespan_initializes_clients(client: TestClient) -> None:
    state = client.app.state  # type: ignore[attr-defined]
    assert state.database is not None
    assert state.redis is not None


def test_create_app_registers_versioned_routes() -> None:
    paths = set(create_app().openapi()["paths"])
    assert {
        "/api/v1/health",
        "/api/v1/health/database",
        "/api/v1/health/redis",
        "/api/v1/system/info",
    } <= paths


def test_health_endpoint_returns_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "api"
    assert "timestamp" in body


def test_unknown_route_uses_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_error"


def test_cors_allows_configured_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_api_starts_even_when_dependencies_are_down(unreachable_client: TestClient) -> None:
    assert unreachable_client.get("/api/v1/health").status_code == 200
