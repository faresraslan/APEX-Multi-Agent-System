"""Shared pytest fixtures.

Integration fixtures use the PostgreSQL/Redis settings from the environment
(POSTGRES_*, REDIS_URL). "Unavailable" scenarios point at a closed local port,
so failure states are produced by real connection attempts, not mocks.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings, get_settings
from app.main import create_app

UNREACHABLE_PORT = 1  # reserved tcpmux port; nothing listens there in test envs


def _make_client(settings: Settings) -> Iterator[TestClient]:
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as client:  # runs lifespan startup/shutdown
        yield client


@pytest.fixture
def settings() -> Settings:
    """Settings from the real environment, ignoring any .env file."""
    return Settings(_env_file=None, environment="test")  # type: ignore[call-arg]


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    yield from _make_client(settings)


@pytest.fixture
def unreachable_settings() -> Settings:
    return Settings(  # type: ignore[call-arg]
        _env_file=None,
        environment="test",
        postgres_host="127.0.0.1",
        postgres_port=UNREACHABLE_PORT,
        database_connect_timeout=1,
        redis_url=SecretStr(f"redis://127.0.0.1:{UNREACHABLE_PORT}/0"),
        redis_socket_timeout=1.0,
    )


@pytest.fixture
def unreachable_client(unreachable_settings: Settings) -> Iterator[TestClient]:
    yield from _make_client(unreachable_settings)
