"""Synthetic attempt videos for tests, rendered from the synthetic home wall through ffmpeg.

The camera looks at the wall through a known perspective (VIDEO_CORNERS), so registration can be
checked against the truth. A "climber" (a dark figure) moves up the wall unless told not to.
"""

import random
import subprocess
from pathlib import Path

import cv2
import numpy as np
from numpy.typing import NDArray
from PIL import Image

from tests.images import HOME_H, HOME_W, home_wall_image

VIDEO_W, VIDEO_H = 640, 480
# Where the wall photo's corners land in the video frame (fractions): the camera stands a little
# to the left and below, further back than the photographer.
VIDEO_CORNERS = [(0.10, 0.06), (0.92, 0.10), (0.88, 0.95), (0.06, 0.92)]


def photo_to_video_matrix() -> NDArray[np.float64]:
    """Homography from wall-photo pixels to video pixels (the truth registration should find)."""
    src = np.array([(0, 0), (HOME_W, 0), (HOME_W, HOME_H), (0, HOME_H)], dtype=np.float32)
    dst = np.array([(x * VIDEO_W, y * VIDEO_H) for x, y in VIDEO_CORNERS], dtype=np.float32)
    return cv2.getPerspectiveTransform(src, dst).astype(np.float64)


def photo_point_in_video(point: tuple[float, float]) -> tuple[float, float]:
    """Where a fractional wall-photo point appears in the video (fractions of the frame)."""
    x, y = point[0] * HOME_W, point[1] * HOME_H
    out = cv2.perspectiveTransform(np.array([[[x, y]]], dtype=np.float64), photo_to_video_matrix())[
        0
    ][0]
    return float(out[0] / VIDEO_W), float(out[1] / VIDEO_H)


def make_video(
    path: Path,
    *,
    seconds: float = 3.0,
    fps: int = 10,
    climber: bool = True,
    climber_x: float = 0.5,
    brightness: float = 1.0,
    shake: float = 0.0,
    plain_wall: bool = False,
    codec: str = "libx264",
    location: bool = False,
    audio: bool = False,
) -> Path:
    """Render a synthetic attempt video and encode it with ffmpeg.

    Args:
        path: Output file; its suffix picks the container (.mp4 or .mov).
        seconds: Length.
        fps: Frame rate.
        climber: Whether a climber moves up the wall.
        climber_x: The climber's horizontal position (fraction); near 0 goes out of frame.
        brightness: Multiplier for every pixel (e.g. 0.15 for a dark video).
        shake: Random camera shift per frame, as a fraction of the frame width.
        plain_wall: A featureless grey wall instead of the home wall (registration fails).
        codec: ffmpeg video encoder, e.g. libx264 or libx265 (an iPhone-style HEVC).
        location: Add location metadata, as phones do.
        audio: Add an audio track.

    Returns:
        The path.
    """
    if plain_wall:
        wall = np.full((HOME_H, HOME_W, 3), 128, np.uint8)
    else:
        wall = np.asarray(home_wall_image())
    background = cv2.warpPerspective(
        wall, photo_to_video_matrix(), (VIDEO_W, VIDEO_H), borderValue=(70, 90, 70)
    )
    rng = random.Random(3)
    frames = int(seconds * fps)
    command = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VIDEO_W}x{VIDEO_H}", "-r", str(fps),
        "-i", "-",
    ]  # fmt: skip
    if audio:
        command += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
    command += ["-c:v", codec, "-pix_fmt", "yuv420p"]
    if codec == "libx265":
        command += ["-tag:v", "hvc1", "-x265-params", "log-level=error"]
    if audio:
        command += ["-c:a", "aac", "-shortest"]
    if location:
        command += [
            "-metadata", "location=+51.5033-000.1196/",
            "-metadata", "com.apple.quicktime.location.ISO6709=+51.5033-000.1196/",
            "-metadata", "make=TestPhone",
            "-movflags", "use_metadata_tags",
        ]  # fmt: skip
    command.append(str(path))
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    assert process.stdin is not None
    for index in range(frames):
        frame = background.copy()
        if climber:
            progress = index / max(1, frames - 1)
            cx = int(climber_x * VIDEO_W)
            cy = int((0.85 - 0.6 * progress) * VIDEO_H)
            cv2.ellipse(frame, (cx, cy), (28, 60), 0, 0, 360, (25, 35, 90), -1)  # body
            cv2.circle(frame, (cx, cy - 75), 16, (200, 160, 130), -1)  # head
            arm = int(40 * np.sin(index / 2))
            cv2.line(frame, (cx, cy - 40), (cx + 50, cy - 90 + arm), (25, 35, 90), 12)
            cv2.line(frame, (cx, cy - 40), (cx - 50, cy - 90 - arm), (25, 35, 90), 12)
        if shake:
            dx = rng.uniform(-shake, shake) * VIDEO_W
            dy = rng.uniform(-shake, shake) * VIDEO_W
            frame = cv2.warpAffine(
                frame, np.array([[1, 0, dx], [0, 1, dy]], dtype=np.float32), (VIDEO_W, VIDEO_H)
            )
        if brightness != 1.0:
            frame = np.clip(frame.astype(np.float32) * brightness, 0, 255).astype(np.uint8)
        process.stdin.write(np.ascontiguousarray(frame).tobytes())
    process.stdin.close()
    assert process.wait() == 0
    return path


def probe(path: Path) -> dict[str, object]:
    """ffprobe a file: its streams and format tags, as JSON."""
    import json

    out = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    result: dict[str, object] = json.loads(out)
    return result


def frame_image(path: Path) -> Image.Image:
    """The first frame of a video, for eyeballing in a failing test."""
    capture = cv2.VideoCapture(str(path))
    ok, frame = capture.read()
    capture.release()
    assert ok
    return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
