"""Smoke tests: the app starts, the database connects and the root responds."""

from fastapi.testclient import TestClient


def test_health_reports_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.json() == {"status": "ok", "database": "ok"}


def test_home_page_responds(client: TestClient) -> None:
    assert client.get("/").status_code == 200
