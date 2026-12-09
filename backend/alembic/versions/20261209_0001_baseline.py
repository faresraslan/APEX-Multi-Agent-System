"""Baseline revision (no business tables).

Establishes the Alembic version history so that migration tooling can be
verified end-to-end. The APEX business schema (projects, tasks, approvals,
agents, ...) will be introduced in later implementation tasks.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-09
"""

from collections.abc import Sequence

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Intentionally empty: foundation stage has no business schema."""


def downgrade() -> None:
    """Intentionally empty."""
