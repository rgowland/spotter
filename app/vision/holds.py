"""Hold detection in a wall photo (F2.2, F2.15; ADR 006, ADR 009).

Implements the HoldDetector protocol:
- with a colour: HSV thresholds from hold_colours.yaml, clean-up, contours;
- without one: every hold, found by how much it differs from the wall around it, using the
  settings in hold_finding.yaml.

With wall sections, only holds inside them count; every-hold finding works on each section
straightened.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Any

import cv2
import numpy as np
import yaml
from numpy.typing import NDArray
from pydantic import BaseModel, Field, TypeAdapter

from app.exceptions import InvalidPhoto
from app.schemas.wall import CandidateHold, HoldColour
from app.vision import sections as geometry
from app.vision.sections import Corner

COLOUR_TABLE_PATH = Path(__file__).with_name("hold_colours.yaml")
FINDING_PATH = Path(__file__).with_name("hold_finding.yaml")
Channel = Annotated[int, Field(ge=0, le=255)]


class HsvRange(BaseModel):
    """One HSV box; a colour is the union of its boxes."""

    h: tuple[Annotated[int, Field(ge=0, le=179)], Annotated[int, Field(ge=0, le=179)]]
    s: tuple[Channel, Channel]
    v: tuple[Channel, Channel]


ColourTable = dict[HoldColour, list[HsvRange]]


def load_colour_table(path: Path = COLOUR_TABLE_PATH) -> ColourTable:
    """Load and validate the HSV thresholds.

    Args:
        path: The YAML file.

    Returns:
        Ranges for each hold colour.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return TypeAdapter(ColourTable).validate_python(raw)


class FindingSettings(BaseModel):
    """Settings for finding every hold (hold_finding.yaml)."""

    working_px: Annotated[int, Field(ge=200, le=4000)]
    background_fraction: Annotated[float, Field(gt=0, le=0.5)]
    difference: Annotated[float, Field(gt=0)]
    lightness_weight: Annotated[float, Field(ge=0, le=2)]
    min_area_fraction: Annotated[float, Field(gt=0, lt=1)]
    max_area_fraction: Annotated[float, Field(gt=0, lt=1)]
    min_solidity: Annotated[float, Field(ge=0, le=1)]
    max_elongation: Annotated[float, Field(ge=1)]
    wood_colour_distance: Annotated[float, Field(ge=0)]
    wood_brightness_margin: Annotated[float, Field(ge=0)]
    edge_margin: Annotated[float, Field(ge=0, lt=0.5)]


def load_finding_settings(path: Path = FINDING_PATH) -> FindingSettings:
    """Load and validate the every-hold settings.

    Args:
        path: The YAML file.

    Returns:
        The settings.
    """
    return FindingSettings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class PhotoHoldDetector:
    """Finds holds in a wall photo: of one colour, or every hold."""

    def __init__(
        self,
        table: ColourTable | None = None,
        finding: FindingSettings | None = None,
        min_area_fraction: float = 0.0002,
        max_area_fraction: float = 0.05,
    ) -> None:
        """Create the detector.

        Args:
            table: HSV ranges per colour; loaded from hold_colours.yaml if omitted.
            finding: Every-hold settings; loaded from hold_finding.yaml if omitted.
            min_area_fraction: Smallest colour blob kept, as a fraction of the photo area.
            max_area_fraction: Largest colour blob kept (bigger ones are walls or volumes).
        """
        self._table = table if table is not None else load_colour_table()
        self._finding = finding if finding is not None else load_finding_settings()
        self._min_area = min_area_fraction
        self._max_area = max_area_fraction

    def detect(
        self,
        image_path: Path,
        colour: HoldColour | None,
        sections: Sequence[Sequence[Corner]] = (),
    ) -> list[CandidateHold]:
        """Detect holds of a colour, or every hold.

        Args:
            image_path: The wall photo.
            colour: The hold colour to look for, or None for every hold.
            sections: Ordered corners of each wall section; if any, only holds inside count.

        Returns:
            Candidate holds, top of the wall first.

        Raises:
            InvalidPhoto: If the image can't be read.
        """
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            raise InvalidPhoto(f"cannot read image: {image_path.name}")
        return self.detect_in_image(image, colour, sections)

    def detect_in_image(
        self,
        image: NDArray[Any],
        colour: HoldColour | None,
        sections: Sequence[Sequence[Corner]] = (),
    ) -> list[CandidateHold]:
        """Detect holds in a BGR image already in memory.

        Args:
            image: BGR image.
            colour: The hold colour to look for, or None for every hold.
            sections: Ordered corners of each wall section; if any, only holds inside count.

        Returns:
            Candidate holds, top of the wall first.
        """
        if colour is None:
            holds = self._every_hold(image, sections)
        else:
            holds = self._colour(image, colour)
            if sections:
                margin = self._finding.edge_margin
                holds = [
                    hold
                    for hold in holds
                    if any(geometry.contains(s, hold.x, hold.y, margin) for s in sections)
                ]
        return sorted(holds, key=lambda hold: hold.y)

    def _colour(self, image: NDArray[Any], colour: HoldColour) -> list[CandidateHold]:
        height, width = image.shape[:2]
        mask = self._mask(image, self._table.get(colour, []))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        area_total = float(width * height)
        holds: list[CandidateHold] = []
        for contour in contours:
            hold = _candidate(contour, width, height, area_total, self._min_area, self._max_area)
            if hold is not None:
                holds.append(hold)
        return holds

    def _every_hold(
        self, image: NDArray[Any], sections: Sequence[Sequence[Corner]]
    ) -> list[CandidateHold]:
        photo_h, photo_w = image.shape[:2]
        whole: list[Corner] = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        holds: list[CandidateHold] = []
        for corners in sections or [whole]:
            size = geometry.plane_size(corners, photo_w, photo_h)
            flat = geometry.flatten(image, corners, size, self._finding.working_px)
            flat_h, flat_w = flat.shape[:2]
            to_plane = geometry.photo_to_plane(corners, photo_w, photo_h, flat_w, flat_h)
            to_photo = np.linalg.inv(to_plane)
            margin = self._finding.edge_margin if sections else 0.0
            for contour in _blobs(flat, self._finding):
                hold = _plane_candidate(contour, flat_w, flat_h, to_photo, photo_w, photo_h, margin)
                if hold is not None:
                    holds.append(hold)
        return holds

    @staticmethod
    def _mask(image: NDArray[Any], ranges: list[HsvRange]) -> Any:
        height, width = image.shape[:2]
        hsv = cv2.cvtColor(cv2.GaussianBlur(image, (5, 5), 0), cv2.COLOR_BGR2HSV)
        mask: Any = np.zeros((height, width), dtype=np.uint8)
        for box in ranges:
            low = np.array([box.h[0], box.s[0], box.v[0]], dtype=np.uint8)
            high = np.array([box.h[1], box.s[1], box.v[1]], dtype=np.uint8)
            mask = cv2.bitwise_or(mask, cv2.inRange(hsv, low, high))
        size = max(3, round(min(width, height) / 200) | 1)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)


