"""Tests for app/logging_config.py."""

import logging
from pathlib import Path

from app.logging_config import LOG_FILE_NAME, configure_logging
from tests.conftest import make_settings


def test_creates_log_directory(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    configure_logging(settings)
    assert settings.log_dir.is_dir()


def test_app_messages_are_written_to_log_file(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    configure_logging(settings)
    logging.getLogger("app.test").warning("hello from the test")
    for handler in logging.getLogger("app").handlers:
        handler.flush()
    assert "hello from the test" in (settings.log_dir / LOG_FILE_NAME).read_text()
