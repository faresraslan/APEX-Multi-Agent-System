"""Project requirement endpoints (``/api/v1/projects/{project_id}/requirements``).

The parent ``project_id`` is part of every route and every database lookup,
so requirements cannot be read or changed through another project's URL.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import DbSessionDep
from app.schemas.requirement import (
    RequirementCreate,
    RequirementList,
    RequirementRead,
    RequirementUpdate,
)
from app.services.requirement_service import RequirementService

router = APIRouter()


def get_requirement_service(session: DbSessionDep) -> RequirementService:
    return RequirementService(session)


RequirementServiceDep = Annotated[RequirementService, Depends(get_requirement_service)]

_ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
    status.HTTP_404_NOT_FOUND: {"description": "Project or requirement not found."},
    status.HTTP_409_CONFLICT: {"description": "The project is archived (read-only)."},
}


@router.post(
    "",
    response_model=RequirementRead,
    status_code=status.HTTP_201_CREATED,
    responses=_ERROR_RESPONSES,
    summary="Add a requirement to a project",
)
def create_requirement(
    project_id: uuid.UUID, data: RequirementCreate, service: RequirementServiceDep
) -> RequirementRead:
    return RequirementRead.model_validate(service.create_requirement(project_id, data))


@router.get(
    "",
    response_model=RequirementList,
    responses=_ERROR_RESPONSES,
    summary="List a project's requirements (highest priority first)",
)
def list_requirements(project_id: uuid.UUID, service: RequirementServiceDep) -> RequirementList:
    items = [RequirementRead.model_validate(r) for r in service.list_requirements(project_id)]
    return RequirementList(items=items, total=len(items))


@router.get(
    "/{requirement_id}",
    response_model=RequirementRead,
    responses=_ERROR_RESPONSES,
    summary="Get a requirement",
)
def get_requirement(
    project_id: uuid.UUID, requirement_id: uuid.UUID, service: RequirementServiceDep
) -> RequirementRead:
    return RequirementRead.model_validate(
        service.get_requirement_by_id(project_id, requirement_id)
    )


@router.patch(
    "/{requirement_id}",
    response_model=RequirementRead,
    responses=_ERROR_RESPONSES,
    summary="Update a requirement",
)
def update_requirement(
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    data: RequirementUpdate,
    service: RequirementServiceDep,
) -> RequirementRead:
    return RequirementRead.model_validate(
        service.update_requirement(project_id, requirement_id, data)
    )


@router.delete(
    "/{requirement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=_ERROR_RESPONSES,
    summary="Delete a requirement",
)
def delete_requirement(
    project_id: uuid.UUID, requirement_id: uuid.UUID, service: RequirementServiceDep
) -> Response:
    service.delete_requirement(project_id, requirement_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
