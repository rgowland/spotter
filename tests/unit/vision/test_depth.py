"""Tests for app/vision/depth.py and the depth path of hold detection (ADR 011)."""

import math

import cv2
import numpy as np
import pytest

from app.schemas.wall import CandidateHold, HoldColour
from app.vision.depth import (
    PATCH,
    DepthSettings,
    finish,
    load_depth_settings,
    prepare,
    raised_blobs,
    relief,
)
from app.vision.holds import LabRule, PhotoHoldDetector, load_lab_rules
from tests.depth_helpers import BumpDepth
from tests.images import PALE_BLUE_HOLDS, PALE_WHITE_HOLDS, pale_wall_image

SETTINGS = load_depth_settings()


def _bgr(image: object) -> np.ndarray:
    return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)


# --- model input and output ------------------------------------------------------------------


def test_prepare_gives_patch_multiples_with_the_shorter_side_near_the_target() -> None:
    tensor = prepare(np.zeros((900, 1200, 3), np.uint8), 518)
    _, channels, height, width = tensor.shape
    assert channels == 3 and height % PATCH == 0 and width % PATCH == 0
    assert abs(height - 518) < PATCH and width / height == pytest.approx(1200 / 900, rel=0.03)


def test_prepare_normalises_like_the_model_was_trained() -> None:
    white = prepare(np.full((100, 100, 3), 255, np.uint8), 140)
    assert white[0, 0, 0, 0] == pytest.approx((1 - 0.485) / 0.229, rel=1e-4)  # red channel


def test_finish_returns_depth_at_the_image_size() -> None:
    depth = finish(np.ones((1, 37, 50), np.float32), width=200, height=150)
    assert depth.shape == (150, 200) and depth.dtype == np.float32


# --- relief and raised blobs -----------------------------------------------------------------


def _depth(holds: list[tuple[float, float]], size: tuple[int, int] = (900, 1200)) -> np.ndarray:
    return BumpDepth(holds).estimate(np.zeros((*size, 3), np.uint8))


def test_relief_is_high_on_holds_and_flat_on_the_sloping_wall() -> None:
    score = relief(_depth([(0.5, 0.5)]), SETTINGS)
    assert score[450, 600] > 10 * SETTINGS.threshold and abs(float(np.median(score))) < 1


def test_a_perfectly_smooth_wall_has_no_relief() -> None:
    assert raised_blobs(relief(_depth([]), SETTINGS), SETTINGS) == []


def test_raised_blobs_are_found_at_the_holds() -> None:
    holds = [(0.3, 0.3), (0.7, 0.6)]
    blobs = raised_blobs(relief(_depth(holds), SETTINGS), SETTINGS)
    assert len(blobs) == 2
    for blob, (x, y) in zip(sorted(blobs, key=lambda b: b.x), holds, strict=True):
        assert math.dist((blob.x, blob.y), (x, y)) < 0.01 and len(blob.outline) >= 3


def test_long_thin_ridges_are_not_holds() -> None:
    depth = _depth([])
    depth[400:410, 100:1100] += 2.0  # a volume edge
    assert raised_blobs(relief(depth, SETTINGS), SETTINGS) == []


def test_blobs_outside_the_area_to_search_are_ignored() -> None:
    score = relief(_depth([(0.3, 0.3), (0.7, 0.6)]), SETTINGS)
    inside = np.zeros(score.shape, bool)
    inside[:, 600:] = True
    assert [round(b.x, 1) for b in raised_blobs(score, SETTINGS, inside)] == [0.7]


def test_too_small_blobs_are_ignored() -> None:
    strict = SETTINGS.model_copy(update={"min_area_fraction": 0.02})
    assert raised_blobs(relief(_depth([(0.5, 0.5)]), strict), strict) == []


def test_blob_pixels_come_from_its_box() -> None:
    [blob] = raised_blobs(relief(_depth([(0.5, 0.5)]), SETTINGS), SETTINGS)
    image = np.zeros((900, 1200), np.uint8)
    image[400:500, 500:700] = 7
    assert set(np.unique(blob.pixels_of(image))) == {7}


def test_depth_settings_load_from_yaml() -> None:
    assert isinstance(SETTINGS, DepthSettings) and SETTINGS.threshold > 0


