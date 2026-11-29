"""Tests for app/db.py."""

from pathlib import Path

from sqlmodel import create_engine

from app.db import check_db, create_db_engine, init_db
from tests.conftest import make_settings


def test_in_memory_database_is_reachable(tmp_path: Path) -> None:
    engine = create_db_engine(make_settings(tmp_path, database_url="sqlite:///:memory:"))
    init_db(engine)
    assert check_db(engine) is True


def test_unreachable_database_is_reported(tmp_path: Path) -> None:
    missing_dir = tmp_path / "does-not-exist" / "db.sqlite"
    engine = create_engine(f"sqlite:///{missing_dir}")
    assert check_db(engine) is False


def test_file_database_creates_data_directory(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    create_db_engine(settings)
    assert settings.data_dir.is_dir()


def test_explicit_database_url_does_not_create_data_directory(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, database_url="sqlite:///:memory:")
    create_db_engine(settings)
    assert not settings.data_dir.exists()
