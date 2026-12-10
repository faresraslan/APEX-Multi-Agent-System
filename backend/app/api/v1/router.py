"""Aggregates all v1 endpoint routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import health, projects, requirements, system

router = APIRouter()
router.include_router(health.router, prefix="/health", tags=["health"])
router.include_router(system.router, prefix="/system", tags=["system"])
router.include_router(projects.router, prefix="/projects", tags=["projects"])
router.include_router(
    requirements.router,
    prefix="/projects/{project_id}/requirements",
    tags=["requirements"],
)
