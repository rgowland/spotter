"""Wall, section, hold, problem and problem-hold tables (ADR 008, ADR 009)."""

from datetime import UTC, datetime

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Wall(SQLModel, table=True):
    """One photographed wall section, with its scale and angle."""

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    name: str = Field(max_length=80)
    kind: str
    photo_media_id: str
    photo_width: int
    photo_height: int
    px_per_m: float | None = None
    scale_source: str | None = None
    scale_line: list[float] | None = Field(default=None, sa_column=Column(JSON, nullable=True))
    scale_length_m: float | None = None
    angle_deg: float | None = None
    angle_source: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)


class WallSection(SQLModel, table=True):
    """A flat part of a wall, marked by four corners on the photo (ADR 009)."""

    __tablename__ = "wall_section"

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    wall_id: int = Field(foreign_key="wall.id", index=True, ondelete="CASCADE")
    position: int = 0
    corners: list[list[float]] = Field(sa_column=Column(JSON, nullable=False))
    width_m: float | None = None
    height_m: float | None = None


class Hold(SQLModel, table=True):
    """A hold on a wall photo: centre and optional outline in 0-1 photo coordinates."""

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    wall_id: int = Field(foreign_key="wall.id", index=True, ondelete="CASCADE")
    x: float
    y: float
    outline: list[list[float]] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    colour: str | None = None
    confidence: float | None = None
    user_added: bool = False


class Problem(SQLModel, table=True):
    """A boulder problem on one wall; its holds are linked through ProblemHold."""

    id: int | None = Field(default=None, primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    wall_id: int = Field(foreign_key="wall.id", index=True, ondelete="CASCADE")
    name: str = Field(max_length=80)
    colour: str | None = None
    detected_count: int = 0
    corrections: int = 0
    created_at: datetime = Field(default_factory=_utcnow)


class ProblemHold(SQLModel, table=True):
    """Links a hold to a problem with a role: hold, start or top."""

    __tablename__ = "problem_hold"

    problem_id: int = Field(foreign_key="problem.id", primary_key=True, ondelete="CASCADE")
    hold_id: int = Field(foreign_key="hold.id", primary_key=True, ondelete="CASCADE")
    role: str