# --- Lab colour rules ------------------------------------------------------------------------


def _lab(bgr: tuple[int, int, int]) -> tuple[float, float, float]:
    pixel = np.array([[bgr]], dtype=np.uint8)
    lightness, a, b = cv2.cvtColor(pixel, cv2.COLOR_BGR2LAB)[0, 0]
    return float(lightness), float(a), float(b)


def test_lab_rules_cover_every_colour() -> None:
    assert set(load_lab_rules()) == set(HoldColour)


@pytest.mark.parametrize(
    ("bgr", "colour"),
    [
        ((236, 238, 238), "white"),
        ((20, 20, 20), "black"),
        ((30, 210, 230), "yellow"),
        ((205, 70, 35), "blue"),
        ((50, 170, 40), "green"),
    ],
)
def test_lab_rules_name_clear_colours(bgr: tuple[int, int, int], colour: str) -> None:
    rules = load_lab_rules()
    assert rules[HoldColour(colour)].matches(_lab(bgr))
    others = [name for name, rule in rules.items() if name != colour and rule.matches(_lab(bgr))]
    assert "white" not in others or colour == "white"


def test_a_hue_range_can_wrap_past_360() -> None:
    rule = LabRule(chroma=(10, 255), hue=(330, 40))
    assert rule.matches((120, 128 + 30, 128 + 5))  # hue about 9 degrees
    assert rule.matches((120, 128 + 30, 128 - 5))  # about 351 degrees
    assert not rule.matches((120, 128, 128 + 30))  # 90 degrees


def test_lightness_and_chroma_limits_apply() -> None:
    rule = LabRule(lightness=(150, 255), chroma=(0, 10))
    assert not rule.matches((100, 128, 128)) and not rule.matches((200, 160, 128))


# --- hold detection with depth ---------------------------------------------------------------


def _pale() -> np.ndarray:
    return _bgr(pale_wall_image())


def _near(found: list[CandidateHold], points: list[tuple[float, float]]) -> int:
    return sum(any(math.dist((h.x, h.y), p) < 0.02 for h in found) for p in points)


ALL = PALE_WHITE_HOLDS + PALE_BLUE_HOLDS


def test_colour_alone_misses_white_holds_on_a_pale_wall() -> None:
    found = PhotoHoldDetector().detect_in_image(_pale(), HoldColour.WHITE)
    assert _near(found, PALE_WHITE_HOLDS) == 0


def test_depth_finds_them_and_keeps_only_that_colour() -> None:
    detector = PhotoHoldDetector(depth=BumpDepth(ALL))
    found = detector.detect_in_image(_pale(), HoldColour.WHITE)
    assert _near(found, PALE_WHITE_HOLDS) == len(PALE_WHITE_HOLDS) == len(found)


def test_a_hold_found_by_colour_and_depth_is_kept_once() -> None:
    detector = PhotoHoldDetector(depth=BumpDepth(ALL))
    found = detector.detect_in_image(_pale(), HoldColour.BLUE)
    assert len(found) == 1 and _near(found, PALE_BLUE_HOLDS) == 1


def test_a_colour_without_a_lab_rule_adds_no_depth_holds() -> None:
    detector = PhotoHoldDetector(depth=BumpDepth(ALL), lab_rules={})
    assert detector.detect_in_image(_pale(), HoldColour.WHITE) == []


def test_depth_holds_outside_the_sections_are_dropped() -> None:
    left_half = [(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)]
    detector = PhotoHoldDetector(depth=BumpDepth(ALL))
    found = detector.detect_in_image(_pale(), HoldColour.WHITE, [left_half])
    assert found and all(hold.x < 0.5 for hold in found)


def test_depth_holds_have_outlines_and_confidence() -> None:
    detector = PhotoHoldDetector(depth=BumpDepth(ALL))
    for hold in detector.detect_in_image(_pale(), HoldColour.WHITE):
        assert len(hold.outline) >= 3 and 0 < hold.confidence <= 1


def test_the_depth_model_runs_once_per_detection() -> None:
    depth = BumpDepth(ALL)
    PhotoHoldDetector(depth=depth).detect_in_image(_pale(), None)
    assert depth.calls == 1
