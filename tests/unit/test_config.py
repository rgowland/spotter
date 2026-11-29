"""Tests for app/config.py."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import LLMProvider, Settings, get_settings
from tests.conftest import make_settings


def test_port_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PORT", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_port_is_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PORT", "8123")
    assert Settings(_env_file=None).port == 8123


def test_port_out_of_range_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        make_settings(tmp_path, port=70000)


def test_host_defaults_to_localhost(tmp_path: Path) -> None:
    assert make_settings(tmp_path).host == "127.0.0.1"


def test_llm_provider_defaults_to_none(tmp_path: Path) -> None:
    assert make_settings(tmp_path).llm_provider is LLMProvider.NONE


def test_database_url_defaults_to_sqlite_file_in_data_dir(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    assert settings.resolved_database_url() == f"sqlite:///{tmp_path / 'data' / 'spotter.db'}"


def test_explicit_database_url_is_used(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, database_url="sqlite:///:memory:")
    assert settings.resolved_database_url() == "sqlite:///:memory:"


def test_get_settings_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PORT", "8124")
    get_settings.cache_clear()
    try:
        assert get_settings().port == 8124
    finally:
        get_settings.cache_clear()
