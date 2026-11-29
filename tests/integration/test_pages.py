"""Integration tests for the home page and static files."""

from fastapi.testclient import TestClient


def test_home_page_shows_title(client: TestClient) -> None:
    assert "Ready to climb?" in client.get("/").text


def test_home_page_shows_prototype_banner(client: TestClient) -> None:
    assert "trusted machine" in client.get("/").text


def test_vendored_htmx_is_served(client: TestClient) -> None:
    assert client.get("/static/vendor/htmx.min.js").status_code == 200


def test_stylesheet_is_served(client: TestClient) -> None:
    assert client.get("/static/css/app.css").status_code == 200
