"""Health-check endpoints.

* ``GET /health``          — API process liveness (always 200 if reachable).
* ``GET /health/database`` — live PostgreSQL check; 200 when ok, 503 otherwise.
* ``GET /health/redis``    — live Redis check; 200 when ok, 503 otherwise.

Dependency endpoints always return a :class:`ServiceHealthResponse` body, so
clients can read the real state even when the status code is 503.

Routes are declared with ``def`` (not ``async def``) because the checks use
blocking drivers; FastAPI runs them in its worker thread pool.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Response, status

from app.api.deps import DatabaseDep, RedisDep
from app.schemas.health import HealthResponse, ServiceHealthResponse
from app.services import health_service

router = APIRouter()

_DEPENDENCY_RESPONSES: dict[int | str, dict[str, object]] = {
    status.HTTP_503_SERVICE_UNAVAILABLE: {
        "model": ServiceHealthResponse,
        "description": "Dependency is unreachable.",
    }
}


@router.get("", response_model=HealthResponse, summary="API liveness")
def get_health() -> HealthResponse:
    return HealthResponse(timestamp=datetime.now(UTC))


@router.get(
    "/database",
    response_model=ServiceHealthResponse,
    responses=_DEPENDENCY_RESPONSES,
    summary="PostgreSQL connectivity",
)
def get_database_health(database: DatabaseDep, response: Response) -> ServiceHealthResponse:
    result = health_service.check_database(database.engine)
    if result.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result


@router.get(
    "/redis",
    response_model=ServiceHealthResponse,
    responses=_DEPENDENCY_RESPONSES,
    summary="Redis connectivity",
)
def get_redis_health(redis_client: RedisDep, response: Response) -> ServiceHealthResponse:
    result = health_service.check_redis(redis_client)
    if result.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