def _candidate(
    contour: Any, width: int, height: int, area_total: float, min_area: float, max_area: float
) -> CandidateHold | None:
    area = float(cv2.contourArea(contour))
    if not min_area <= area / area_total <= max_area:
        return None
    moments = cv2.moments(contour)
    hull_area = float(cv2.contourArea(cv2.convexHull(contour)))
    solidity = area / hull_area if hull_area else 0.0
    approx = cv2.approxPolyDP(contour, 0.01 * cv2.arcLength(contour, True), True)
    outline = [(round(float(x) / width, 4), round(float(y) / height, 4)) for [[x, y]] in approx]
    return CandidateHold(
        x=round(moments["m10"] / moments["m00"] / width, 4),
        y=round(moments["m01"] / moments["m00"] / height, 4),
        outline=outline,
        confidence=round(min(1.0, solidity), 3),
    )


def _blobs(flat: NDArray[Any], settings: FindingSettings) -> list[Any]:
    """Contours of hold-like blobs that differ from the wall around them."""
    height, width = flat.shape[:2]
    lab = cv2.cvtColor(cv2.GaussianBlur(flat, (5, 5), 0), cv2.COLOR_BGR2LAB)
    size = max(3, int(min(width, height) * settings.background_fraction) | 1)
    background = np.dstack([cv2.medianBlur(lab[..., i], size) for i in range(3)])
    diff = lab.astype(np.float32) - background.astype(np.float32)
    distance = np.sqrt(
        (settings.lightness_weight * diff[..., 0]) ** 2 + diff[..., 1] ** 2 + diff[..., 2] ** 2
    )
    mask: Any = (distance > settings.difference).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_total = float(width * height)
    kept = []
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if not settings.min_area_fraction <= area / area_total <= settings.max_area_fraction:
            continue
        hull = float(cv2.contourArea(cv2.convexHull(contour)))
        (_, (side_a, side_b), _) = cv2.minAreaRect(contour)
        elongation = max(side_a, side_b) / max(1.0, min(side_a, side_b))
        if (hull and area / hull < settings.min_solidity) or elongation > settings.max_elongation:
            continue
        blob = np.zeros((height, width), np.uint8)
        cv2.drawContours(blob, [contour], -1, 255, -1)
        inside = blob > 0
        brighter = float(np.mean(diff[..., 0][inside]))
        colour = float(np.hypot(np.mean(diff[..., 1][inside]), np.mean(diff[..., 2][inside])))
        if colour < settings.wood_colour_distance and brighter < settings.wood_brightness_margin:
            continue  # wood-coloured: a pale patch, knot or shadow
        kept.append(contour)
    return kept


def _plane_candidate(
    contour: Any,
    flat_w: int,
    flat_h: int,
    to_photo: NDArray[np.float64],
    photo_w: int,
    photo_h: int,
    margin: float,
) -> CandidateHold | None:
    moments = cv2.moments(contour)
    cx, cy = moments["m10"] / moments["m00"], moments["m01"] / moments["m00"]
    if min(cx / flat_w, cy / flat_h, 1 - cx / flat_w, 1 - cy / flat_h) < margin:
        return None
    area = float(cv2.contourArea(contour))
    hull = float(cv2.contourArea(cv2.convexHull(contour)))
    approx = cv2.approxPolyDP(contour, 0.01 * cv2.arcLength(contour, True), True)
    points = [(float(x), float(y)) for [[x, y]] in approx]
    centre, *outline = geometry.map_points(to_photo, [(cx, cy), *points])

    def clamp(value: float) -> float:
        return round(min(1.0, max(0.0, value)), 4)

    return CandidateHold(
        x=clamp(centre[0] / photo_w),
        y=clamp(centre[1] / photo_h),
        outline=[(clamp(x / photo_w), clamp(y / photo_h)) for x, y in outline],
        confidence=round(min(1.0, area / hull if hull else 0.0), 3),
    )
