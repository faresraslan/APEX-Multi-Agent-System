"""Project requirement ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import Enum, ForeignKey, Index, String, Text, Uuid, func, select
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import RequirementPriority
from app.models.project import Project

REQUIREMENT_TITLE_MAX_LENGTH = 200
REQUIREMENT_DESCRIPTION_MAX_LENGTH = 10000


class Requirement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A requirement that belongs to exactly one project.

    ``project_id`` uses ON DELETE RESTRICT so a project row can never be
    removed while it still owns requirements — no silent cascading deletes.
    """

    __tablename__ = "project_requirements"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(REQUIREMENT_TITLE_MAX_LENGTH), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[RequirementPriority] = mapped_column(
        Enum(
            RequirementPriority,
            name="requirement_priority",
            native_enum=False,
            create_constraint=True,
            length=16,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            validate_strings=True,
        ),
        nullable=False,
        default=RequirementPriority.MEDIUM,
        server_default=RequirementPriority.MEDIUM.value,
    )

    project: Mapped[Project] = relationship(back_populates="requirements", lazy="raise")

    __table_args__ = (Index("ix_project_requirements_project_id", "project_id"),)

    def __repr__(self) -> str:
        return f"<Requirement id={self.id} project_id={self.project_id} title={self.title!r}>"


# Number of requirements per project, loaded with every Project query as a
# correlated scalar subquery (no N+1 queries, no denormalized counter column).
Project.requirement_count = column_property(  # type: ignore[misc]
    select(func.count(Requirement.id))
    .where(Requirement.project_id == Project.id)
    .correlate_except(Requirement)
    .scalar_subquery()
)