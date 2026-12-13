"""Download a single video (e.g. from YouTube) to a local folder using yt-dlp.

Only download videos you have permission to use: the copyright owner (usually the uploader) must
have agreed. The script refuses to run until you confirm this, and records the confirmation in a
`<id>.permission.json` file next to the video.

Usage:
    uv run python -m scripts.download_video --confirm-permission \
        https://www.youtube.com/shorts/da332Qv5HSM
"""

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

DEFAULT_OUTPUT_DIR = Path("data/downloads")
FALLBACK_YT_DLP = Path("/opt/homebrew/bin/yt-dlp")
FALLBACK_FFMPEG = Path("/opt/homebrew/bin/ffmpeg")
INFO_TIMEOUT_S = 60
DOWNLOAD_TIMEOUT_S = 15 * 60
PERMISSION_MESSAGE = (
    "Confirm you have permission from the video's copyright owner before downloading it "
    "(--confirm-permission, or permission_confirmed=True)."
)


class DownloadError(RuntimeError):
    """Raised when a video cannot be inspected or downloaded."""


@dataclass(frozen=True)
class VideoMetadata:
    """Metadata returned by yt-dlp for a single video."""

    id: str
    title: str
    duration_s: float | None
    uploader: str | None
    webpage_url: str


def _find_binary(configured: str, fallback: Path) -> str | None:
    found = shutil.which(configured)
    if found:
        return found
    if configured == fallback.name and fallback.is_file():
        return str(fallback)
    return None


def find_yt_dlp(yt_dlp_path: str = "yt-dlp") -> str:
    """Locate the yt-dlp executable or raise DownloadError.

    Args:
        yt_dlp_path: Configured yt-dlp command name or path.

    Returns:
        Resolved path to the yt-dlp binary.
    """
    resolved = _find_binary(yt_dlp_path, FALLBACK_YT_DLP)
    if resolved is None:
        raise DownloadError(
            "yt-dlp was not found. Install it (e.g. `brew install yt-dlp`) or pass yt_dlp_path."
        )
    return resolved


def find_ffmpeg(ffmpeg_path: str = "ffmpeg") -> str | None:
    """Locate ffmpeg if installed, so yt-dlp can merge video and audio streams.

    Args:
        ffmpeg_path: Configured ffmpeg command name or path.

    Returns:
        Resolved path to ffmpeg, or None if unavailable.
    """
    return _find_binary(ffmpeg_path, FALLBACK_FFMPEG)


def _validate_url(url: str) -> str:
    cleaned = url.strip()
    if not cleaned.startswith(("http://", "https://")):
        raise DownloadError(f"Expected an http(s) URL, got: {url!r}")
    return cleaned


def _run(command: list[str], timeout_s: int) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise DownloadError(f"Command failed: {error}") from error
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or f"exit code {result.returncode}"
        raise DownloadError(f"yt-dlp failed: {detail.splitlines()[-1]}")
    return result


def fetch_video_info(url: str, *, yt_dlp_path: str = "yt-dlp") -> VideoMetadata:
    """Fetch metadata for a single video URL without downloading it.

    Args:
        url: Video URL (e.g. YouTube watch or Shorts URL).
        yt_dlp_path: yt-dlp command name or path.

    Returns:
        Basic metadata for the video.
    """
    target_url = _validate_url(url)
    yt_dlp = find_yt_dlp(yt_dlp_path)
    command = [
        yt_dlp,
        "--no-playlist",
        "--dump-single-json",
        "--no-warnings",
        target_url,
    ]
    result = _run(command, timeout_s=INFO_TIMEOUT_S)
    try:
        raw: dict[str, Any] = json.loads(result.stdout)
        video_id = str(raw["id"])
        title = str(raw.get("title") or video_id)
    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise DownloadError("Could not parse video metadata from yt-dlp.") from error
    duration_raw = raw.get("duration")
    duration_s = float(duration_raw) if isinstance(duration_raw, (int, float)) else None
    uploader_raw = raw.get("uploader")
    uploader = str(uploader_raw) if uploader_raw else None
    webpage_url = str(raw.get("webpage_url") or target_url)
    return VideoMetadata(
        id=video_id,
        title=title,
        duration_s=duration_s,
        uploader=uploader,
        webpage_url=webpage_url,
    )


