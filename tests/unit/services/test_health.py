"""Tests for app/services/health.py."""

from pathlib import Path

from sqlmodel import create_engine

from app.schemas.health import ComponentStatus
from app.services.health import check_health


def test_reachable_database_is_healthy() -> None:
    result = check_health(create_engine("sqlite:///:memory:"))
    assert result.healthy is True


def test_unreachable_database_is_unhealthy(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'missing' / 'db.sqlite'}")
    result = check_health(engine)
    assert result.database is ComponentStatus.UNAVAILABLE
