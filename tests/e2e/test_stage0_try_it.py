"""End-to-end checks of the stage 0 Try it scenarios (user manual) in a real browser."""

import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import Page, expect

from app.main import create_app
from tests.conftest import make_settings


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
        return port


@pytest.fixture
def live_url(tmp_path: Path) -> Iterator[str]:
    """Run the app on a free local port for the duration of a test."""
    port = _free_port()
    app = create_app(make_settings(tmp_path, port=port))
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if time.monotonic() > deadline:
            raise RuntimeError("server did not start")
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


def test_home_page_opens_in_browser(page: Page, live_url: str) -> None:
    page.goto(live_url)
    expect(page.get_by_role("heading", name="Ready to climb?")).to_be_visible()


def test_health_endpoint_reports_app_and_database_up(page: Page, live_url: str) -> None:
    page.goto(f"{live_url}/health")
    expect(page.locator("body")).to_contain_text('"database":"ok"')
