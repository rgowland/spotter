"""Tests for app/vision/holds.py (F2.2, ADR 006)."""

import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from app.exceptions import InvalidPhoto
from app.schemas.wall import CandidateHold, HoldColour
from app.vision.holds import PhotoHoldDetector, load_colour_table, load_finding_settings
from tests.images import (
    BLUE_HOLDS,
    HOME_HOLDS,
    HOME_SECTION,
    RED_HOLDS,
    WARPED_CORNERS,
    home_wall_photo,
    wall_photo,
    warp_point,
)


@pytest.fixture(scope="module")
def photo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("wall") / "wall.jpg"
    path.write_bytes(wall_photo())
    return path


def _matches(found: list[tuple[float, float]], expected: list[tuple[float, float]]) -> bool:
    return len(found) == len(expected) and all(
        any(math.dist(point, target) < 0.02 for point in found) for target in expected
    )


def test_colour_table_covers_every_colour() -> None:
    assert set(load_colour_table()) == set(HoldColour)


@pytest.mark.parametrize(("colour", "expected"), [("red", RED_HOLDS), ("blue", BLUE_HOLDS)])
def test_detects_holds_of_the_chosen_colour(
    photo: Path, colour: str, expected: list[tuple[float, float]]
) -> None:
    holds = PhotoHoldDetector().detect(photo, HoldColour(colour))
    assert _matches([(h.x, h.y) for h in holds], expected)


def test_holds_come_top_of_the_wall_first(photo: Path) -> None:
    ys = [hold.y for hold in PhotoHoldDetector().detect(photo, HoldColour.RED)]
    assert ys == sorted(ys)


def test_candidates_have_outlines_and_confidence(photo: Path) -> None:
    for hold in PhotoHoldDetector().detect(photo, HoldColour.RED):
        assert len(hold.outline) >= 3 and 0.8 <= hold.confidence <= 1.0


def test_absent_colour_finds_nothing(photo: Path) -> None:
    assert PhotoHoldDetector().detect(photo, HoldColour.GREEN) == []


def test_colour_missing_from_table_finds_nothing(photo: Path) -> None:
    assert PhotoHoldDetector(table={}).detect(photo, HoldColour.RED) == []


def test_blobs_outside_the_size_limits_are_ignored(photo: Path) -> None:
    detector = PhotoHoldDetector(min_area_fraction=0.5)
    assert detector.detect(photo, HoldColour.RED) == []


def test_unreadable_image_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "broken.jpg"
    path.write_bytes(b"nope")
    with pytest.raises(InvalidPhoto):
        PhotoHoldDetector().detect(path, HoldColour.RED)


# --- every hold (stage 3, ADR 009) -------------------------------------------------------


def _home(warped: bool = False) -> Any:
    data = np.frombuffer(home_wall_photo(warped=warped), np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def _hits(found: list[CandidateHold], truth: list[tuple[float, float]]) -> tuple[int, int]:
    hits = sum(any(math.dist((h.x, h.y), p) < 0.02 for h in found) for p in truth)
    false = sum(not any(math.dist((h.x, h.y), p) < 0.02 for p in truth) for h in found)
    return hits, false


def test_every_hold_is_found_whatever_its_colour() -> None:
    found = PhotoHoldDetector().detect_in_image(_home(), None, [HOME_SECTION])
    assert _hits(found, HOME_HOLDS) == (len(HOME_HOLDS), 0)


def test_every_hold_without_sections_searches_the_whole_photo() -> None:
    hits, _ = _hits(PhotoHoldDetector().detect_in_image(_home(), None), HOME_HOLDS)
    assert hits >= len(HOME_HOLDS) - 1


def test_every_hold_on_a_photo_taken_at_an_angle() -> None:
    section = [warp_point(c, WARPED_CORNERS) for c in HOME_SECTION]
    truth = [warp_point(p, WARPED_CORNERS) for p in HOME_HOLDS]
    found = PhotoHoldDetector().detect_in_image(_home(warped=True), None, [section])
    hits, false = _hits(found, truth)
    assert hits == len(truth) and false == 0
    assert all(0 <= x <= 1 and 0 <= y <= 1 for hold in found for x, y in hold.outline)


def test_colour_detection_keeps_only_holds_inside_sections() -> None:
    image = _home()
    height, width = image.shape[:2]
    outside = (int(0.5 * width), int(0.05 * height))  # in the sky above the wall
    cv2.ellipse(image, outside, (22, 16), 0, 0, 360, (35, 35, 205), -1)
    detector = PhotoHoldDetector()
    everywhere = detector.detect_in_image(image, HoldColour.RED)
    inside = detector.detect_in_image(image, HoldColour.RED, [HOME_SECTION])
    assert any(math.dist((h.x, h.y), (0.5, 0.05)) < 0.02 for h in everywhere)
    assert not any(math.dist((h.x, h.y), (0.5, 0.05)) < 0.02 for h in inside)
    assert len(inside) == len(everywhere) - 1


def test_finding_settings_load_from_yaml() -> None:
    settings = load_finding_settings()
    assert 0 < settings.min_area_fraction < settings.max_area_fraction < 1
