"""User, profile, body-profile and login-session tables."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(UTC)


class User(SQLModel, table=True):
    """A Spotter account."""

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=254)
    password_hash: str
    units: str = Field(default="metric")
    created_at: datetime = Field(default_factory=_utcnow)


class Profile(SQLModel, table=True):
    """A user's wall type, equipment and injury history (one per user)."""

    owner_id: int = Field(foreign_key="user.id", primary_key=True, ondelete="CASCADE")
    wall_type: str | None = None
    equipment: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    injuries: list[dict[str, Any]] = Field(
        default_factory=list, sa_column=Column(JSON, nullable=False)
    )


class BodyProfile(SQLModel, table=True):
    """A user's body measurements, stored in metric units (one per user)."""

    owner_id: int = Field(foreign_key="user.id", primary_key=True, ondelete="CASCADE")
    height_cm: float
    weight_kg: float | None = None
    arm_span_cm: float | None = None


class LoginSession(SQLModel, table=True):
    """A server-side login session; only a hash of the browser's token is stored (ADR 007)."""

    __tablename__ = "login_session"

    id: int | None = Field(default=None, primary_key=True)
    token_hash: str = Field(unique=True, index=True)
    owner_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    created_at: datetime = Field(default_factory=_utcnow)
    expires_at: datetime
