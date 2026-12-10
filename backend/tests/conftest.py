"""Shared pytest fixtures.

Integration fixtures use the PostgreSQL/Redis settings from the environment
(POSTGRES_*, REDIS_URL). "Unavailable" scenarios point at a closed local port,
so failure states are produced by real connection attempts, not mocks.

Data-access API tests use ``api_client``: every request gets its own session
bound to ONE outer transaction that is rolled back after the test, so tests
never leave data behind and never touch existing rows permanently. The
project tables are emptied inside that transaction so counts are exact.
Run ``alembic upgrade head`` against the test database first.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Connection, delete, inspect
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.core.config import Settings, get_settings
from app.database import Database
from app.main import create_app
from app.models import Project, Requirement

UNREACHABLE_PORT = 1  # reserved tcpmux port; nothing listens there in test envs


def _make_client(
    settings: Settings,
    overrides: dict[Callable[..., Any], Callable[..., Any]] | None = None,
) -> Iterator[TestClient]:
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides.update(overrides or {})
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


@pytest.fixture
def db_connection(settings: Settings) -> Iterator[Connection]:
    """A connection inside an outer transaction that is always rolled back."""
    database = Database.from_settings(settings)
    try:
        connection = database.engine.connect()
    except OperationalError as exc:
        database.dispose()
        pytest.skip(f"PostgreSQL not reachable: {type(exc).__name__}")
    transaction = connection.begin()
    try:
        if not inspect(connection).has_table(Project.__tablename__):
            pytest.fail("Database schema is missing. Run 'alembic upgrade head' first.")
        connection.execute(delete(Requirement))
        connection.execute(delete(Project))
        yield connection
    finally:
        transaction.rollback()
        connection.close()
        database.dispose()


@pytest.fixture
def api_client(settings: Settings, db_connection: Connection) -> Iterator[TestClient]:
    """Test client whose request sessions join the rolled-back test transaction.

    ``join_transaction_mode="create_savepoint"`` turns each service-level
    ``commit()`` / ``rollback()`` into a SAVEPOINT release / rollback, so the
    real commit and error paths run while the outer transaction stays open.
    """

    def _session_override() -> Iterator[Session]:
        session = Session(
            bind=db_connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            session.close()

    yield from _make_client(settings, {get_db_session: _session_override})
