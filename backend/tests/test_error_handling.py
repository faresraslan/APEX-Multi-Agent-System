"""Error-envelope tests for database and domain errors (no database needed)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.exceptions import ConflictError, NotFoundError
from app.main import create_app

SECRET = "password=hunter2 host=db.internal"


def _client_raising(exc: Exception) -> TestClient:
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise exc

    return TestClient(app, raise_server_exceptions=False)


def test_integrity_error_returns_safe_409() -> None:
    response = _client_raising(IntegrityError("INSERT ...", {}, Exception(SECRET))).get("/boom")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "integrity_conflict"
    assert "hunter2" not in response.text and "INSERT" not in response.text


def test_operational_error_returns_safe_503() -> None:
    response = _client_raising(OperationalError("SELECT 1", {}, Exception(SECRET))).get("/boom")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
    assert "hunter2" not in response.text


def test_unexpected_error_returns_generic_500() -> None:
    response = _client_raising(RuntimeError(SECRET)).get("/boom")
    assert response.status_code == 500
    assert response.json()["error"] == {
        "code": "internal_error",
        "message": "An unexpected error occurred.",
        "details": None,
    }


def test_domain_errors_support_specific_codes() -> None:
    response = _client_raising(ConflictError("Busy.", code="project_archived")).get("/boom")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "project_archived"
    response = _client_raising(NotFoundError("Missing.")).get("/boom")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
