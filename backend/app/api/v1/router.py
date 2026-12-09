"""Aggregates all v1 endpoint routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import health, system

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["health"])
router.include_router(system.router, prefix="/system", tags=["system"])
