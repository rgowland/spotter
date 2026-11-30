"""Tests for app/vision/scale.py (F2.11, F2.13)."""

import pytest
from pydantic import ValidationError

from app.schemas.wall import ReferenceLine
from app.vision.scale import px_per_metre


def test_diagonal_line_uses_photo_pixels() -> None:
    # 0.3 of 1000 px wide and 0.4 of 1000 px high: a 300-400-500 triangle
    line = ReferenceLine(x1=0.1, y1=0.1, x2=0.4, y2=0.5, length_m=2.0)
    assert px_per_metre(line, 1000, 1000) == pytest.approx(250.0)


def test_same_fraction_means_more_pixels_on_the_longer_side() -> None:
    line = ReferenceLine(x1=0.0, y1=0.0, x2=0.5, y2=0.0, length_m=1.0)
    assert px_per_metre(line, 1200, 900) == pytest.approx(600.0)


def test_reference_line_needs_two_points() -> None:
    with pytest.raises(ValidationError, match="two different points"):
        ReferenceLine(x1=0.2, y1=0.2, x2=0.2, y2=0.2, length_m=1.0)


def test_reference_line_must_be_inside_the_photo() -> None:
    with pytest.raises(ValidationError):
        ReferenceLine(x1=-0.1, y1=0.2, x2=0.5, y2=0.2, length_m=1.0)
