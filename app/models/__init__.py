"""Database tables. Importing this package registers every table on SQLModel.metadata."""

from app.models.user import BodyProfile, LoginSession, Profile, User
from app.models.wall import Hold, Problem, ProblemHold, Wall

__all__ = [
    "BodyProfile",
    "Hold",
    "LoginSession",
    "Problem",
    "ProblemHold",
    "Profile",
    "User",
    "Wall",
]
