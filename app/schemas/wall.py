"""Wall, hold and problem data crossing layers (ADR 008).

Positions are normalised photo coordinates: x and y are fractions (0-1) of the photo's
width and height, so they don't depend on the photo's size.
"""

from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator

Fraction = Annotated[float, Field(ge=0.0, le=1.0)]
NAME_MAX_LENGTH = 80
ANGLE_MIN_DEG = -45.0
ANGLE_MAX_DEG = 90.0


class WallKind(StrEnum):
    """Where the wall is: gym and home walls usually have colour-coded holds; rock doesn't."""

    GYM = "gym"
    HOME = "home"
    OUTDOOR = "outdoor"


class HoldColour(StrEnum):
    """Hold colours the detector knows. Thresholds live in vision/hold_colours.yaml."""

    RED = "red"
    ORANGE = "orange"
    YELLOW = "yellow"
    GREEN = "green"
    BLUE = "blue"
    PURPLE = "purple"
    PINK = "pink"
    BLACK = "black"
    WHITE = "white"


class HoldRole(StrEnum):
    """A hold's role in a problem."""

    HOLD = "hold"
    START = "start"
    TOP = "top"


class CandidateHold(BaseModel):
    """A hold found by a HoldDetector."""

    x: Fraction
    y: Fraction
    outline: list[tuple[Fraction, Fraction]] = Field(default_factory=list)
    confidence: Annotated[float, Field(ge=0.0, le=1.0)]


class WallInput(BaseModel):
    """Name and kind of a new wall."""

    name: Annotated[str, Field(min_length=1, max_length=NAME_MAX_LENGTH)]
    kind: WallKind

    @field_validator("name", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ProblemInput(BaseModel):
    """Name and optional hold colour of a new problem; no colour means tagging by hand."""

    name: Annotated[str, Field(min_length=1, max_length=NAME_MAX_LENGTH)]
    colour: HoldColour | None = None

    @field_validator("name", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("colour", mode="before")
    @classmethod
    def _blank_is_none(cls, value: object) -> object:
        return None if value == "" else value


class Point(BaseModel):
    """A tap on the photo, in 0-1 photo coordinates."""

    x: Fraction
    y: Fraction


class ReferenceLine(BaseModel):
    """A line drawn on the photo between two different points, with its real length."""

    x1: Fraction
    y1: Fraction
    x2: Fraction
    y2: Fraction
    length_m: Annotated[float, Field(gt=0.05, le=20.0)]

    @model_validator(mode="after")
    def _two_points(self) -> "ReferenceLine":
        if (self.x1, self.y1) == (self.x2, self.y2):
            raise ValueError("Tap two different points for the reference line")
        return self


SECTION_MIN_M = 0.2
SECTION_MAX_M = 30.0
MAX_SECTIONS = 6


class SectionInput(BaseModel):
    """Four tapped corners (any order) and, optionally, the section's real size."""

    corners: Annotated[list[Point], Field(min_length=4, max_length=4)]
    width_m: Annotated[float, Field(ge=SECTION_MIN_M, le=SECTION_MAX_M)] | None = None
    height_m: Annotated[float, Field(ge=SECTION_MIN_M, le=SECTION_MAX_M)] | None = None

    @model_validator(mode="after")
    def _both_or_neither(self) -> "SectionInput":
        if (self.width_m is None) != (self.height_m is None):
            raise ValueError("Enter both the width and the height, or neither")
        return self


class SectionView(BaseModel):
    """A wall section as pages show it."""

    id: int
    number: int
    corners: list[tuple[float, float]]
    width_m: float | None
    height_m: float | None


class WallAngle(BaseModel):
    """Wall angle in degrees from vertical: negative is slab, positive is overhang."""

    angle_deg: Annotated[float, Field(ge=ANGLE_MIN_DEG, le=ANGLE_MAX_DEG)]


class HoldView(BaseModel):
    """A wall hold as the editor shows it, with its role in the current problem (if any)."""

    id: int
    x: float
    y: float
    outline: list[tuple[float, float]]
    user_added: bool
    role: HoldRole | None


class ProblemSummary(BaseModel):
    """Counts shown in the editor and on the wall page."""

    holds: int
    starts: int
    tops: int

    @property
    def ready(self) -> bool:
        """A problem is ready for analysis with at least one start and one top hold."""
        return self.starts > 0 and self.tops > 0
