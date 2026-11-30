"""Attempt table: an uploaded video's metadata, quality result and registration (ADR 010).

The video itself and its background frame live in the MediaStore; this row holds their IDs.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Attempt(SQLModel, table=True):
    """One video of a climber on a problem."""

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    problem_id: int = Field(foreign_key="problem.id", index=True, ondelete="CASCADE")
    status: str = "processing"
    status_message: str | None = None
    upload_media_id: str | None = None  # the original upload, deleted once processed
    video_media_id: str | None = None
    frame_media_id: str | None = None
    duration_s: float | None = None
    fps: float | None = None
    width: int | None = None
    height: int | None = None
    quality_ok: bool | None = None
    quality_issues: list[dict[str, Any]] = Field(
        default_factory=list, sa_column=Column(JSON, nullable=False)
    )
    registration: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON, nullable=True))
    registration_message: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)
