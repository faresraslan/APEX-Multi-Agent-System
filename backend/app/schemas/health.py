"""Health-check response contracts."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

HealthStatus = Literal["ok", "unavailable"]


class HealthResponse(BaseModel):
    """Liveness of the API process itself."""

    status: Literal["ok"] = "ok"
    service: Literal["api"] = "api"
    timestamp: datetime


class ServiceHealthResponse(BaseModel):
    """Result of an actual connectivity check against a dependency."""

    service: Literal["database", "redis"]
    status: HealthStatus
    latency_ms: float | None = Field(
        default=None, description="Round-trip time of the check, when it succeeded."
    )
    detail: str | None = Field(
        default=None,
        description="Safe, non-sensitive description of a failure (never connection strings).",
    )
    timestamp: datetime