def permission_record_path(video: Path) -> Path:
    """Return where the permission record for a downloaded video is kept.

    Args:
        video: Path to the downloaded video.

    Returns:
        Path of the JSON file beside it, `<id>.permission.json`.
    """
    return video.with_suffix(".permission.json")


def _record_permission(video: Path, info: VideoMetadata) -> None:
    record = {
        **asdict(info),
        "permission": "confirmed by the user: the copyright owner agreed to this use",
        "confirmed_on": date.today().isoformat(),
    }
    permission_record_path(video).write_text(json.dumps(record, indent=2) + "\n")


def download_video(
    url: str,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    *,
    permission_confirmed: bool,
    max_height: int = 720,
    overwrite: bool = False,
    yt_dlp_path: str = "yt-dlp",
    ffmpeg_path: str = "ffmpeg",
) -> Path:
    """Download a single video as an MP4 file and return its local path.

    Args:
        url: Video URL (e.g. YouTube watch or Shorts URL).
        output_dir: Directory where the downloaded MP4 is stored.
        permission_confirmed: The user confirms the copyright owner agreed to this use. Nothing
            is downloaded without it; the confirmation is recorded beside the video.
        max_height: Maximum video height in pixels (default 720).
        overwrite: Whether to re-download if the target file already exists.
        yt_dlp_path: yt-dlp command name or path.
        ffmpeg_path: ffmpeg command name or path for merging streams.

    Returns:
        Path to the downloaded MP4 file.
    """
    if not permission_confirmed:
        raise DownloadError(PERMISSION_MESSAGE)
    if max_height <= 0:
        raise DownloadError("max_height must be positive.")
    target_url = _validate_url(url)
    yt_dlp = find_yt_dlp(yt_dlp_path)
    ffmpeg = find_ffmpeg(ffmpeg_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    info = fetch_video_info(target_url, yt_dlp_path=yt_dlp)
    expected_mp4 = output_dir / f"{info.id}.mp4"
    if expected_mp4.is_file() and not overwrite:
        _record_permission(expected_mp4, info)
        return expected_mp4

    fmt = f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b"
    command = [
        yt_dlp,
        "--no-playlist",
        "--no-warnings",
        "-f",
        fmt,
        "--merge-output-format",
        "mp4",
        "-o",
        str(output_dir / "%(id)s.%(ext)s"),
        "--print",
        "after_move:filepath",
    ]
    if overwrite:
        command.append("--force-overwrites")
    if ffmpeg is not None:
        command.extend(["--ffmpeg-location", str(Path(ffmpeg).parent)])
    command.append(target_url)

    result = _run(command, timeout_s=DOWNLOAD_TIMEOUT_S)
    printed_lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    downloaded = Path(printed_lines[-1]) if printed_lines else expected_mp4
    if not downloaded.is_file():
        raise DownloadError(f"Expected downloaded video at {downloaded}, but it was not created.")
    _record_permission(downloaded, info)
    return downloaded


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for downloading a video to a local folder.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).

    Returns:
        Process exit code: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(prog="download_video", description=__doc__.splitlines()[0])
    parser.add_argument("url", help="Video URL (e.g. YouTube watch or Shorts link)")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Destination folder (default: data/downloads)",
    )
    parser.add_argument(
        "--max-height",
        type=int,
        default=720,
        help="Maximum video height in pixels (default: 720)",
    )
    parser.add_argument(
        "--confirm-permission",
        action="store_true",
        help="Confirm the video's copyright owner agreed to this use (required)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Re-download even if the MP4 already exists in output-dir",
    )
    args = parser.parse_args(argv)
    try:
        path = download_video(
            args.url,
            output_dir=args.output_dir,
            permission_confirmed=args.confirm_permission,
            max_height=args.max_height,
            overwrite=args.overwrite,
        )
    except DownloadError as error:
        print(str(error), file=sys.stderr)
        return 1
    print(path)
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
