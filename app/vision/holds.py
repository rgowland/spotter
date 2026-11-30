"""Colour-based hold detection (F2.2, ADR 006): HSV threshold, clean-up, contours.

Implements the HoldDetector protocol. Thresholds come from hold_colours.yaml, not code.
"""

from pathlib import Path
from typing import Annotated, Any

import cv2
import numpy as np
import yaml
from numpy.typing import NDArray
from pydantic import BaseModel, Field, TypeAdapter

from app.exceptions import InvalidPhoto
from app.schemas.wall import CandidateHold, HoldColour

COLOUR_TABLE_PATH = Path(__file__).with_name("hold_colours.yaml")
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


class ColourHoldDetector:
    """Finds holds of one colour in a wall photo."""

    def __init__(
        self,
        table: ColourTable | None = None,
        min_area_fraction: float = 0.0002,
        max_area_fraction: float = 0.05,
    ) -> None:
        """Create the detector.

        Args:
            table: HSV ranges per colour; loaded from hold_colours.yaml if omitted.
            min_area_fraction: Smallest blob kept, as a fraction of the photo area.
            max_area_fraction: Largest blob kept (bigger ones are walls or volumes).
        """
        self._table = table if table is not None else load_colour_table()
        self._min_area = min_area_fraction
        self._max_area = max_area_fraction

    def detect(self, image_path: Path, colour: HoldColour) -> list[CandidateHold]:
        """Detect holds of a colour.

        Args:
            image_path: The wall photo.
            colour: The hold colour to look for.

        Returns:
            Candidate holds, top of the wall first.

        Raises:
            InvalidPhoto: If the image can't be read.
        """
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            raise InvalidPhoto(f"cannot read image: {image_path.name}")
        return self.detect_in_image(image, colour)

    def detect_in_image(self, image: NDArray[Any], colour: HoldColour) -> list[CandidateHold]:
        """Detect holds of a colour in a BGR image already in memory.

        Args:
            image: BGR image.
            colour: The hold colour to look for.

        Returns:
            Candidate holds, top of the wall first.
        """
        height, width = image.shape[:2]
        mask = self._mask(image, self._table.get(colour, []))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        area_total = float(width * height)
        holds: list[CandidateHold] = []
        for contour in contours:
            hold = _candidate(contour, width, height, area_total, self._min_area, self._max_area)
            if hold is not None:
                holds.append(hold)
        return sorted(holds, key=lambda hold: hold.y)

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
