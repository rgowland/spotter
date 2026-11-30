"""Tests for app/vision/holds.py (F2.2, ADR 006)."""

import math
from pathlib import Path

import pytest

from app.exceptions import InvalidPhoto
from app.schemas.wall import HoldColour
from app.vision.holds import ColourHoldDetector, load_colour_table
from tests.images import BLUE_HOLDS, RED_HOLDS, wall_photo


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
    holds = ColourHoldDetector().detect(photo, HoldColour(colour))
    assert _matches([(h.x, h.y) for h in holds], expected)


def test_holds_come_top_of_the_wall_first(photo: Path) -> None:
    ys = [hold.y for hold in ColourHoldDetector().detect(photo, HoldColour.RED)]
    assert ys == sorted(ys)


def test_candidates_have_outlines_and_confidence(photo: Path) -> None:
    for hold in ColourHoldDetector().detect(photo, HoldColour.RED):
        assert len(hold.outline) >= 3 and 0.8 <= hold.confidence <= 1.0


def test_absent_colour_finds_nothing(photo: Path) -> None:
    assert ColourHoldDetector().detect(photo, HoldColour.GREEN) == []


def test_colour_missing_from_table_finds_nothing(photo: Path) -> None:
    assert ColourHoldDetector(table={}).detect(photo, HoldColour.RED) == []


def test_blobs_outside_the_size_limits_are_ignored(photo: Path) -> None:
    detector = ColourHoldDetector(min_area_fraction=0.5)
    assert detector.detect(photo, HoldColour.RED) == []


def test_unreadable_image_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "broken.jpg"
    path.write_bytes(b"nope")
    with pytest.raises(InvalidPhoto):
        ColourHoldDetector().detect(path, HoldColour.RED)
