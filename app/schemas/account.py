"""Account, profile and body-measurement data crossing the service and route boundaries."""

import re
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 256
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class WallType(StrEnum):
    """The kind of wall a climber mostly uses."""

    GYM = "gym"
    HOME = "home"
    OUTDOOR = "outdoor"


class Equipment(StrEnum):
    """Training equipment a climber may have (used by stage 6's equipment filter)."""

    PULL_UP_BAR = "pull_up_bar"
    RINGS = "rings"
    RESISTANCE_BANDS = "resistance_bands"
    DUMBBELL_OR_KETTLEBELL = "dumbbell_or_kettlebell"
    EXERCISE_MAT = "exercise_mat"
    FOAM_ROLLER = "foam_roller"
    HANGBOARD = "hangboard"
    HOME_WALL = "home_wall"
    GYM_ACCESS = "gym_access"


class BodyArea(StrEnum):
    """Body areas an injury can affect."""

    FINGERS = "fingers"
    WRIST = "wrist"
    ELBOW = "elbow"
    SHOULDER = "shoulder"
    NECK = "neck"
    UPPER_BACK = "upper_back"
    LOWER_BACK = "lower_back"
    HIP = "hip"
    KNEE = "knee"
    ANKLE = "ankle"
    OTHER = "other"


class Side(StrEnum):
    """Which side of the body an injury affects."""

    LEFT = "left"
    RIGHT = "right"
    BOTH = "both"
    NOT_APPLICABLE = "not_applicable"


class InjuryStatus(StrEnum):
    """How current an injury is."""

    CURRENT = "current"
    RECOVERING = "recovering"
    PAST = "past"


class UnitSystem(StrEnum):
    """Units a climber enters and sees body measurements in (always stored metric)."""

    METRIC = "metric"
    IMPERIAL = "imperial"


def normalise_email(email: str) -> str:
    """Trim and lower-case an email address.

    Args:
        email: The email address as entered.

    Returns:
        The normalised email address.
    """
    return email.strip().lower()


class Credentials(BaseModel):
    """Email and password entered at sign-up or log-in."""

    model_config = ConfigDict(frozen=True)

    email: str = Field(max_length=254)
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)

    @field_validator("email")
    @classmethod
    def _valid_email(cls, value: str) -> str:
        email = normalise_email(value)
        if not _EMAIL_PATTERN.match(email):
            raise ValueError("Enter a valid email address")
        return email


class Injury(BaseModel):
    """One entry in a climber's injury history."""

    model_config = ConfigDict(frozen=True)

    area: BodyArea
    side: Side
    status: InjuryStatus
    note: str = Field(default="", max_length=200)


class ProfileData(BaseModel):
    """Wall type, equipment and injury history."""

    wall_type: WallType | None = None
    equipment: list[Equipment] = Field(default_factory=list)
    injuries: list[Injury] = Field(default_factory=list)

    @field_validator("equipment")
    @classmethod
    def _unique_equipment(cls, value: list[Equipment]) -> list[Equipment]:
        return sorted(set(value))


class BodyMeasurements(BaseModel):
    """Body measurements, always stored in metric units.

    Height is required once measurements are entered; weight and arm span are optional.
    """

    height_cm: float = Field(ge=100, le=250)
    weight_kg: float | None = Field(default=None, ge=25, le=250)
    arm_span_cm: float | None = Field(default=None, ge=100, le=270)


class BodyMeasurementsInput(BaseModel):
    """Body measurements as entered in the user's chosen units."""

    units: UnitSystem
    height_cm: float | None = None
    weight_kg: float | None = None
    arm_span_cm: float | None = None
    height_ft: float | None = None
    height_in: float | None = None
    weight_lb: float | None = None
    arm_span_ft: float | None = None
    arm_span_in: float | None = None

    @model_validator(mode="after")
    def _height_given(self) -> Self:
        if self.units is UnitSystem.METRIC and self.height_cm is None:
            raise ValueError("Height is required")
        if self.units is UnitSystem.IMPERIAL and self.height_ft is None:
            raise ValueError("Height is required")
        return self
