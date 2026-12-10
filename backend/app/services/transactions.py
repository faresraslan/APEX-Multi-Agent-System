"""Transaction helpers shared by the domain services.

Services own their unit of work: they mutate ORM objects and then call
:func:`commit`. On any failure the transaction is rolled back immediately and
the original exception is re-raised; the API exception handlers translate
database errors into safe responses (see ``app.core.exceptions``).
"""

from __future__ import annotations

from sqlalchemy.orm import Session


def commit(session: Session) -> None:
    """Commit the session's transaction, rolling back if the commit fails."""
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise
