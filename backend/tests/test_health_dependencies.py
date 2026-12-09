"""Database and Redis health endpoint tests.

* "unavailable" tests always run: they make real connection attempts to a
  closed port and must report 503 + status "unavailable".
* "available" tests are marked ``integration`` and require reachable services
  (configured via POSTGRES_* / REDIS_URL). They are skipped with an explicit
  reason if the services cannot be reached, never silently passed.
"""

from __future__ import annotations

import pytest
import redis
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import Settings


def _postgres_reachable(settings: Settings) -> bool:
    engine = create_engine(settings.database_url, connect_args={"connect_timeout": 2})
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001
        return False
    finally:
        engine.dispose()


def _redis_reachable(settings: Settings) -> bool:
    client = redis.Redis.from_url(
        settings.redis_url.get_secret_value(), socket_connect_timeout=2
    )
    try:
        return bool(client.ping())
    except Exception:  # noqa: BLE001
        return False
    finally:
        client.close()


# --- Real "unavailable" states ------------------------------------------------


def test_database_health_reports_unavailable(unreachable_client: TestClient) -> None:
    response = unreachable_client.get("/api/v1/health/database")
    assert response.status_code == 503
    body = response.json()
    assert body["service"] == "database"
    assert body["status"] == "unavailable"
    assert body["latency_ms"] is None
    assert "127.0.0.1" not in body["detail"] and "postgresql" not in body["detail"].lower()


def test_redis_health_reports_unavailable(unreachable_client: TestClient) -> None:
    response = unreachable_client.get("/api/v1/health/redis")
    assert response.status_code == 503
    body = response.json()
    assert body["service"] == "redis"
    assert body["status"] == "unavailable"
    assert "redis://" not in body["detail"]


# --- Real "ok" states (integration) ------------------------------------------


@pytest.mark.integration
def test_database_health_reports_ok(client: TestClient, settings: Settings) -> None:
    if not _postgres_reachable(settings):
        pytest.skip("PostgreSQL not reachable with current POSTGRES_* settings")
    response = client.get("/api/v1/health/database")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["latency_ms"] is not None and body["latency_ms"] >= 0


@pytest.mark.integration
def test_redis_health_reports_ok(client: TestClient, settings: Settings) -> None:
    if not _redis_reachable(settings):
        pytest.skip("Redis not reachable with current REDIS_URL")
    response = client.get("/api/v1/health/redis")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["latency_ms"] is not None
