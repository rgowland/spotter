"""Tests for scripts/strip_metadata.py."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from scripts.strip_metadata import StripError, main, strip_all

GPS_IFD = 0x8825
ORIENTATION = 0x0112
MAKE = 0x010F
LOCATION = "+51.5074-000.1278/"
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


def _photo_with_gps(path: Path) -> None:
    exif = Image.Exif()
    exif[MAKE] = "Apple"
    exif[ORIENTATION] = 6  # stored sideways: viewers turn it 90 degrees clockwise
    exif[GPS_IFD] = {1: "N", 2: (51.0, 30.0, 27.0), 3: "W", 4: (0.0, 7.0, 40.0)}
    Image.new("RGB", (40, 20), (200, 30, 30)).save(path, format="JPEG", exif=exif)


def _video_with_location(path: Path) -> None:
    raw = path.with_name("raw.mov")
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=1",
            "-f", "lavfi", "-i", "sine=duration=1",
            "-c:v", "libx264", "-c:a", "aac", "-movflags", "use_metadata_tags",
            "-metadata", f"com.apple.quicktime.location.ISO6709={LOCATION}",
            "-metadata", "com.apple.quicktime.make=Apple",
            str(raw),
        ],
        check=True,
    )  # fmt: skip
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y", "-display_rotation", "90", "-i", str(raw),
            "-c", "copy", "-movflags", "use_metadata_tags", "-map_metadata", "0", str(path),
        ],
        check=True,
    )  # fmt: skip
    raw.unlink()


def _probe(path: Path) -> dict[str, object]:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    probe: dict[str, object] = json.loads(result.stdout)
    return probe


def test_photo_loses_gps_and_device_but_stays_upright(tmp_path: Path) -> None:
    photo = tmp_path / "wall.jpg"
    _photo_with_gps(photo)
    assert Image.open(photo).getexif().get_ifd(GPS_IFD)

    cleaned, skipped = strip_all([photo], ffmpeg=None)

    assert cleaned == [photo] and skipped == []
    with Image.open(photo) as image:
        assert len(image.getexif()) == 0
        assert "exif" not in image.info and "icc_profile" not in image.info
        assert image.size == (20, 40)  # the sideways photo was turned upright


def test_png_is_rewritten_without_text_chunks(tmp_path: Path) -> None:
    photo = tmp_path / "wall.png"
    info = PngInfo()
    info.add_text("Location", LOCATION)
    Image.new("RGB", (10, 10)).save(photo, pnginfo=info)

    strip_all([photo], ffmpeg=None)

    with Image.open(photo) as image:
        assert "Location" not in image.info


@needs_ffmpeg
def test_video_loses_location_device_and_audio_but_keeps_rotation(tmp_path: Path) -> None:
    video = tmp_path / "IMG_0001.mov"
    _video_with_location(video)
    assert LOCATION.encode() in video.read_bytes()

    strip_all([video], ffmpeg="ffmpeg")

    assert LOCATION.encode() not in video.read_bytes()
    assert b"Apple" not in video.read_bytes()
    probe = _probe(video)
    streams = probe["streams"]
    assert isinstance(streams, list)
    assert [s["codec_type"] for s in streams] == ["video"]
    rotations = [d.get("rotation") for d in streams[0].get("side_data_list", [])]
    assert 90 in rotations or -90 in rotations
    assert list(tmp_path.iterdir()) == [video]  # no temporary file left behind


def test_folders_are_walked_and_other_files_skipped(tmp_path: Path) -> None:
    session = tmp_path / "sessions" / "2026-12-20-gym-a"
    session.mkdir(parents=True)
    photo = session / "empty-wall.jpg"
    _photo_with_gps(photo)
    notes = session / "notes.md"
    notes.write_text("climber-003, 172 cm")

    cleaned, skipped = strip_all([tmp_path], ffmpeg=None)

    assert cleaned == [photo] and skipped == [notes]
    assert notes.read_text() == "climber-003, 172 cm"


def test_video_without_ffmpeg_fails(tmp_path: Path) -> None:
    video = tmp_path / "a.mp4"
    video.write_bytes(b"not really a video")
    with pytest.raises(StripError, match="ffmpeg"):
        strip_all([video], ffmpeg=None)


@needs_ffmpeg
def test_unreadable_video_fails_and_is_left_alone(tmp_path: Path) -> None:
    video = tmp_path / "broken.mp4"
    video.write_bytes(b"not really a video")
    with pytest.raises(StripError, match="broken.mp4"):
        strip_all([video], ffmpeg="ffmpeg")
    assert video.read_bytes() == b"not really a video"
    assert list(tmp_path.iterdir()) == [video]


def test_cli_reports_and_fails_on_missing_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    photo = tmp_path / "wall.jpg"
    _photo_with_gps(photo)
    assert main([str(photo)]) == 0
    assert "1 cleaned, 0 skipped" in capsys.readouterr().out

    assert main([str(tmp_path / "missing.jpg")]) == 1
    assert "Not found" in capsys.readouterr().err
