"""Tests for app/vision/sections.py."""

import io
import math
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.exceptions import InvalidPhoto, InvalidSection
from app.vision import sections
from tests.images import WARPED_CORNERS, home_wall_image, warp_point

SQUARE = [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]


@pytest.mark.parametrize("order", [[0, 1, 2, 3], [2, 0, 3, 1], [3, 2, 1, 0], [1, 3, 0, 2]])
def test_corners_are_sorted_from_top_left_clockwise(order: list[int]) -> None:
    shuffled = [SQUARE[i] for i in order]
    assert sections.order_corners(shuffled, 1200, 900) == SQUARE


def test_a_tilted_section_keeps_its_top_left_first() -> None:
    tilted = [(0.2, 0.05), (0.95, 0.2), (0.8, 0.95), (0.05, 0.8)]
    assert sections.order_corners(list(reversed(tilted)), 1000, 1000) == tilted


@pytest.mark.parametrize(
    "corners",
    [
        [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9)],  # three corners
        [(0.1, 0.1), (0.5, 0.5), (0.9, 0.9), (0.3, 0.3)],  # a line
        [(0.1, 0.1), (0.9, 0.9), (0.9, 0.1), (0.5, 0.2)],  # not convex
        [(0.1, 0.1), (0.15, 0.1), (0.15, 0.15), (0.1, 0.15)],  # too small
    ],
)
def test_corners_that_dont_make_a_section_are_refused(corners: list[tuple[float, float]]) -> None:
    with pytest.raises(InvalidSection, match="four corners"):
        sections.order_corners(corners, 1200, 900)


def test_plane_size_is_the_real_size_when_known() -> None:
    assert sections.plane_size(SQUARE, 1200, 900, 4.2, 2.5) == (4.2, 2.5)


def test_plane_size_is_estimated_from_the_sides_otherwise() -> None:
    width, height = sections.plane_size(SQUARE, 1000, 500)
    assert (width, height) == pytest.approx((800, 400))


def test_plane_fractions_undo_the_perspective() -> None:
    warped = [warp_point(corner, WARPED_CORNERS) for corner in SQUARE]
    for point in [(0.1, 0.1), (0.5, 0.5), (0.3, 0.8)]:
        x, y = warp_point(point, WARPED_CORNERS)
        u, v = sections.to_plane_fraction(warped, x, y)
        assert (u, v) == pytest.approx(((point[0] - 0.1) / 0.8, (point[1] - 0.1) / 0.8), abs=1e-6)


def test_contains_respects_the_margin() -> None:
    assert sections.contains(SQUARE, 0.5, 0.5)
    assert sections.contains(SQUARE, 0.11, 0.5)
    assert not sections.contains(SQUARE, 0.11, 0.5, margin=0.05)
    assert not sections.contains(SQUARE, 0.05, 0.5)


def test_flatten_produces_the_requested_proportions() -> None:
    image = np.zeros((900, 1200, 3), np.uint8)
    flat = sections.flatten(image, SQUARE, (3.0, 1.0), longest_px=600)
    assert flat.shape[:2] == (200, 600)


def test_flatten_jpeg_reads_a_photo_file(tmp_path: Path) -> None:
    path = tmp_path / "wall.jpg"
    home_wall_image().save(path)
    content = sections.flatten_jpeg(path, SQUARE, (2.0, 1.0), longest_px=400)
    assert Image.open(io.BytesIO(content)).size == (400, 200)


def test_flatten_jpeg_refuses_an_unreadable_file(tmp_path: Path) -> None:
    path = tmp_path / "broken.jpg"
    path.write_bytes(b"nope")
    with pytest.raises(InvalidPhoto):
        sections.flatten_jpeg(path, SQUARE, (1.0, 1.0), 100)


def test_map_points_applies_a_homography() -> None:
    matrix = np.array([[2.0, 0, 1], [0, 3.0, 2], [0, 0, 1]])
    assert sections.map_points(matrix, [(1.0, 1.0)]) == [(3.0, 5.0)]
    assert sections.map_points(matrix, []) == []
    assert math.isclose(sections.MIN_AREA_FRACTION, 0.01)
