"""System information response contract (safe, non-sensitive fields only)."""

from __future__ import annotations

from pydantic import BaseModel


class SystemInfoResponse(BaseModel):
    name: str
    full_name: str
    version: str
    environment: str
    api_version: str
    stage: str
