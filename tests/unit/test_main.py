"""Tests for app/main.py and app/__main__.py."""

import logging
from pathlib import Path

import pytest

from app import __main__ as entry
from app.config import get_settings
from app.main import PROTOTYPE_WARNING, create_app
from tests.conftest import make_settings


def test_startup_logs_prototype_security_warning(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING, logger="app"):
        create_app(make_settings(tmp_path))
    assert PROTOTYPE_WARNING in caplog.text


def test_app_keeps_its_settings(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    assert create_app(settings).state.settings is settings


def test_create_app_loads_settings_from_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PORT", "8125")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))
    get_settings.cache_clear()
    try:
        assert create_app().state.settings.port == 8125
    finally:
        get_settings.cache_clear()


def test_entry_point_runs_server_on_configured_host_and_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: dict[str, object] = {}

    def fake_run(target: str, **kwargs: object) -> None:
        calls.update(kwargs, target=target)

    monkeypatch.setenv("PORT", "8126")
    monkeypatch.setenv("HOST", "127.0.0.2")
    monkeypatch.setattr("uvicorn.run", fake_run)
    get_settings.cache_clear()
    try:
        entry.main()
    finally:
        get_settings.cache_clear()
    assert (calls["host"], calls["port"]) == ("127.0.0.2", 8126)
