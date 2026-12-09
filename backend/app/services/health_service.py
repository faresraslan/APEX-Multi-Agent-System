"""Real connectivity checks for infrastructure dependencies.

These functions perform live round-trips (``SELECT 1`` / ``PING``). Failures
are logged with full context server-side but reported to clients with a
generic, non-sensitive ``detail`` string only.
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.cache.redis_client import RedisClient
from app.schemas.health import ServiceHealthResponse

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(UTC)


def check_database(engine: Engine) -> ServiceHealthResponse:
    """Execute ``SELECT 1`` against PostgreSQL and report the real result."""
    started = time.perf_counter()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()
    except Exception as exc:  # noqa: BLE001 — any failure means "unavailable"
        logger.warning("Database health check failed: %s", type(exc).__name__, exc_info=exc)
        return ServiceHealthResponse(
            service="database",
            status="unavailable",
            detail=f"Database connection failed ({type(exc).__name__}).",
            timestamp=_now(),
        )
    return ServiceHealthResponse(
        service="database",
        status="ok",
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
        timestamp=_now(),
    )


def check_redis(redis_client: RedisClient) -> ServiceHealthResponse:
    """Send ``PING`` to Redis and report the real result."""
    started = time.perf_counter()
    try:
        if not redis_client.ping():
            raise ConnectionError("Redis PING returned a falsy response")
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis health check failed: %s", type(exc).__name__, exc_info=exc)
        return ServiceHealthResponse(
            service="redis",
            status="unavailable",
            detail=f"Redis connection failed ({type(exc).__name__}).",
            timestamp=_now(),
        )
    return ServiceHealthResponse(
        service="redis",
        status="ok",
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
        timestamp=_now(),
    )
