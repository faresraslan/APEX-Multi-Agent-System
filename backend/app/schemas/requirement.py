"""Project requirement API contracts."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import Field, StringConstraints, model_validator

from app.models.enums import RequirementPriority
from app.models.requirement import (
    REQUIREMENT_DESCRIPTION_MAX_LENGTH,
    REQUIREMENT_TITLE_MAX_LENGTH,
)
from app.schemas.common import RequestSchema, ResponseSchema

RequirementTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=REQUIREMENT_TITLE_MAX_LENGTH),
]
RequirementDescription = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=REQUIREMENT_DESCRIPTION_MAX_LENGTH
    ),
]


class RequirementCreate(RequestSchema):
    title: RequirementTitle
    description: RequirementDescription
    priority: RequirementPriority = RequirementPriority.MEDIUM


class RequirementUpdate(RequestSchema):
    """Partial update. Provided fields cannot be null."""

    title: RequirementTitle | None = None
    description: RequirementDescription | None = None
    priority: RequirementPriority | None = None

    @model_validator(mode="after")
    def _validate_fields(self) -> Self:
        provided = self.model_fields_set
        if not provided:
            raise ValueError("At least one field must be provided.")
        for field in provided:
            if getattr(self, field) is None:
                raise ValueError(f"'{field}' cannot be null.")
        return self


class RequirementRead(ResponseSchema):
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str
    priority: RequirementPriority
    created_at: datetime
    updated_at: datetime


class RequirementList(ResponseSchema):
    """All requirements of one project, ordered by priority then creation."""

    items: list[RequirementRead]
    total: int = Field(ge=0)