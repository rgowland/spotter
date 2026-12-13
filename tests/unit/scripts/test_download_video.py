"""Tests for scripts/download_video.py."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import download_video
from scripts.download_video import DownloadError, fetch_video_info, find_yt_dlp, main
from scripts.download_video import download_video as run_download

SAMPLE_URL = "https://www.youtube.com/shorts/da332Qv5HSM"


def _completed(
    stdout: str = "", stderr: str = "", returncode: int = 0
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["yt-dlp"], returncode=returncode, stdout=stdout, stderr=stderr
    )


def _patch_binaries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(download_video, "find_yt_dlp", lambda _p="yt-dlp": "yt-dlp")
    monkeypatch.setattr(download_video, "find_ffmpeg", lambda _p="ffmpeg": "ffmpeg")


def _patch_info(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        download_video,
        "fetch_video_info",
        lambda url, **_kwargs: download_video.VideoMetadata(
            id="da332Qv5HSM",
            title="Short",
            duration_s=15.0,
            uploader="Test",
            webpage_url=url,
        ),
    )


def test_find_yt_dlp_prefers_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shutil, "which", lambda cmd: f"/usr/bin/{cmd}")
    assert find_yt_dlp() == "/usr/bin/yt-dlp"


def test_find_yt_dlp_raises_when_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(shutil, "which", lambda _cmd: None)
    monkeypatch.setattr(download_video, "FALLBACK_YT_DLP", tmp_path / "missing-yt-dlp")
    with pytest.raises(DownloadError, match="yt-dlp was not found"):
        find_yt_dlp()


def test_fetch_video_info_parses_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_binaries(monkeypatch)
    payload = {
        "id": "da332Qv5HSM",
        "title": "Bouldering Short",
        "duration": 24,
        "uploader": "Climber",
        "webpage_url": SAMPLE_URL,
    }
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_args, **_kwargs: _completed(stdout=json.dumps(payload)),
    )
    info = fetch_video_info(SAMPLE_URL)
    assert info.id == "da332Qv5HSM"
    assert info.title == "Bouldering Short"
    assert info.duration_s == 24.0
    assert info.uploader == "Climber"


def test_fetch_video_info_rejects_non_http_url() -> None:
    with pytest.raises(DownloadError, match="http"):
        fetch_video_info("ftp://example.com/video.mp4")


def test_fetch_video_info_handles_failed_command(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_binaries(monkeypatch)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_args, **_kwargs: _completed(stderr="ERROR: Video unavailable", returncode=1),
    )
    with pytest.raises(DownloadError, match="Video unavailable"):
        fetch_video_info(SAMPLE_URL)


def test_download_video_returns_existing_when_not_overwriting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    existing = tmp_path / "da332Qv5HSM.mp4"
    existing.write_bytes(b"mp4data")

    _patch_binaries(monkeypatch)
    _patch_info(monkeypatch)

    def fail_if_called(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        raise AssertionError("subprocess.run should not be called when file already exists")

    monkeypatch.setattr(subprocess, "run", fail_if_called)
    out = run_download(SAMPLE_URL, output_dir=tmp_path, permission_confirmed=True)
    assert out == existing
    assert download_video.permission_record_path(existing).is_file()


def test_download_video_invokes_yt_dlp_and_returns_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_binaries(monkeypatch)
    _patch_info(monkeypatch)

    target = tmp_path / "da332Qv5HSM.mp4"
    seen_commands: list[list[str]] = []

    def fake_run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        seen_commands.append(command)
        target.write_bytes(b"fake-mp4")
        return _completed(stdout=f"{target}\n")

    monkeypatch.setattr(subprocess, "run", fake_run)
    out = run_download(SAMPLE_URL, output_dir=tmp_path, permission_confirmed=True, max_height=720)
    assert out == target
    assert "--merge-output-format" in seen_commands[0]
    assert "bv*[height<=720]+ba/b[height<=720]/b" in seen_commands[0]


def test_download_video_rejects_invalid_height(tmp_path: Path) -> None:
    with pytest.raises(DownloadError, match="max_height"):
        run_download(SAMPLE_URL, output_dir=tmp_path, permission_confirmed=True, max_height=0)


def test_main_cli_success_and_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "da332Qv5HSM.mp4"
    monkeypatch.setattr(download_video, "download_video", lambda *_args, **_kwargs: target)
    assert main([SAMPLE_URL, "--confirm-permission", "-o", str(tmp_path)]) == 0
    assert str(target) in capsys.readouterr().out

    def raise_error(*_args: object, **_kwargs: object) -> Path:
        raise DownloadError("boom")

    monkeypatch.setattr(download_video, "download_video", raise_error)
    assert main([SAMPLE_URL, "--confirm-permission"]) == 1
    assert "boom" in capsys.readouterr().err


def test_download_video_refuses_without_permission(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fail_if_called(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        raise AssertionError("nothing should run before permission is confirmed")

    monkeypatch.setattr(subprocess, "run", fail_if_called)
    with pytest.raises(DownloadError, match="permission"):
        run_download(SAMPLE_URL, output_dir=tmp_path, permission_confirmed=False)
    assert list(tmp_path.iterdir()) == []


def test_download_records_the_permission_beside_the_video(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_binaries(monkeypatch)
    _patch_info(monkeypatch)
    target = tmp_path / "da332Qv5HSM.mp4"

    def fake_run(_command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        target.write_bytes(b"fake-mp4")
        return _completed(stdout=f"{target}\n")

    monkeypatch.setattr(subprocess, "run", fake_run)
    run_download(SAMPLE_URL, output_dir=tmp_path, permission_confirmed=True)
    record = json.loads((tmp_path / "da332Qv5HSM.permission.json").read_text())
    assert record["webpage_url"] == SAMPLE_URL
    assert record["uploader"] == "Test"
    assert "copyright owner" in record["permission"]
    assert record["confirmed_on"]


def test_cli_refuses_without_confirm_permission(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([SAMPLE_URL, "-o", str(tmp_path)]) == 1
    assert "--confirm-permission" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []
