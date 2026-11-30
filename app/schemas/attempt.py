"""Attempt video data crossing layers: status, quality issues, registration (ADR 010)."""

from enum import StrEnum

from pydantic import BaseModel, Field


class AttemptStatus(StrEnum):
    """Where an attempt is in video intake."""

    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class IssueCode(StrEnum):
    """Quality problems a video can have (REQ-VID-008)."""

    TOO_DARK = "too_dark"
    TOO_BRIGHT = "too_bright"
    CAMERA_MOVED = "camera_moved"
    NO_CLIMBER = "no_climber"
    OUT_OF_FRAME = "out_of_frame"
    TOO_SHORT = "too_short"
    LOW_RESOLUTION = "low_resolution"


class QualityIssue(BaseModel):
    """One quality problem, with the reason shown to the user."""

    code: IssueCode
    message: str
    blocking: bool


class Homography(BaseModel):
    """A 3x3 matrix from wall-photo pixels to video pixels, with its supporting matches."""

    h: list[list[float]] = Field(min_length=3, max_length=3)
    inliers: int = Field(ge=0)


class RegistrationMethod(StrEnum):
    """How the wall photo was matched to the video."""

    FEATURES = "features"
    MANUAL = "manual"


class Registration(BaseModel):
    """Where the wall photo lands in the video: per section, and/or for the whole photo."""

    method: RegistrationMethod
    whole: Homography | None = None
    sections: dict[str, Homography] = Field(default_factory=dict)


class VideoHold(BaseModel):
    """A problem hold drawn over the video, in 0-1 video coordinates."""

    id: int
    role: str
    x: float
    y: float
