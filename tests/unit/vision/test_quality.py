"""Tests for app/vision/quality.py, on frames drawn directly (no video files)."""

import numpy as np

from app.schemas.attempt import IssueCode
from app.vision import quality


def _frames(count: int = 20, brightness: int = 120, climber: bool = True) -> list[np.ndarray]:
    rng = np.random.default_rng(1)
    wall = rng.integers(brightness - 20, brightness + 20, (480, 640, 3)).astype(np.uint8)
    frames = []
    for i in range(count):
        frame = wall.copy()
        if climber:
            y = 380 - i * 15
            frame[y - 60 : y + 60, 290:350] = 20
        frames.append(frame)
    return frames


def _codes(
    frames: list[np.ndarray], duration: float = 10.0, size: tuple[int, int] = (640, 480)
) -> dict[IssueCode, bool]:
    background = quality.background_frame(frames)
    issues = quality.check_quality(frames, background, duration, *size)
    return {issue.code: issue.blocking for issue in issues}


def test_a_steady_clear_climb_has_no_issues() -> None:
    assert _codes(_frames()) == {}


def test_the_background_frame_removes_the_climber() -> None:
    frames = _frames()
    background = quality.background_frame(frames)
    assert background[300:320, 300:340].mean() > 80  # the wall, not the dark climber


def test_washed_out_video_is_too_bright() -> None:
    frames = [np.full((480, 640, 3), 255, np.uint8) for _ in range(10)]
    assert _codes(frames)[IssueCode.TOO_BRIGHT] is True


def test_short_and_low_resolution_videos_get_warnings() -> None:
    codes = _codes(_frames(), duration=1.0, size=(426, 240))
    assert codes == {IssueCode.TOO_SHORT: False, IssueCode.LOW_RESOLUTION: False}


def test_a_single_frame_cannot_show_camera_movement() -> None:
    assert quality._camera_shift([np.zeros((10, 10), np.uint8)]) == 0.0
