"""Wall sections: corner order, perspective correction and inside tests (F2.14, ADR 009).

A section is four corners in 0-1 photo coordinates. Its plane is the flat wall seen straight on.
Plane fractions (u, v) run from 0 at the section's top-left to 1 at its bottom-right.
"""

import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray

from app.exceptions import InvalidPhoto, InvalidSection

Corner = tuple[float, float]
MIN_AREA_FRACTION = 0.01  # a section must cover at least 1% of the photo
INVALID_MESSAGE = "Tap four corners that make a four-sided shape around a flat part of the wall"


def order_corners(points: Sequence[Corner], photo_w: int, photo_h: int) -> list[Corner]:
    """Sort four tapped corners into top-left, top-right, bottom-right, bottom-left.

    Args:
        points: Four corners in 0-1 photo coordinates, in any order.
        photo_w: Photo width in pixels (corners are compared in pixels).
        photo_h: Photo height in pixels.

    Returns:
        The corners in order.

    Raises:
        InvalidSection: If they aren't four corners of a convex shape covering enough photo.
    """
    if len(points) != 4:
        raise InvalidSection(INVALID_MESSAGE)
    pixels = [(x * photo_w, y * photo_h) for x, y in points]
    cx = sum(x for x, _ in pixels) / 4
    cy = sum(y for _, y in pixels) / 4
    # Clockwise on screen (y points down), starting from the corner nearest the top-left.
    by_angle = sorted(range(4), key=lambda i: math.atan2(pixels[i][1] - cy, pixels[i][0] - cx))
    start = min(range(4), key=lambda k: pixels[by_angle[k]][0] + pixels[by_angle[k]][1])
    order = by_angle[start:] + by_angle[:start]
    ordered = [pixels[i] for i in order]
    if not _convex(ordered) or _area(ordered) < MIN_AREA_FRACTION * photo_w * photo_h:
        raise InvalidSection(INVALID_MESSAGE)
    return [points[i] for i in order]


def plane_size(
    corners: Sequence[Corner],
    photo_w: int,
    photo_h: int,
    width_m: float | None = None,
    height_m: float | None = None,
) -> tuple[float, float]:
    """The section's width and height in its own plane.

    Args:
        corners: Ordered corners (0-1 photo coordinates).
        photo_w: Photo width in pixels.
        photo_h: Photo height in pixels.
        width_m: Real width, if known.
        height_m: Real height, if known.

    Returns:
        The real size in metres if given; otherwise the size in photo pixels, estimated from the
        average lengths of opposite sides (proportions only, no scale).
    """
    if width_m and height_m:
        return width_m, height_m
    tl, tr, br, bl = [(x * photo_w, y * photo_h) for x, y in corners]
    width = (math.dist(tl, tr) + math.dist(bl, br)) / 2
    height = (math.dist(tl, bl) + math.dist(tr, br)) / 2
    return width, height


def photo_to_plane(
    corners: Sequence[Corner], photo_w: int, photo_h: int, out_w: float, out_h: float
) -> NDArray[np.float64]:
    """Homography from photo pixels to a straight-on view of the section of out_w x out_h.

    Args:
        corners: Ordered corners (0-1 photo coordinates).
        photo_w: Photo width in pixels.
        photo_h: Photo height in pixels.
        out_w: Width of the straight-on view (any units).
        out_h: Height of the straight-on view.

    Returns:
        A 3x3 matrix.
    """
    src = np.array([(x * photo_w, y * photo_h) for x, y in corners], dtype=np.float32)
    dst = np.array([(0, 0), (out_w, 0), (out_w, out_h), (0, out_h)], dtype=np.float32)
    matrix: NDArray[np.float64] = cv2.getPerspectiveTransform(src, dst).astype(np.float64)
    return matrix


