"""Tests for scripts/manage.py (admin commands)."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from app.config import get_settings
from scripts.manage import main

GOOD = "a-long-enough-password"


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("PORT", "8127")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def answers(*replies: str) -> Callable[[str], str]:
    queue = list(replies)
    return lambda _prompt: queue.pop(0)


def test_create_user_succeeds() -> None:
    assert main(["create-user", "--email", "ana@example.com"], answers(GOOD, GOOD)) == 0


def test_create_user_twice_fails() -> None:
    main(["create-user", "--email", "ana@example.com"], answers(GOOD, GOOD))
    assert main(["create-user", "--email", "ana@example.com"], answers(GOOD, GOOD)) == 1


def test_mismatched_passwords_fail() -> None:
    assert main(["create-user", "--email", "ana@example.com"], answers(GOOD, "other")) == 1


def test_weak_password_fails(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["create-user", "--email", "ana@example.com"], answers("short", "short"))
    assert code == 1 and "at least 8" in capsys.readouterr().err


def test_reset_password_succeeds() -> None:
    main(["create-user", "--email", "ana@example.com"], answers(GOOD, GOOD))
    new = "another-long-password"
    assert main(["reset-password", "--email", "ana@example.com"], answers(new, new)) == 0


def test_reset_password_for_unknown_email_fails() -> None:
    assert main(["reset-password", "--email", "nobody@example.com"], answers(GOOD, GOOD)) == 1
