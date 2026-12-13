"""Remove location and other identifying metadata from evaluation photos and videos, in place.

Contributors send original files, which can carry GPS position, device details and times. The
app strips these on upload (ADR 008, ADR 010), but the private evaluation folder holds the
originals, so run this on every file as it arrives.

- Photos (.jpg, .jpeg, .png) are turned upright and saved as fresh files with no EXIF, XMP or
  ICC data. JPEGs are re-encoded once at high quality.
- Videos (.mp4, .mov, .m4v) keep their video stream bit for bit (no re-encoding, rotation kept)
  but lose all metadata, chapters, audio (it can record bystanders) and data tracks.

Usage:
    uv run python -m scripts.strip_metadata PATH [PATH ...]

A folder is processed recursively. Other file types are listed as skipped and left alone.
"""

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path

from PIL import Image, ImageOps

PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v"}
JPEG_QUALITY = 95
FFMPEG_TIMEOUT_S = 15 * 60


class StripError(RuntimeError):
    """Raised when a file cannot be cleaned."""


def strip_photo(path: Path) -> None:
    """Rewrite a photo upright, with no metadata.

    Args:
        path: The photo, replaced in place.
    """
    with Image.open(path) as source:
        upright = ImageOps.exif_transpose(source)
        image = upright.convert("RGB") if path.suffix.lower() != ".png" else upright.copy()
    temp = path.with_name(f".{path.name}.stripping")
    try:
        if path.suffix.lower() == ".png":
            image.save(temp, format="PNG")
        else:
            image.save(temp, format="JPEG", quality=JPEG_QUALITY)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def strip_video(path: Path, ffmpeg: str) -> None:
    """Copy a video's picture into a new file with no metadata, audio or data tracks.

    Args:
        path: The video, replaced in place.
        ffmpeg: The ffmpeg command.
    """
    temp = path.with_name(f".{path.name}.stripping{path.suffix}")
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-c",
        "copy",
        "-map_metadata",
        "-1",
        "-map_metadata:s:v",
        "-1",
        "-map_chapters",
        "-1",
        "-an",
        "-sn",
        "-dn",
        str(temp),
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_S, check=False
        )
        if result.returncode != 0:
            detail = result.stderr.strip().splitlines()
            raise StripError(f"ffmpeg failed on {path}: {detail[-1] if detail else 'no output'}")
        os.replace(temp, path)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise StripError(f"ffmpeg failed on {path}: {error}") from error
    finally:
        temp.unlink(missing_ok=True)


def _files(paths: Sequence[Path]) -> Iterator[Path]:
    for path in paths:
        if path.is_dir():
            yield from sorted(p for p in path.rglob("*") if p.is_file())
        else:
            yield path


def strip_all(paths: Sequence[Path], ffmpeg: str | None) -> tuple[list[Path], list[Path]]:
    """Clean every photo and video under the given paths.

    Args:
        paths: Files or folders.
        ffmpeg: The ffmpeg command, or None if it isn't installed.

    Returns:
        The files cleaned, and the files skipped (other types).
    """
    cleaned: list[Path] = []
    skipped: list[Path] = []
    for path in _files(paths):
        if not path.is_file():
            raise StripError(f"Not found: {path}")
        suffix = path.suffix.lower()
        if path.name.startswith("."):
            skipped.append(path)
        elif suffix in PHOTO_SUFFIXES:
            strip_photo(path)
            cleaned.append(path)
        elif suffix in VIDEO_SUFFIXES:
            if ffmpeg is None:
                raise StripError("ffmpeg was not found; it's needed to clean videos.")
            strip_video(path, ffmpeg)
            cleaned.append(path)
        else:
            skipped.append(path)
    return cleaned, skipped


def main(argv: Sequence[str] | None = None) -> int:
    """Clean the files named on the command line.

    Args:
        argv: Arguments (defaults to sys.argv[1:]).

    Returns:
        Exit code: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(prog="strip_metadata", description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path, help="Photos, videos or folders")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg command (default: ffmpeg)")
    args = parser.parse_args(argv)
    try:
        cleaned, skipped = strip_all(args.paths, shutil.which(args.ffmpeg))
    except (StripError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1
    for path in cleaned:
        print(f"cleaned  {path}")
    for path in skipped:
        print(f"skipped  {path}")
    print(f"{len(cleaned)} cleaned, {len(skipped)} skipped")
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
