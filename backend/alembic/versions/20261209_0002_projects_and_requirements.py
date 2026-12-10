"""Create projects and project_requirements tables.

Revision ID: 0002_projects_requirements
Revises: 0001_baseline
Create Date: 2026-12-09

Design notes:
* Enumerations are VARCHAR + named CHECK constraints (not native PostgreSQL
  ENUM types) so values can be extended later without ``ALTER TYPE``.
  The value lists are frozen here on purpose: migrations must not import
  application code that may change later.
* ``project_requirements.project_id`` is ON DELETE RESTRICT: deleting a
  project never silently deletes its requirements.
* ``projects.owner_id`` is a nullable UUID reserved for future
  authentication; its foreign key will be added with the users table.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_projects_requirements"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PROJECT_TYPES = (
    "WEB_APPLICATION",
    "DESKTOP_APPLICATION",
    "MOBILE_APPLICATION",
    "API_BACKEND",
    "AI_MACHINE_LEARNING",
    "DATA_ENGINEERING",
    "AUTOMATION",
    "PYTHON_APPLICATION",
    "OTHER",
)
PROJECT_STATUSES = ("DRAFT", "PLANNING", "IN_PROGRESS", "PAUSED", "COMPLETED", "ARCHIVED")
REQUIREMENT_PRIORITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


def _in_list(column: str, values: Sequence[str]) -> str:
    quoted = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({quoted})"


def upgrade() -> None:
    """Create the project management schema."""
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("project_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="DRAFT", nullable=False),
        sa.Column("status_before_archive", sa.String(length=32), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("owner_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_projects")),
        sa.CheckConstraint(
            _in_list("project_type", PROJECT_TYPES), name=op.f("ck_projects_project_type")
        ),
        sa.CheckConstraint(
            _in_list("status", PROJECT_STATUSES), name=op.f("ck_projects_project_status")
        ),
        sa.CheckConstraint(
            _in_list("status_before_archive", PROJECT_STATUSES),
            name=op.f("ck_projects_project_status_before_archive"),
        ),
        sa.CheckConstraint(
            "(status = 'ARCHIVED') = (archived_at IS NOT NULL)",
            name=op.f("ck_projects_archived_state_consistent"),
        ),
        sa.CheckConstraint(
            "status_before_archive IS NULL OR status_before_archive <> 'ARCHIVED'",
            name=op.f("ck_projects_status_before_archive_not_archived"),
        ),
    )
    op.create_index("ix_projects_status", "projects", ["status"], unique=False)
    op.create_index("ix_projects_project_type", "projects", ["project_type"], unique=False)
    op.create_index("ix_projects_updated_at", "projects", ["updated_at"], unique=False)
    op.create_index("ix_projects_owner_id", "projects", ["owner_id"], unique=False)

    op.create_table(
        "project_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(length=16), server_default="MEDIUM", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project_requirements")),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name=op.f("fk_project_requirements_project_id_projects"),
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            _in_list("priority", REQUIREMENT_PRIORITIES),
            name=op.f("ck_project_requirements_requirement_priority"),
        ),
    )
    op.create_index(
        "ix_project_requirements_project_id",
        "project_requirements",
        ["project_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop the project management schema.

    WARNING: this permanently deletes all projects and requirements.
    Back up the database before downgrading an environment with real data.
    """
    op.drop_index("ix_project_requirements_project_id", table_name="project_requirements")
    op.drop_table("project_requirements")
    op.drop_index("ix_projects_owner_id", table_name="projects")
    op.drop_index("ix_projects_updated_at", table_name="projects")
    op.drop_index("ix_projects_project_type", table_name="projects")
    op.drop_index("ix_projects_status", table_name="projects")
    op.drop_table("projects")