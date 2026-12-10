"""Project endpoints (``/api/v1/projects``).

Routes are synchronous (``def``) because the database layer uses the
synchronous SQLAlchemy engine; FastAPI runs them in its worker thread pool.
``GET /stats`` is declared before ``GET /{project_id}`` so that "stats" is never
parsed as a project id.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.deps import DbSessionDep
from app.models.enums import ProjectStatus, ProjectType
from app.models.project import PROJECT_NAME_MAX_LENGTH
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page
from app.schemas.project import ProjectCreate, ProjectRead, ProjectStats, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter()

MAX_PAGE_NUMBER = 1_000_000


def get_project_service(session: DbSessionDep) -> ProjectService:
    return ProjectService(session)


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]

_ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
    status.HTTP_404_NOT_FOUND: {"description": "Project not found."},
    status.HTTP_409_CONFLICT: {"description": "Operation not allowed in the current state."},
}


@router.post(
    "",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
def create_project(data: ProjectCreate, service: ProjectServiceDep) -> ProjectRead:
    return ProjectRead.model_validate(service.create_project(data))


@router.get("", response_model=Page[ProjectRead], summary="List projects")
def list_projects(
    service: ProjectServiceDep,
    page: Annotated[int, Query(ge=1, le=MAX_PAGE_NUMBER, description="1-based page number.")] = 1,
    page_size: Annotated[
        int, Query(ge=1, le=MAX_PAGE_SIZE, description="Items per page.")
    ] = DEFAULT_PAGE_SIZE,
    search: Annotated[
        str | None,
        Query(max_length=PROJECT_NAME_MAX_LENGTH, description="Case-insensitive name search."),
    ] = None,
    status_filter: Annotated[
        list[ProjectStatus] | None,
        Query(alias="status", description="Filter by status (repeatable)."),
    ] = None,
    project_type: Annotated[
        list[ProjectType] | None,
        Query(description="Filter by project type (repeatable)."),
    ] = None,
    include_archived: Annotated[
        bool,
        Query(description="Include archived projects when no status filter is given."),
    ] = False,
) -> Page[ProjectRead]:
    result = service.list_projects(
        page=page,
        page_size=page_size,
        statuses=status_filter,
        project_types=project_type,
        search=search,
        include_archived=include_archived,
    )
    return Page[ProjectRead].build(
        [ProjectRead.model_validate(project) for project in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get("/stats", response_model=ProjectStats, summary="Project counters for the dashboard")
def get_project_stats(service: ProjectServiceDep) -> ProjectStats:
    return service.get_stats()


@router.get(
    "/{project_id}",
    response_model=ProjectRead,
    responses=_ERROR_RESPONSES,
    summary="Get project details",
)
def get_project(project_id: uuid.UUID, service: ProjectServiceDep) -> ProjectRead:
    return ProjectRead.model_validate(service.get_project_by_id(project_id))


@router.patch(
    "/{project_id}",
    response_model=ProjectRead,
    responses=_ERROR_RESPONSES,
    summary="Update a project",
)
def update_project(
    project_id: uuid.UUID, data: ProjectUpdate, service: ProjectServiceDep
) -> ProjectRead:
    return ProjectRead.model_validate(service.update_project(project_id, data))


@router.post(
    "/{project_id}/archive",
    response_model=ProjectRead,
    responses=_ERROR_RESPONSES,
    summary="Archive a project",
)
def archive_project(project_id: uuid.UUID, service: ProjectServiceDep) -> ProjectRead:
    return ProjectRead.model_validate(service.archive_project(project_id))


@router.post(
    "/{project_id}/restore",
    response_model=ProjectRead,
    responses=_ERROR_RESPONSES,
    summary="Restore an archived project",
)
def restore_project(project_id: uuid.UUID, service: ProjectServiceDep) -> ProjectRead:
    return ProjectRead.model_validate(service.restore_project(project_id))


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=_ERROR_RESPONSES,
    summary="Delete an archived project without requirements",
)
def delete_project(project_id: uuid.UUID, service: ProjectServiceDep) -> Response:
    service.delete_project(project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
