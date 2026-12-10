"""Project ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import ProjectStatus, ProjectType

if TYPE_CHECKING:
    from app.models.requirement import Requirement

PROJECT_NAME_MAX_LENGTH = 120
PROJECT_DESCRIPTION_MAX_LENGTH = 5000


def _enum_values(enum_cls: type[ProjectType] | type[ProjectStatus]) -> list[str]:
    return [member.value for member in enum_cls]


class Project(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A software project managed by APEX.

    Archiving is a soft state: ``status`` becomes ARCHIVED, ``archived_at`` is
    set, and the previous status is kept in ``status_before_archive`` so that a
    restore returns the project to where it was. A CHECK constraint keeps
    ``status`` and ``archived_at`` consistent.

    ``owner_id`` is reserved for future authentication. It is nullable and has
    no foreign key yet because no ``users`` table exists; a later migration
    will add the FK once the User model is introduced.
    """

    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(PROJECT_NAME_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    project_type: Mapped[ProjectType] = mapped_column(
        Enum(
            ProjectType,
            name="project_type",
            native_enum=False,
            create_constraint=True,
            length=32,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=False,
    )
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(
            ProjectStatus,
            name="project_status",
            native_enum=False,
            create_constraint=True,
            length=32,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=False,
        default=ProjectStatus.DRAFT,
        server_default=ProjectStatus.DRAFT.value,
    )
    status_before_archive: Mapped[ProjectStatus | None] = mapped_column(
        Enum(
            ProjectStatus,
            name="project_status_before_archive",
            native_enum=False,
            create_constraint=True,
            length=32,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=True,
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)

    requirements: Mapped[list["Requirement"]] = relationship(
        back_populates="project",
        # No ORM cascade on delete: the FK is ON DELETE RESTRICT and the service
        # layer refuses to delete projects that still own requirements.
        cascade="save-update, merge",
        passive_deletes="all",
        lazy="raise",
    )

    if TYPE_CHECKING:
        # Mapped as a correlated COUNT subquery in app/models/requirement.py.
        requirement_count: int

    __table_args__ = (
        CheckConstraint(
            "(status = 'ARCHIVED') = (archived_at IS NOT NULL)",
            name="archived_state_consistent",
        ),
        CheckConstraint(
            "status_before_archive IS NULL OR status_before_archive <> 'ARCHIVED'",
            name="status_before_archive_not_archived",
        ),
        Index("ix_projects_status", "status"),
        Index("ix_projects_project_type", "project_type"),
        Index("ix_projects_updated_at", "updated_at"),
        Index("ix_projects_owner_id", "owner_id"),
    )

    def __repr__(self) -> str:
        return f"<Project id={self.id} name={self.name!r} status={self.status}>"