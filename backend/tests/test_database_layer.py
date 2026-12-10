"""Database layer tests: model base, session lifecycle, Alembic config."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text

from app.core.config import Settings
from app.database import Base, Database

BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_base_metadata_uses_naming_convention() -> None:
    assert Base.metadata.naming_convention["pk"] == "pk_%(table_name)s"


def test_alembic_has_single_linear_head() -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(config)
    assert script.get_heads() == ["0002_projects_requirements"]
    revisions = [rev.revision for rev in script.walk_revisions()]
    assert revisions == ["0002_projects_requirements", "0001_baseline"]


def test_models_are_registered_on_metadata() -> None:
    import app.models  # noqa: F401  (registers all models)

    assert {"projects", "project_requirements"} <= set(Base.metadata.tables)


def test_session_rolls_back_and_closes_on_error(settings: Settings) -> None:
    database = Database.from_settings(settings)
    try:
        with pytest.raises(RuntimeError):
            with database.session() as session:
                raise RuntimeError("boom")
        assert not session.in_transaction()
    finally:
        database.dispose()


@pytest.mark.integration
def test_session_executes_query_against_real_database(settings: Settings) -> None:
    database = Database.from_settings(settings)
    try:
        with database.session() as session:
            value = session.execute(text("SELECT 1")).scalar_one()
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"PostgreSQL not reachable: {type(exc).__name__}")
    finally:
        database.dispose()
    assert value == 1