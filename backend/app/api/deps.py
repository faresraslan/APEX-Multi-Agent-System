"""Shared FastAPI dependencies.

Infrastructure objects live on ``app.state`` (created in the lifespan) and are
exposed to routes only through these functions, which keeps routes testable via
``app.dependency_overrides``.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.cache.redis_client import RedisClient
from app.core.config import Settings, get_settings
from app.database.session import Database


def get_database(request: Request) -> Database:
    return request.app.state.database  # type: ignore[no-any-return]


def get_redis(request: Request) -> RedisClient:
    return request.app.state.redis  # type: ignore[no-any-return]


def get_db_session(database: Annotated[Database, Depends(get_database)]) -> Iterator[Session]:
    """Per-request SQLAlchemy session (for future data-access routes)."""
    with database.session() as session:
        yield session


SettingsDep = Annotated[Settings, Depends(get_settings)]
DatabaseDep = Annotated[Database, Depends(get_database)]
RedisDep = Annotated[RedisClient, Depends(get_redis)]
DbSessionDep = Annotated[Session, Depends(get_db_session)]
