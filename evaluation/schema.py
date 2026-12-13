"""Pydantic schema for ground-truth label files describing one evaluation video each.

Label files live in evaluation/labels/ (in git). The videos they describe live outside the
repository, under EVAL_DATA_DIR, and are referenced by a relative path.
"""

from datetime import date
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class WallType(StrEnum):
    """Kind of wall the video was filmed on."""

    GYM = "gym"
    HOME = "home"
    OUTDOOR = "outdoor"


class Limb(StrEnum):
    """A hand or foot."""

    LEFT_HAND = "left_hand"
    RIGHT_HAND = "right_hand"
    LEFT_FOOT = "left_foot"
    RIGHT_FOOT = "right_foot"


class HoldRole(StrEnum):
    """Role of a hold in the problem."""

    START = "start"
    TOP = "top"
    INTERMEDIATE = "intermediate"
    FOOT_ONLY = "foot_only"


class FaultType(StrEnum):
    """The five MVP movement faults (PRD)."""

    HIPS_AWAY_FROM_WALL = "hips_away_from_wall"
    ARMS_BENT_EARLY = "arms_bent_early"
    LATE_FOOT_PLACEMENT = "late_foot_placement"
    HESITATION = "hesitation"
    FEET_CUTTING_LOOSE = "feet_cutting_loose"


class ConsentBasis(StrEnum):
    """How consent to use the video was obtained."""

    SIGNED_FORM = "signed_form"  # the filmed climber signed the consent template
    COPYRIGHT_OWNER = "copyright_owner"  # a downloaded video; the user confirmed the owner agreed


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Consent(_Strict):
    """Record of consent to use the video. Climbers are identified by pseudonym only."""

    climber_pseudonym: str = Field(min_length=1)
    consented: bool
    consent_date: date
    scope: list[str] = Field(min_length=1, description="What the video may be used for")
    basis: ConsentBasis = ConsentBasis.SIGNED_FORM
    source_url: str | None = Field(
        default=None, description="Where a downloaded video came from (copyright_owner basis)"
    )

    @field_validator("consented")
    @classmethod
    def _must_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("label files may only describe videos with recorded consent")
        return value

    @model_validator(mode="after")
    def _downloads_name_their_source(self) -> Self:
        if self.basis is ConsentBasis.COPYRIGHT_OWNER and not self.source_url:
            raise ValueError("a downloaded video's consent must give its source_url")
        return self


class HoldLabel(_Strict):
    """A hold, located in normalised wall-photo coordinates (0..1)."""

    id: str = Field(min_length=1)
    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    role: HoldRole = HoldRole.INTERMEDIATE


class _TimeSpan(_Strict):
    start_s: float = Field(ge=0.0)
    end_s: float = Field(ge=0.0)

    @model_validator(mode="after")
    def _end_after_start(self) -> Self:
        if self.end_s < self.start_s:
            raise ValueError("end_s must not be before start_s")
        return self


class ContactLabel(_TimeSpan):
    """A limb in contact with a hold over a time span."""

    limb: Limb
    hold_id: str = Field(min_length=1)


class MoveLabel(_TimeSpan):
    """One move: a limb travelling from one hold to another."""

    index: int = Field(ge=0)
    limb: Limb
    to_hold_id: str = Field(min_length=1)


class FaultLabel(_TimeSpan):
    """A movement fault a labeller saw in the video."""

    type: FaultType
    note: str = ""


class VideoLabel(_Strict):
    """All ground truth for one evaluation video."""

    video_file: str = Field(min_length=1, description="Path relative to EVAL_DATA_DIR")
    wall_type: WallType
    consent: Consent
    climber_height_cm: float | None = Field(default=None, gt=0)
    holds: list[HoldLabel] = Field(default_factory=list)
    contacts: list[ContactLabel] = Field(default_factory=list)
    moves: list[MoveLabel] = Field(default_factory=list)
    faults: list[FaultLabel] = Field(default_factory=list)

    @field_validator("video_file")
    @classmethod
    def _relative_path(cls, value: str) -> str:
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("video_file must be a relative path inside EVAL_DATA_DIR")
        return value

    @model_validator(mode="after")
    def _references_known_holds(self) -> Self:
        known = {hold.id for hold in self.holds}
        referenced = {c.hold_id for c in self.contacts} | {m.to_hold_id for m in self.moves}
        unknown = referenced - known
        if unknown:
            raise ValueError(f"contacts or moves refer to unknown holds: {sorted(unknown)}")
        return self


def load_label(path: Path) -> VideoLabel:
    """Load and validate a label file.

    Args:
        path: Path to a JSON label file.

    Returns:
        The validated label.

    Raises:
        pydantic.ValidationError: If the file doesn't match the schema.
        OSError: If the file can't be read.
    """
    return VideoLabel.model_validate_json(path.read_text(encoding="utf-8"))


class WallPhotoLabel(_Strict):
    """Ground truth for hold detection on one wall photo (stages 2-3).

    Wall photos shouldn't show people; if one does, crop it or don't use it.
    """

    photo_file: str = Field(min_length=1, description="Path relative to EVAL_DATA_DIR")
    wall_type: WallType
    colour: str = Field(
        min_length=1, description='Hold colour, as named in the app, or "any" for every hold'
    )
    sections: list[list[tuple[float, float]]] = Field(
        default_factory=list,
        description="Optional wall sections: four corners each, 0-1 photo coordinates (ADR 009)",
    )
    holds: list[HoldLabel] = Field(min_length=1)
    notes: str = ""

    @field_validator("photo_file")
    @classmethod
    def _relative_path(cls, value: str) -> str:
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("photo_file must be a relative path inside EVAL_DATA_DIR")
        return value


def load_wall_label(path: Path) -> WallPhotoLabel:
    """Load and validate a wall-photo label file.

    Args:
        path: Path to a JSON label file.

    Returns:
        The validated label.

    Raises:
        pydantic.ValidationError: If the file doesn't match the schema.
        OSError: If the file can't be read.
    """
    return WallPhotoLabel.model_validate_json(path.read_text(encoding="utf-8"))
