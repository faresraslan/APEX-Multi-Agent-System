"""ORM models.

No business models exist yet (Implementation Task 01 is foundation only).
When models are added, import them here so that ``Base.metadata`` is fully
populated for Alembic autogenerate, e.g.::

    from app.models.project import Project  # noqa: F401
"""

from app.database.base import Base

__all__ = ["Base"]
