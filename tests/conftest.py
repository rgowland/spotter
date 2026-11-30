"""Shared fixtures: isolated settings, the app and a test client."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

TEST_PORT = 8999  # arbitrary; TestClient never binds a real port


def make_settings(tmp_path: Path, **overrides: object) -> Settings:
    """Build settings isolated in a temporary directory, ignoring any real .env file."""
    values: dict[str, object] = {
        "port": TEST_PORT,
        "data_dir": tmp_path / "data",
        "log_dir": tmp_path / "logs",
    }
    values.update(overrides)
    # model_validate skips environment and .env sources, keeping tests isolated
    return Settings.model_validate(values)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings pointing at a temporary data and log directory."""
    return make_settings(tmp_path)


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """The application built with isolated settings."""
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """A test client for the application."""
    with TestClient(app) as test_client:
        yield test_client


PASSWORD = "correct-horse-battery"


def sign_up(client: TestClient, email: str, password: str = PASSWORD) -> None:
    """Sign up through the web form; the client keeps the session cookie."""
    response = client.post(
        "/signup", data={"email": email, "password": password, "password_confirm": password}
    )
    assert response.status_code == 200, response.text


def log_in(client: TestClient, email: str, password: str = PASSWORD) -> int:
    """Log in through the web form and return the final status code."""
    return client.post("/login", data={"email": email, "password": password}).status_code


@pytest.fixture
def other_client(app: FastAPI) -> Iterator[TestClient]:
    """A second browser on the same app, for wrong-user tests."""
    with TestClient(app) as test_client:
        yield test_client
