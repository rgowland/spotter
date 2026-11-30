"""Tests for app/vision/video.py (ffmpeg and ffprobe must be installed)."""

from pathlib import Path

import numpy as np
import pytest

from app.exceptions import InvalidVideo
from app.vision import video
from tests.videos import make_video


def test_ffprobe_sits_beside_ffmpeg() -> None:
    assert video.ffprobe_for("ffmpeg") == "ffprobe"
    assert video.ffprobe_for("/opt/ff/bin/ffmpeg") == "/opt/ff/bin/ffprobe"


def test_available_finds_the_installed_tools() -> None:
    assert video.available("ffmpeg")
    assert not video.available("/nowhere/ffmpeg")


def test_probe_reads_size_length_and_rate(tmp_path: Path) -> None:
    info = video.probe(make_video(tmp_path / "a.mp4", seconds=2, fps=10))
    assert (info.width, info.height, info.fps) == (640, 480, 10)
    assert info.duration_s == pytest.approx(2.0, abs=0.2)


def test_probe_refuses_a_file_that_isnt_a_video(tmp_path: Path) -> None:
    path = tmp_path / "notes.mp4"
    path.write_text("hello")
    with pytest.raises(InvalidVideo):
        video.probe(path)


def test_probe_refuses_when_ffprobe_is_missing(tmp_path: Path) -> None:
    with pytest.raises(InvalidVideo):
        video.probe(make_video(tmp_path / "a.mp4", seconds=1), "/nowhere/ffmpeg")


def test_convert_shrinks_to_the_longest_side_with_even_dimensions(tmp_path: Path) -> None:
    target = tmp_path / "out.mp4"
    video.convert(make_video(tmp_path / "a.mp4", seconds=1), target, "ffmpeg", 24, 321)
    info = video.probe(target)
    assert info.width == 320 and info.height % 2 == 0 and info.fps == 24


def test_convert_refuses_what_ffmpeg_cant_read(tmp_path: Path) -> None:
    source = tmp_path / "bad.mov"
    source.write_bytes(b"\x00" * 100)
    with pytest.raises(InvalidVideo):
        video.convert(source, tmp_path / "out.mp4", "ffmpeg", 30, 1280)
    with pytest.raises(InvalidVideo):
        video.convert(source, tmp_path / "out.mp4", "/nowhere/ffmpeg", 30, 1280)


def test_sample_frames_spreads_samples_through_the_video(tmp_path: Path) -> None:
    frames = video.sample_frames(make_video(tmp_path / "a.mp4", seconds=2, fps=10), 5)
    assert len(frames) == 5 and frames[0].shape == (480, 640, 3)


def test_sample_frames_refuses_a_file_without_frames(tmp_path: Path) -> None:
    path = tmp_path / "empty.mp4"
    path.write_bytes(b"")
    with pytest.raises(InvalidVideo):
        video.sample_frames(path, 5)


def test_encode_jpeg() -> None:
    assert video.encode_jpeg(np.zeros((10, 10, 3), np.uint8))[:2] == b"\xff\xd8"


@pytest.mark.parametrize(
    ("value", "rate"),
    [("30/1", 30.0), ("30000/1001", 29.97), ("0/0", 0.0), (None, 0.0), ("x/y", 0.0)],
)
def test_frame_rates_are_parsed_safely(value: object, rate: float) -> None:
    assert video._rate(value) == pytest.approx(rate, abs=0.01)
