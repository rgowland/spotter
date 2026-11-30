"""Map wall-photo holds into the video (F3.4, REQ-VID-009; ADR 010).

The wall photo is matched to the video's background frame (no climber in it) with SIFT features,
a ratio test and a RANSAC homography: per wall section when the wall has sections, otherwise for
the whole photo. The camera is assumed steady, so one registration covers every frame.
Homographies map wall-photo pixels to video pixels.
"""

from collections.abc import Mapping, Sequence
from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray

from app.schemas.attempt import Homography, Registration, RegistrationMethod
from app.vision import sections as geometry
from app.vision.sections import Corner

MIN_INLIERS = 15
RATIO = 0.75  # Lowe's ratio test
REPROJECTION_PX = 4.0
MATCH_LONGEST_PX = 1600  # images are shrunk to this before matching
MIN_FRAME_SHARE = 0.05  # the photo must cover at least this share of the frame
MAX_FRAME_SHARE = 25.0  # ...and not absurdly more


def register(
    photo: NDArray[Any],
    frame: NDArray[Any],
    sections: Mapping[str, Sequence[Corner]] | None = None,
) -> Registration | None:
    """Find where the wall photo lands in a video frame.

    Args:
        photo: The wall photo, BGR, at its stored size.
        frame: The video's background frame, BGR, at the video's size.
        sections: Ordered corners (0-1 photo coordinates) of each wall section, by section ID.

    Returns:
        The registration, or None if the photo can't be found in the frame.
    """
    photo_points, frame_points = _matches(photo, frame)
    photo_h, photo_w = photo.shape[:2]
    frame_h, frame_w = frame.shape[:2]
    whole = _fit(photo_points, frame_points, (photo_w, photo_h), (frame_w, frame_h))
    found: dict[str, Homography] = {}
    for section_id, corners in (sections or {}).items():
        inside = [
            i
            for i, (x, y) in enumerate(photo_points)
            if geometry.contains(corners, x / photo_w, y / photo_h)
        ]
        fitted = _fit(
            [photo_points[i] for i in inside],
            [frame_points[i] for i in inside],
            (photo_w, photo_h),
            (frame_w, frame_h),
        )
        if fitted is not None:
            found[section_id] = fitted
    if whole is None and not found:
        return None
    return Registration(method=RegistrationMethod.FEATURES, whole=whole, sections=found)


def from_corners(
    photo_corners: Sequence[Corner],
    frame_corners: Sequence[Corner],
    photo_size: tuple[int, int],
    frame_size: tuple[int, int],
) -> Homography:
    """A section's homography from its corners tapped on the photo and on the video frame.

    Args:
        photo_corners: The section's ordered corners, 0-1 photo coordinates.
        frame_corners: The same corners in the same order, 0-1 video coordinates.
        photo_size: Photo width and height in pixels.
        frame_size: Video width and height in pixels.

    Returns:
        The homography from photo pixels to video pixels.
    """
    (pw, ph), (fw, fh) = photo_size, frame_size
    src = np.array([(x * pw, y * ph) for x, y in photo_corners], dtype=np.float32)
    dst = np.array([(x * fw, y * fh) for x, y in frame_corners], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(src, dst)
    return Homography(h=np.asarray(matrix, dtype=np.float64).tolist(), inliers=4)


def map_hold(
    registration: Registration,
    sections: Mapping[str, Sequence[Corner]],
    point: Corner,
    photo_size: tuple[int, int],
    frame_size: tuple[int, int],
) -> Corner | None:
    """Where a wall-photo point appears in the video.

    Args:
        registration: The attempt's registration.
        sections: Ordered corners of each wall section, by section ID.
        point: The point, 0-1 photo coordinates.
        photo_size: Photo width and height in pixels.
        frame_size: Video width and height in pixels.

    Returns:
        The point in 0-1 video coordinates, or None if no homography covers it.
    """
    homography = registration.whole
    for section_id, corners in sections.items():
        if section_id in registration.sections and geometry.contains(corners, *point):
            homography = registration.sections[section_id]
            break
    if homography is None:
        return None
    (pw, ph), (fw, fh) = photo_size, frame_size
    matrix = np.array(homography.h, dtype=np.float64)
    [(x, y)] = geometry.map_points(matrix, [(point[0] * pw, point[1] * ph)])
    return x / fw, y / fh


def _matches(
    photo: NDArray[Any], frame: NDArray[Any]
) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Matched keypoints, in each image's own full-size pixels."""
    sift = cv2.SIFT.create()
    small_photo, photo_scale = _shrink(photo)
    small_frame, frame_scale = _shrink(frame)
    photo_keys, photo_desc = sift.detectAndCompute(
        cv2.cvtColor(small_photo, cv2.COLOR_BGR2GRAY), None
    )
    frame_keys, frame_desc = sift.detectAndCompute(
        cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY), None
    )
    if photo_desc is None or frame_desc is None or len(photo_keys) < 2 or len(frame_keys) < 2:
        return [], []
    pairs = cv2.BFMatcher(cv2.NORM_L2).knnMatch(photo_desc, frame_desc, k=2)
    photo_points: list[tuple[float, float]] = []
    frame_points: list[tuple[float, float]] = []
    for pair in pairs:
        if len(pair) == 2 and pair[0].distance < RATIO * pair[1].distance:
            px, py = photo_keys[pair[0].queryIdx].pt
            fx, fy = frame_keys[pair[0].trainIdx].pt
            photo_points.append((px / photo_scale, py / photo_scale))
            frame_points.append((fx / frame_scale, fy / frame_scale))
    return photo_points, frame_points


def _fit(
    photo_points: list[tuple[float, float]],
    frame_points: list[tuple[float, float]],
    photo_size: tuple[int, int],
    frame_size: tuple[int, int],
) -> Homography | None:
    if len(photo_points) < MIN_INLIERS:
        return None
    src = np.array(photo_points, dtype=np.float32)
    dst = np.array(frame_points, dtype=np.float32)
    matrix, mask = cv2.findHomography(src, dst, cv2.RANSAC, REPROJECTION_PX)
    if matrix is None or mask is None:
        return None
    inliers = int(mask.sum())
    if inliers < MIN_INLIERS or not _plausible(matrix, photo_size, frame_size):
        return None
    return Homography(h=np.asarray(matrix, dtype=np.float64).tolist(), inliers=inliers)


def _plausible(
    matrix: NDArray[Any], photo_size: tuple[int, int], frame_size: tuple[int, int]
) -> bool:
    """The photo's outline must land as a convex shape of sensible size in the frame."""
    pw, ph = photo_size
    corners = geometry.map_points(
        np.asarray(matrix, dtype=np.float64), [(0, 0), (pw, 0), (pw, ph), (0, ph)]
    )
    contour = np.array(corners, dtype=np.float32)
    if not cv2.isContourConvex(contour):
        return False
    share = float(cv2.contourArea(contour)) / float(frame_size[0] * frame_size[1])
    return MIN_FRAME_SHARE <= share <= MAX_FRAME_SHARE


def _shrink(image: NDArray[Any]) -> tuple[NDArray[Any], float]:
    height, width = image.shape[:2]
    scale = min(1.0, MATCH_LONGEST_PX / max(width, height))
    if scale == 1.0:
        return image, 1.0
    size = (round(width * scale), round(height * scale))
    small: NDArray[Any] = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
    return small, scale
