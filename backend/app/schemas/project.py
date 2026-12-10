"""Project API contracts."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import Field, StringConstraints, field_validator, model_validator

from app.models.enums import ProjectStatus, ProjectType
from app.models.project import PROJECT_DESCRIPTION_MAX_LENGTH, PROJECT_NAME_MAX_LENGTH
from app.schemas.common import RequestSchema, ResponseSchema

ProjectName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=PROJECT_NAME_MAX_LENGTH),
]


def _reject_archived(status: ProjectStatus | None) -> ProjectStatus | None:
    if status is ProjectStatus.ARCHIVED:
        raise ValueError("Use the archive endpoint to archive a project.")
    return status


def _normalize_description(value: str | None) -> str | None:
    """Strip whitespace; an empty description is stored as NULL."""
    if value is None:
        return None
    value = value.strip()
    if len(value) > PROJECT_DESCRIPTION_MAX_LENGTH:
        raise ValueError(
            f"Description must be at most {PROJECT_DESCRIPTION_MAX_LENGTH} characters."
        )
    return value or None


class ProjectCreate(RequestSchema):
    name: ProjectName
    description: str | None = None
    project_type: ProjectType
    status: ProjectStatus = ProjectStatus.DRAFT

    _check_status = field_validator("status")(_reject_archived)
    _check_description = field_validator("description")(_normalize_description)


class ProjectUpdate(RequestSchema):
    """Partial update. Only fields present in the body are changed.

    ``name``, ``project_type`` and ``status`` may be omitted but not set to
    null; ``description`` may be set to null to clear it.
    """

    name: ProjectName | None = None
    description: str | None = None
    project_type: ProjectType | None = None
    status: ProjectStatus | None = None

    _check_status = field_validator("status")(_reject_archived)
    _check_description = field_validator("description")(_normalize_description)

    @model_validator(mode="after")
    def _validate_fields(self) -> Self:
        provided = self.model_fields_set
        if not provided:
            raise ValueError("At least one field must be provided.")
        for field in ("name", "project_type", "status"):
            if field in provided and getattr(self, field) is None:
                raise ValueError(f"'{field}' cannot be null.")
        return self


class ProjectRead(ResponseSchema):
    id: uuid.UUID
    name: str
    description: str | None
    project_type: ProjectType
    status: ProjectStatus
    status_before_archive: ProjectStatus | None
    owner_id: uuid.UUID | None
    requirement_count: int = Field(ge=0)
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None


class ProjectStats(ResponseSchema):
    """Dashboard counters. ``active`` = DRAFT + PLANNING + IN_PROGRESS + PAUSED."""

    total: int = Field(ge=0)
    active: int = Field(ge=0)
    completed: int = Field(ge=0)
    archived: int = Field(ge=0)
    by_status: dict[ProjectStatus, int]