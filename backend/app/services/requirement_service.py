"""Project requirement business logic.

Every lookup filters by BOTH ``project_id`` and ``requirement_id``, so a
requirement can only be reached through the project that owns it; using
another project's id returns 404 exactly like a nonexistent requirement.
Writes lock the parent project row and are rejected while it is archived.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.enums import RequirementPriority
from app.models.requirement import Requirement
from app.schemas.requirement import RequirementCreate, RequirementUpdate
from app.services.project_service import ProjectService
from app.services.transactions import commit

logger = logging.getLogger(__name__)

# Highest priority first.
_PRIORITY_ORDER = case(
    {
        RequirementPriority.CRITICAL.value: 0,
        RequirementPriority.HIGH.value: 1,
        RequirementPriority.MEDIUM.value: 2,
        RequirementPriority.LOW.value: 3,
    },
    value=Requirement.priority,
    else_=4,
)


class RequirementService:
    """Requirement operations bound to one request-scoped SQLAlchemy session."""

    def __init__(self, session: Session, projects: ProjectService | None = None) -> None:
        self._session = session
        self._projects = projects or ProjectService(session)

    def _find(self, project_id: uuid.UUID, requirement_id: uuid.UUID) -> Requirement:
        requirement = self._session.scalars(
            select(Requirement).where(
                Requirement.id == requirement_id,
                Requirement.project_id == project_id,
            )
        ).one_or_none()
        if requirement is None:
            raise NotFoundError(
                "Requirement not found.",
                code="requirement_not_found",
                details={"project_id": project_id, "requirement_id": requirement_id},
            )
        return requirement

    def list_requirements(self, project_id: uuid.UUID) -> list[Requirement]:
        """All requirements of a project (archived projects are readable)."""
        self._projects.get_project_by_id(project_id)
        return list(
            self._session.scalars(
                select(Requirement)
                .where(Requirement.project_id == project_id)
                .order_by(_PRIORITY_ORDER, Requirement.created_at, Requirement.id)
            )
        )

    def get_requirement_by_id(
        self, project_id: uuid.UUID, requirement_id: uuid.UUID
    ) -> Requirement:
        self._projects.get_project_by_id(project_id)
        return self._find(project_id, requirement_id)

    def create_requirement(self, project_id: uuid.UUID, data: RequirementCreate) -> Requirement:
        project = self._projects.get_writable_project(project_id)
        requirement = Requirement(
            project_id=project.id,
            title=data.title,
            description=data.description,
            priority=data.priority,
        )
        self._session.add(requirement)
        commit(self._session)
        self._session.refresh(requirement)
        logger.info("Requirement created id=%s project_id=%s", requirement.id, project_id)
        return requirement

    def update_requirement(
        self, project_id: uuid.UUID, requirement_id: uuid.UUID, data: RequirementUpdate
    ) -> Requirement:
        project = self._projects.get_project_by_id(project_id, for_update=True)
        requirement = self._find(project_id, requirement_id)
        self._projects.ensure_not_archived(project)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(requirement, field, value)
        commit(self._session)
        self._session.refresh(requirement)
        logger.info("Requirement updated id=%s project_id=%s", requirement.id, project_id)
        return requirement

    def delete_requirement(self, project_id: uuid.UUID, requirement_id: uuid.UUID) -> None:
        project = self._projects.get_project_by_id(project_id, for_update=True)
        requirement = self._find(project_id, requirement_id)
        self._projects.ensure_not_archived(project)
        self._session.delete(requirement)
        commit(self._session)
        logger.info("Requirement deleted id=%s project_id=%s", requirement_id, project_id)
