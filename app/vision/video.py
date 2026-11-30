"""Video files: probe, convert and sample frames with ffmpeg and OpenCV (F3.2; ADR 010).

ffmpeg and ffprobe are system binaries, called as subprocesses with argument lists (never a
shell). Converted videos are H.264 MP4 at a fixed frame rate, with no audio, metadata or
chapters, so nothing about the phone, place or bystanders is kept (F8.8).
"""

import json
import logging
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray

from app.exceptions import InvalidVideo

logger = logging.getLogger(__name__)

PROBE_TIMEOUT_S = 30
CONVERT_TIMEOUT_S = 15 * 60


@dataclass(frozen=True)
class VideoInfo:
    """What ffprobe says about a video."""

    duration_s: float
    width: int
    height: int
    fps: float


def ffprobe_for(ffmpeg_path: str) -> str:
    """The ffprobe binary that sits beside an ffmpeg binary.

    Args:
        ffmpeg_path: The configured ffmpeg command or path.

    Returns:
        The matching ffprobe command or path.
    """
    path = Path(ffmpeg_path)
    return str(path.with_name(path.name.replace("ffmpeg", "ffprobe")))


def available(ffmpeg_path: str) -> bool:
    """Whether ffmpeg and ffprobe can be found.

    Args:
        ffmpeg_path: The configured ffmpeg command or path.

    Returns:
        True if both binaries exist.
    """
    return all(shutil.which(tool) for tool in (ffmpeg_path, ffprobe_for(ffmpeg_path)))


def probe(path: Path, ffmpeg_path: str = "ffmpeg") -> VideoInfo:
    """Read a video's duration, size and frame rate.

    Args:
        path: The video file.
        ffmpeg_path: The configured ffmpeg command (ffprobe is found beside it).

    Returns:
        The video's details.

    Raises:
        InvalidVideo: If the file isn't a readable video.
    """
    command = [
        ffprobe_for(ffmpeg_path), "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate:format=duration",
        "-print_format", "json", str(path),
    ]  # fmt: skip
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=PROBE_TIMEOUT_S, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise InvalidVideo(f"ffprobe failed: {error}") from error
    try:
        data: dict[str, Any] = json.loads(result.stdout or "{}")
        stream = data["streams"][0]
        duration = float(data["format"]["duration"])
        width, height = int(stream["width"]), int(stream["height"])
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise InvalidVideo("not a readable video") from error
    fps = _rate(stream.get("avg_frame_rate")) or _rate(stream.get("r_frame_rate"))
    if duration <= 0 or width <= 0 or height <= 0 or fps <= 0:
        raise InvalidVideo("not a readable video")
    return VideoInfo(duration_s=duration, width=width, height=height, fps=fps)


def convert(source: Path, target: Path, ffmpeg_path: str, fps: int, max_px: int) -> None:
    """Convert a video to browser-playable H.264 MP4 with nothing but the picture.

    Args:
        source: The uploaded video.
        target: Where to write the MP4.
        ffmpeg_path: The configured ffmpeg command.
        fps: Fixed output frame rate.
        max_px: Longest side of the output; smaller videos keep their size.

    Raises:
        InvalidVideo: If ffmpeg can't convert it.
    """
    # Fit inside max_px x max_px, keep the aspect ratio, never upscale, even dimensions.
    scale = (
        f"scale='if(gt(iw,ih),min(iw,{max_px}),-2)':'if(gt(iw,ih),-2,min(ih,{max_px}))',"
        "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    )
    command = [
        ffmpeg_path, "-y", "-nostdin", "-loglevel", "error", "-i", str(source),
        "-map", "0:v:0", "-an", "-sn", "-dn",
        "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", scale, "-r", str(fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-fflags", "+bitexact", "-flags:v", "+bitexact",
        str(target),
    ]  # fmt: skip
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=CONVERT_TIMEOUT_S, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise InvalidVideo(f"ffmpeg failed: {error}") from error
    if result.returncode != 0 or not target.is_file() or target.stat().st_size == 0:
        logger.warning("ffmpeg could not convert a video: %s", result.stderr.strip()[-500:])
        raise InvalidVideo("ffmpeg could not convert the video")


def sample_frames(path: Path, count: int) -> list[NDArray[Any]]:
    """Read frames spread evenly through a video.

    Args:
        path: The video file.
        count: How many frames to read (fewer if the video is shorter).

    Returns:
        BGR frames in time order.

    Raises:
        InvalidVideo: If no frame can be read.
    """
    capture = cv2.VideoCapture(str(path))
    try:
        total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if total <= 0:
            raise InvalidVideo("the video has no frames")
        indices = sorted({round(i * (total - 1) / max(1, count - 1)) for i in range(count)})
        frames: list[NDArray[Any]] = []
        for index in indices:
            capture.set(cv2.CAP_PROP_POS_FRAMES, index)
            ok, frame = capture.read()
            if ok:
                frames.append(frame)
    finally:
        capture.release()
    if not frames:
        raise InvalidVideo("the video has no readable frames")
    return frames


def encode_jpeg(image: NDArray[Any], quality: int = 88) -> bytes:
    """Encode a BGR image as JPEG.

    Args:
        image: The image.
        quality: JPEG quality, 1-100.

    Returns:
        JPEG bytes.
    """
    ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise InvalidVideo("cannot encode a frame")
    return bytes(np.asarray(encoded).tobytes())


def _rate(value: object) -> float:
    if not isinstance(value, str) or "/" not in value:
        return 0.0
    numerator, denominator = value.split("/", 1)
    try:
        return float(numerator) / float(denominator) if float(denominator) else 0.0
    except ValueError:
        return 0.0
