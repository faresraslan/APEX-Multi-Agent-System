"""Configuration loading tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.core.config import Settings, get_settings


def test_defaults_load_without_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("APP_NAME", "API_V1_PREFIX", "ENVIRONMENT", "LOG_LEVEL", "CORS_ORIGINS"):
        monkeypatch.delenv(var, raising=False)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.app_name == "APEX"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.environment == "development"


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "staging")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("POSTGRES_PORT", "6543")
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.environment == "staging"
    assert settings.log_level == "DEBUG"
    assert settings.postgres_port == 6543
    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_env_file_is_loaded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("POSTGRES_DB", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("POSTGRES_DB=from_env_file\n", encoding="utf-8")
    settings = Settings(_env_file=env_file)  # type: ignore[call-arg]
    assert settings.postgres_db == "from_env_file"


def test_invalid_values_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "not-a-real-env")
    with pytest.raises(ValueError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_database_url_is_built_and_password_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_USER", "u")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss/word")
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_DB", "apex")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    url = settings.database_url
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss/word"
    assert "p@ss/word" not in str(url)  # str() masks the password
    assert "p@ss/word" not in repr(settings)


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()
