"""APEX FastAPI application entry point.

Run locally with::

    uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.cache.redis_client import RedisClient
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.database.session import Database

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory. Accepts explicit settings for testing."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Clients are created lazily: neither call opens a network connection,
        # so the API starts even if PostgreSQL/Redis are down and the health
        # endpoints can report that real state.
        app.state.database = Database.from_settings(settings)
        app.state.redis = RedisClient.from_settings(settings)
        logger.info(
            "%s %s started (environment=%s)",
            settings.app_name,
            settings.app_version,
            settings.environment,
        )
        try:
            yield
        finally:
            app.state.redis.close()
            app.state.database.dispose()
            logger.info("%s shutdown complete", settings.app_name)

    app = FastAPI(
        title=f"{settings.app_name} API",
        description=settings.app_full_name,
        version=settings.app_version,
        debug=settings.debug,
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
        redoc_url=f"{settings.api_v1_prefix}/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
