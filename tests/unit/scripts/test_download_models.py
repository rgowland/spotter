"""Tests for scripts/download_models.py (pinned model files, ADR 005 and ADR 011)."""

import hashlib
import io
from collections.abc import Iterator
from pathlib import Path
from typing import IO

import pytest

from app.config import get_settings
from scripts import download_models
from scripts.download_models import DownloadError, ModelFile, fetch, is_current, main

CONTENT = b"model bytes " * 1000
GOOD = ModelFile(
    name="Test model",
    file="test.onnx",
    url="https://example.invalid/test.onnx",
    sha256=hashlib.sha256(CONTENT).hexdigest(),
    size=len(CONTENT),
    licence="Apache-2.0",
)


def serving(content: bytes) -> tuple[list[str], download_models.Opener]:
    calls: list[str] = []

    def opener(url: str) -> IO[bytes]:
        calls.append(url)
        return io.BytesIO(content)

    return calls, opener


def test_fetch_downloads_and_checks_the_file(tmp_path: Path) -> None:
    _, opener = serving(CONTENT)
    path = fetch(GOOD, tmp_path / "weights", opener)
    assert path.read_bytes() == CONTENT and is_current(GOOD, tmp_path / "weights")


def test_a_file_already_there_is_not_downloaded_again(tmp_path: Path) -> None:
    (tmp_path / "test.onnx").write_bytes(CONTENT)
    calls, opener = serving(CONTENT)
    fetch(GOOD, tmp_path, opener)
    assert calls == []


def test_a_changed_file_is_refused_and_not_kept(tmp_path: Path) -> None:
    _, opener = serving(b"something else")
    with pytest.raises(DownloadError, match="doesn't match"):
        fetch(GOOD, tmp_path, opener)
    assert list(tmp_path.iterdir()) == []


def test_a_wrong_file_on_disk_is_replaced(tmp_path: Path) -> None:
    (tmp_path / "test.onnx").write_bytes(b"old")
    _, opener = serving(CONTENT)
    fetch(GOOD, tmp_path, opener)
    assert (tmp_path / "test.onnx").read_bytes() == CONTENT


def test_a_failed_download_leaves_nothing(tmp_path: Path) -> None:
    def broken(url: str) -> IO[bytes]:
        raise OSError("network down")

    with pytest.raises(DownloadError, match="network down"):
        fetch(GOOD, tmp_path, broken)
    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def weights(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.setenv("PORT", "8127")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setattr(download_models, "MODELS", [GOOD])
    get_settings.cache_clear()
    yield tmp_path / "data" / "weights"
    get_settings.cache_clear()


def test_check_reports_missing_files(weights: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--check"]) == 1
    assert "missing test.onnx" in capsys.readouterr().out


def test_main_downloads_then_check_passes(weights: Path) -> None:
    _, opener = serving(CONTENT)
    assert main([], opener) == 0
    assert main(["--check"]) == 0


def test_main_fails_on_a_bad_download(weights: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, opener = serving(b"bad")
    assert main([], opener) == 1
    assert "doesn't match" in capsys.readouterr().err


def test_the_depth_model_is_pinned() -> None:
    [depth] = [m for m in download_models.MODELS if "Depth" in m.name]
    assert len(depth.sha256) == 64 and "/resolve/" in depth.url and depth.licence == "Apache-2.0"
    assert download_models.DEPTH_REVISION in depth.url