def to_plane_fraction(corners: Sequence[Corner], x: float, y: float) -> Corner:
    """Where a photo point falls in the section, as fractions of its width and height.

    Args:
        corners: Ordered corners (0-1 photo coordinates).
        x: Point, as a fraction of the photo width.
        y: Point, as a fraction of the photo height.

    Returns:
        (u, v): 0-1 inside the section, outside that range beyond its edges.
    """
    matrix = photo_to_plane(corners, 1, 1, 1.0, 1.0)
    u, v = _apply(matrix, [(x, y)])[0]
    return u, v


def contains(corners: Sequence[Corner], x: float, y: float, margin: float = 0.0) -> bool:
    """Whether a photo point is inside the section, at least margin in from its edges.

    Args:
        corners: Ordered corners (0-1 photo coordinates).
        x: Point, as a fraction of the photo width.
        y: Point, as a fraction of the photo height.
        margin: Distance from the edges, as a fraction of the section's width and height.

    Returns:
        True if inside.
    """
    u, v = to_plane_fraction(corners, x, y)
    return margin <= u <= 1 - margin and margin <= v <= 1 - margin


def flatten(
    image: NDArray[Any], corners: Sequence[Corner], size: tuple[float, float], longest_px: int
) -> NDArray[Any]:
    """Straighten a section of a photo.

    Args:
        image: The photo (any channels).
        corners: Ordered corners (0-1 photo coordinates).
        size: The section's width and height in its plane (any units; only proportions matter).
        longest_px: Longest side of the result in pixels.

    Returns:
        The straight-on view.
    """
    photo_h, photo_w = image.shape[:2]
    scale = longest_px / max(size)
    out_w, out_h = max(1, round(size[0] * scale)), max(1, round(size[1] * scale))
    matrix = photo_to_plane(corners, photo_w, photo_h, out_w, out_h)
    flat: NDArray[Any] = cv2.warpPerspective(image, matrix, (out_w, out_h), flags=cv2.INTER_AREA)
    return flat


def flatten_jpeg(
    image_path: Path, corners: Sequence[Corner], size: tuple[float, float], longest_px: int
) -> bytes:
    """Straighten a section of a photo file and encode it as JPEG.

    Args:
        image_path: The photo.
        corners: Ordered corners (0-1 photo coordinates).
        size: The section's width and height in its plane (only proportions matter).
        longest_px: Longest side of the result in pixels.

    Returns:
        JPEG bytes.

    Raises:
        InvalidPhoto: If the photo can't be read.
    """
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if image is None:
        raise InvalidPhoto(f"cannot read image: {image_path.name}")
    ok, encoded = cv2.imencode(
        ".jpg", flatten(image, corners, size, longest_px), [cv2.IMWRITE_JPEG_QUALITY, 88]
    )
    if not ok:
        raise InvalidPhoto("cannot encode the straightened section")
    return bytes(encoded.tobytes())


def map_points(matrix: NDArray[np.float64], points: Sequence[Corner]) -> list[Corner]:
    """Apply a homography to points.

    Args:
        matrix: 3x3 homography.
        points: Points in the matrix's input units.

    Returns:
        The points in its output units.
    """
    return _apply(matrix, points)


def _apply(matrix: NDArray[np.float64], points: Sequence[Corner]) -> list[Corner]:
    if not points:
        return []
    array = np.array([points], dtype=np.float64)
    out = cv2.perspectiveTransform(array, matrix)[0]
    return [(float(x), float(y)) for x, y in out]


def _convex(points: list[Corner]) -> bool:
    signs = set()
    for i in range(4):
        (ax, ay), (bx, by), (cx, cy) = points[i], points[(i + 1) % 4], points[(i + 2) % 4]
        cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
        if abs(cross) < 1e-9:
            return False
        signs.add(cross > 0)
    return len(signs) == 1


def _area(points: list[Corner]) -> float:
    return (
        abs(
            sum(
                points[i][0] * points[(i + 1) % 4][1] - points[(i + 1) % 4][0] * points[i][1]
                for i in range(4)
            )
        )
        / 2
    )
