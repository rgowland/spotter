"""Tests for app/vision/registration.py on the synthetic home wall."""

import cv2
import numpy as np
import pytest

from app.schemas.attempt import Homography, Registration, RegistrationMethod
from app.vision import registration
from tests.images import HOME_H, HOME_HOLDS, HOME_SECTION, HOME_W, home_wall_image
from tests.videos import VIDEO_H, VIDEO_W, photo_point_in_video, photo_to_video_matrix

PHOTO = cv2.cvtColor(np.asarray(home_wall_image()), cv2.COLOR_RGB2BGR)
FRAME = cv2.warpPerspective(PHOTO, photo_to_video_matrix(), (VIDEO_W, VIDEO_H))
SIZES = ((HOME_W, HOME_H), (VIDEO_W, VIDEO_H))


def _error(found: Registration, sections: dict[str, list[tuple[float, float]]]) -> float:
    errors = []
    for point in HOME_HOLDS:
        mapped = registration.map_hold(found, sections, point, *SIZES)
        assert mapped is not None
        errors.append(float(np.hypot(*np.subtract(mapped, photo_point_in_video(point)))))
    return max(errors)


def test_the_whole_photo_is_found_in_the_frame() -> None:
    found = registration.register(PHOTO, FRAME)
    assert found is not None and found.whole is not None and found.sections == {}
    assert found.whole.inliers >= registration.MIN_INLIERS
    assert _error(found, {}) < 0.005


def test_sections_get_their_own_homography() -> None:
    sections = {"7": HOME_SECTION}
    found = registration.register(PHOTO, FRAME, sections)
    assert found is not None and "7" in found.sections
    assert _error(found, sections) < 0.005


def test_a_featureless_frame_cannot_be_registered() -> None:
    assert registration.register(PHOTO, np.full((VIDEO_H, VIDEO_W, 3), 128, np.uint8)) is None


def test_corners_give_an_exact_homography() -> None:
    frame_corners = [photo_point_in_video(c) for c in HOME_SECTION]
    homography = registration.from_corners(HOME_SECTION, frame_corners, *SIZES)
    found = Registration(method=RegistrationMethod.MANUAL, sections={"1": homography})
    assert _error(found, {"1": HOME_SECTION}) < 1e-6


def test_points_outside_every_registered_section_are_not_mapped() -> None:
    homography = Homography(h=np.eye(3).tolist(), inliers=4)
    found = Registration(method=RegistrationMethod.MANUAL, sections={"1": homography})
    assert registration.map_hold(found, {"1": HOME_SECTION}, (0.02, 0.02), *SIZES) is None


def test_an_implausible_homography_is_rejected() -> None:
    squash = np.array([[0.001, 0, 0], [0, 0.001, 0], [0, 0, 1]])
    assert not registration._plausible(squash, (HOME_W, HOME_H), (VIDEO_W, VIDEO_H))


@pytest.mark.parametrize("size", [(800, 600), (4000, 3000)])
def test_large_images_are_shrunk_before_matching(size: tuple[int, int]) -> None:
    image = np.zeros((size[1], size[0], 3), np.uint8)
    small, scale = registration._shrink(image)
    assert max(small.shape[:2]) <= registration.MATCH_LONGEST_PX
    assert scale == min(1.0, registration.MATCH_LONGEST_PX / max(size))
