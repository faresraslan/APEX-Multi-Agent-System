"""Reusable ORM column mixins.

* :class:`UUIDPrimaryKeyMixin` — UUID v4 primary key generated in Python, so
  the id is known before the INSERT is flushed.
* :class:`TimestampMixin` — timezone-aware ``created_at`` / ``updated_at``
  maintained by the database server clock (``now()``), so every writer
  (API, migrations, scripts) uses the same time source.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )