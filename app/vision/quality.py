"""Background frame and video quality checks (F3.3, REQ-VID-008; ADR 010).

The frames are sampled evenly through the video. With a steady camera their median is the
empty wall (the background frame); the climber is what differs from it. Thresholds are
constants here, to be tuned on the evaluation videos.
"""

from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray

from app.schemas.attempt import IssueCode, QualityIssue

DARK_MEDIAN = 50  # median brightness (0-255) below this is too dark
CLIPPED_LEVEL = 250  # a pixel this bright is clipped white
CLIPPED_SHARE = 0.25  # more than this share of clipped pixels is too bright
MOVED_SHARE = 0.03  # camera shift over this share of the frame diagonal: the camera moved
MOTION_LEVEL = 35  # brightness difference from the background that counts as movement
CLIMBER_AREA = 0.005  # a moving region smaller than this share of the frame isn't a climber
CLIMBER_SEEN = 0.3  # the climber must be seen in at least this share of samples
EDGE_SHARE = 0.01  # within this share of the frame size counts as touching the edge
OUT_OF_FRAME_SHARE = 0.4  # touching an edge in more than this share of sightings: a warning
SHORT_SECONDS = 2.0
LOW_RESOLUTION_PX = 480
WORK_WIDTH = 320  # frames are shrunk to this width for the checks


def background_frame(samples: list[NDArray[Any]]) -> NDArray[Any]:
    """The median of the samples: the wall with the climber removed.

    Args:
        samples: BGR frames of equal size.

    Returns:
        The background frame, BGR.
    """
    stack = np.stack(samples)
    median: NDArray[Any] = np.median(stack, axis=0).astype(np.uint8)
    return median


def check_quality(
    samples: list[NDArray[Any]],
    background: NDArray[Any],
    duration_s: float,
    width: int,
    height: int,
) -> list[QualityIssue]:
    """Find what's wrong with a video, if anything.

    Args:
        samples: BGR frames sampled evenly through the video.
        background: Their median (background_frame).
        duration_s: The video's length.
        width: The video's width in pixels.
        height: The video's height in pixels.

    Returns:
        The issues found; blocking ones make the video too poor to analyse.
    """
    greys = [_small_grey(frame) for frame in samples]
    issues: list[QualityIssue] = []
    brightness = float(np.median(np.stack(greys)))
    if brightness < DARK_MEDIAN:
        issues.append(
            QualityIssue(
                code=IssueCode.TOO_DARK,
                message="The video is too dark. Film in better light, or turn on more lights.",
                blocking=True,
            )
        )
    clipped = float(np.mean([np.mean(grey >= CLIPPED_LEVEL) for grey in greys]))
    if clipped > CLIPPED_SHARE:
        issues.append(
            QualityIssue(
                code=IssueCode.TOO_BRIGHT,
                message="The video is too bright: much of the picture is washed out. "
                "Avoid filming into the sun or bright windows.",
                blocking=True,
            )
        )
    if _camera_shift(greys) > MOVED_SHARE:
        issues.append(
            QualityIssue(
                code=IssueCode.CAMERA_MOVED,
                message="The camera moved during the video. Use a tripod or prop the phone "
                "against something steady.",
                blocking=True,
            )
        )
    seen, at_edge = _climber_sightings(greys, _small_grey(background))
    if seen < CLIMBER_SEEN * len(greys):
        issues.append(
            QualityIssue(
                code=IssueCode.NO_CLIMBER,
                message="Spotter couldn't find a climber moving in the video. Make sure the "
                "whole climb is in view.",
                blocking=True,
            )
        )
    elif at_edge > OUT_OF_FRAME_SHARE * seen:
        issues.append(
            QualityIssue(
                code=IssueCode.OUT_OF_FRAME,
                message="The climber goes out of frame for part of the climb. Stand further "
                "back so the whole problem is in view.",
                blocking=False,
            )
        )
    if duration_s < SHORT_SECONDS:
        issues.append(
            QualityIssue(
                code=IssueCode.TOO_SHORT,
                message="The video is very short. Film the whole attempt, from before the "
                "start to after the top.",
                blocking=False,
            )
        )
    if min(width, height) < LOW_RESOLUTION_PX:
        issues.append(
            QualityIssue(
                code=IssueCode.LOW_RESOLUTION,
                message="The video's resolution is low, so small movements may be missed.",
                blocking=False,
            )
        )
    return issues


def _small_grey(frame: NDArray[Any]) -> NDArray[Any]:
    height, width = frame.shape[:2]
    size = (WORK_WIDTH, max(1, round(height * WORK_WIDTH / width)))
    small: NDArray[Any] = cv2.cvtColor(
        cv2.resize(frame, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY
    )
    return small


def _camera_shift(greys: list[NDArray[Any]]) -> float:
    """Largest shift between the first sample and any other, as a share of the diagonal."""
    if len(greys) < 2:
        return 0.0
    first = greys[0].astype(np.float32)
    window = cv2.createHanningWindow(first.shape[::-1], cv2.CV_32F)
    diagonal = float(np.hypot(*first.shape))
    largest = 0.0
    for grey in greys[1:]:
        (dx, dy), _ = cv2.phaseCorrelate(first, grey.astype(np.float32), window)
        largest = max(largest, float(np.hypot(dx, dy)) / diagonal)
    return largest


def _climber_sightings(greys: list[NDArray[Any]], background: NDArray[Any]) -> tuple[int, int]:
    """How many samples show a moving climber, and in how many it touches the frame edge."""
    height, width = background.shape[:2]
    kernel = np.ones((3, 3), np.uint8)
    seen = at_edge = 0
    for grey in greys:
        moving: Any = (cv2.absdiff(grey, background) > MOTION_LEVEL).astype(np.uint8)
        moving = cv2.morphologyEx(moving, cv2.MORPH_OPEN, kernel)
        moving = cv2.dilate(moving, kernel, iterations=2)
        contours, _ = cv2.findContours(moving, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) < CLIMBER_AREA * width * height:
            continue
        seen += 1
        x, y, w, h = cv2.boundingRect(largest)
        margin_x, margin_y = EDGE_SHARE * width, EDGE_SHARE * height
        if (
            x <= margin_x
            or y <= margin_y
            or x + w >= width - margin_x
            or y + h >= height - margin_y
        ):
            at_edge += 1
    return seen, at_edge
