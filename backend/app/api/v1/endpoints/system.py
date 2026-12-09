"""System information endpoint (exposes only safe, public metadata)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import SettingsDep
from app.schemas.system import SystemInfoResponse

router = APIRouter()

DEVELOPMENT_STAGE = "foundation"


@router.get("/info", response_model=SystemInfoResponse, summary="Safe application info")
def get_system_info(settings: SettingsDep) -> SystemInfoResponse:
    return SystemInfoResponse(
        name=settings.app_name,
        full_name=settings.app_full_name,
        version=settings.app_version,
        environment=settings.environment,
        api_version="v1",
        stage=DEVELOPMENT_STAGE,
    )
