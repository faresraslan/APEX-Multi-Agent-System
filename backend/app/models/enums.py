"""Domain enumerations shared by ORM models and API schemas.

Values are stored in PostgreSQL as VARCHAR columns guarded by CHECK
constraints (not native PostgreSQL ENUM types), so new values can be added
later with a simple constraint migration instead of ``ALTER TYPE``.
"""

from __future__ import annotations

from enum import StrEnum


class ProjectType(StrEnum):
    WEB_APPLICATION = "WEB_APPLICATION"
    DESKTOP_APPLICATION = "DESKTOP_APPLICATION"
    MOBILE_APPLICATION = "MOBILE_APPLICATION"
    API_BACKEND = "API_BACKEND"
    AI_MACHINE_LEARNING = "AI_MACHINE_LEARNING"
    DATA_ENGINEERING = "DATA_ENGINEERING"
    AUTOMATION = "AUTOMATION"
    PYTHON_APPLICATION = "PYTHON_APPLICATION"
    OTHER = "OTHER"


class ProjectStatus(StrEnum):
    DRAFT = "DRAFT"
    PLANNING = "PLANNING"
    IN_PROGRESS = "IN_PROGRESS"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"


#: Statuses counted as "active" work (everything except COMPLETED / ARCHIVED).
ACTIVE_PROJECT_STATUSES: frozenset[ProjectStatus] = frozenset(
    {
        ProjectStatus.DRAFT,
        ProjectStatus.PLANNING,
        ProjectStatus.IN_PROGRESS,
        ProjectStatus.PAUSED,
    }
)


class RequirementPriority(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"