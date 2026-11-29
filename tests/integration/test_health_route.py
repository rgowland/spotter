"""Integration tests for the /health endpoint."""

from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import create_engine

from app.main import create_app
from tests.conftest import make_settings


def test_health_returns_200_when_database_is_up(client: TestClient) -> None:
    assert client.get("/health").status_code == 200


def test_health_returns_503_when_database_is_down(tmp_path: Path) -> None:
    app = create_app(make_settings(tmp_path))
    app.state.engine = create_engine(f"sqlite:///{tmp_path / 'missing' / 'db.sqlite'}")
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 503
