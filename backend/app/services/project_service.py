"""Project business logic.

Rules enforced here (never only in the UI):

* Archived projects are read-only: they cannot be updated, and their
  requirements cannot be created, changed or deleted, until restored.
* Archiving keeps the previous status in ``status_before_archive``; restoring
  returns the project to that status (DRAFT if none was recorded).
* A project can only be deleted when it is ARCHIVED and owns no requirements.
* Rows that are about to change are locked with ``SELECT ... FOR UPDATE`` so
  concurrent archive / restore / requirement writes are serialized.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import ACTIVE_PROJECT_STATUSES, ProjectStatus, ProjectType
from app.models.project import Project
from app.schemas.common import DEFAULT_PAGE_SIZE
from app.schemas.project import ProjectCreate, ProjectStats, ProjectUpdate
from app.services.transactions import commit

logger = logging.getLogger(__name__)

_LIKE_ESCAPE = "\\"


def _escape_like(value: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    return (
        value.replace(_LIKE_ESCAPE, _LIKE_ESCAPE * 2)
        .replace("%", f"{_LIKE_ESCAPE}%")
        .replace("_", f"{_LIKE_ESCAPE}_")
    )


@dataclass(frozen=True, slots=True)
class ProjectListResult:
    items: list[Project]
    total: int
    page: int
    page_size: int


class ProjectService:
    """Project operations bound to one request-scoped SQLAlchemy session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # ------------------------------------------------------------------ reads

    def get_project_by_id(self, project_id: uuid.UUID, *, for_update: bool = False) -> Project:
        """Return the project or raise :class:`NotFoundError`."""
        statement = select(Project).where(Project.id == project_id)
        if for_update:
            statement = statement.with_for_update(of=Project)
        project = self._session.scalars(statement).one_or_none()
        if project is None:
            raise NotFoundError(
                "Project not found.", code="project_not_found", details={"project_id": project_id}
            )
        return project

    def get_writable_project(self, project_id: uuid.UUID) -> Project:
        """Lock and return a project that may be modified (not archived)."""
        project = self.get_project_by_id(project_id, for_update=True)
        self.ensure_not_archived(project)
        return project

    @staticmethod
    def ensure_not_archived(project: Project) -> None:
        if project.status is ProjectStatus.ARCHIVED:
            raise ConflictError(
                "Archived projects are read-only. Restore the project first.",
                code="project_archived",
                details={"project_id": project.id},
            )

    def list_projects(
        self,
        *,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        statuses: Sequence[ProjectStatus] | None = None,
        project_types: Sequence[ProjectType] | None = None,
        search: str | None = None,
        include_archived: bool = False,
    ) -> ProjectListResult:
        """Filtered, paginated projects, most recently updated first.

        Archived projects are excluded unless ``include_archived`` is true or
        ARCHIVED is explicitly requested in ``statuses``.
        """
        conditions: list[ColumnElement[bool]] = []
        if statuses:
            conditions.append(Project.status.in_(set(statuses)))
        elif not include_archived:
            conditions.append(Project.status != ProjectStatus.ARCHIVED)
        if project_types:
            conditions.append(Project.project_type.in_(set(project_types)))
        term = search.strip() if search else ""
        if term:
            conditions.append(
                Project.name.ilike(f"%{_escape_like(term)}%", escape=_LIKE_ESCAPE)
            )

        total = self._session.scalar(
            select(func.count()).select_from(Project).where(*conditions)
        ) or 0
        statement: Select[tuple[Project]] = (
            select(Project)
            .where(*conditions)
            .order_by(Project.updated_at.desc(), Project.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self._session.scalars(statement))
        return ProjectListResult(items=items, total=total, page=page, page_size=page_size)

    def get_stats(self) -> ProjectStats:
        rows = self._session.execute(
            select(Project.status, func.count()).group_by(Project.status)
        ).all()
        by_status = {status: 0 for status in ProjectStatus}
        for status, count in rows:
            by_status[ProjectStatus(status)] = int(count)
        return ProjectStats(
            total=sum(by_status.values()),
            active=sum(by_status[status] for status in ACTIVE_PROJECT_STATUSES),
            completed=by_status[ProjectStatus.COMPLETED],
            archived=by_status[ProjectStatus.ARCHIVED],
            by_status=by_status,
        )

    # ----------------------------------------------------------------- writes

    def create_project(self, data: ProjectCreate) -> Project:
        project = Project(
            name=data.name,
            description=data.description,
            project_type=data.project_type,
            status=data.status,
        )
        self._session.add(project)
        commit(self._session)
        self._session.refresh(project)
        logger.info("Project created id=%s", project.id)
        return project

    def update_project(self, project_id: uuid.UUID, data: ProjectUpdate) -> Project:
        project = self.get_writable_project(project_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        commit(self._session)
        self._session.refresh(project)
        logger.info("Project updated id=%s", project.id)
        return project

    def archive_project(self, project_id: uuid.UUID) -> Project:
        project = self.get_project_by_id(project_id, for_update=True)
        if project.status is ProjectStatus.ARCHIVED:
            raise ConflictError(
                "Project is already archived.",
                code="project_already_archived",
                details={"project_id": project.id},
            )
        project.status_before_archive = project.status
        project.status = ProjectStatus.ARCHIVED
        project.archived_at = func.now()  # type: ignore[assignment]
        commit(self._session)
        self._session.refresh(project)
        logger.info("Project archived id=%s", project.id)
        return project

    def restore_project(self, project_id: uuid.UUID) -> Project:
        project = self.get_project_by_id(project_id, for_update=True)
        if project.status is not ProjectStatus.ARCHIVED:
            raise ConflictError(
                "Only archived projects can be restored.",
                code="project_not_archived",
                details={"project_id": project.id},
            )
        project.status = project.status_before_archive or ProjectStatus.DRAFT
        project.status_before_archive = None
        project.archived_at = None
        commit(self._session)
        self._session.refresh(project)
        logger.info("Project restored id=%s status=%s", project.id, project.status)
        return project

    def delete_project(self, project_id: uuid.UUID) -> None:
        project = self.get_project_by_id(project_id, for_update=True)
        if project.status is not ProjectStatus.ARCHIVED:
            raise ConflictError(
                "Only archived projects can be deleted. Archive the project first.",
                code="project_not_archived",
                details={"project_id": project.id},
            )
        if project.requirement_count > 0:
            raise ConflictError(
                "Projects that still have requirements cannot be deleted. "
                "Delete the requirements first.",
                code="project_has_requirements",
                details={"project_id": project.id, "requirement_count": project.requirement_count},
            )
        self._session.delete(project)
        commit(self._session)
        logger.info("Project deleted id=%s", project_id)
