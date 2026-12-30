"""Protocol definitions for the interfaces between layers.

Protocols are added stage by stage as they are baselined in sys_eng/diagrams/interfaces.md.
Each has a contract test in tests/contracts/.
"""

from collections.abc import Iterator, Sequence
from contextlib import AbstractContextManager
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Protocol

import numpy as np
from numpy.typing import NDArray

from app.models import (
    Attempt,
    BodyProfile,
    Hold,
    LoginSession,
    Problem,
    Profile,
    User,
    Wall,
    WallSection,
)
from app.schemas.wall import CandidateHold, HoldColour, HoldRole


class AccountRepository(Protocol):
    """Stores accounts and the data each account owns.

    Every method that touches user data takes the owner's ID, so callers can never read or
    change another user's records (ADR 002).
    """

    def add_user(self, email: str, password_hash: str) -> User:
        """Create a user. Raises EmailAlreadyRegistered if the email is taken."""
        ...

    def get_user(self, owner_id: int) -> User | None:
        """Return the user with this ID, if any."""
        ...

    def get_user_by_email(self, email: str) -> User | None:
        """Return the user with this (normalised) email, if any."""
        ...

    def set_password_hash(self, owner_id: int, password_hash: str) -> None:
        """Replace the user's password hash."""
        ...

    def set_units(self, owner_id: int, units: str) -> None:
        """Set the user's preferred unit system."""
        ...

    def get_profile(self, owner_id: int) -> Profile | None:
        """Return the user's profile, if one has been saved."""
        ...

    def save_profile(self, profile: Profile) -> None:
        """Create or replace the profile for profile.owner_id."""
        ...

    def get_body(self, owner_id: int) -> BodyProfile | None:
        """Return the user's body measurements, if saved."""
        ...

    def save_body(self, body: BodyProfile) -> None:
        """Create or replace the body measurements for body.owner_id."""
        ...

    def add_login_session(self, owner_id: int, token_hash: str, expires_at: datetime) -> None:
        """Store a new login session."""
        ...

    def get_login_session(self, token_hash: str) -> LoginSession | None:
        """Return the login session with this token hash, if any."""
        ...

    def delete_login_session(self, token_hash: str) -> None:
        """Delete one login session (no error if it doesn't exist)."""
        ...

    def delete_login_sessions(self, owner_id: int) -> None:
        """Delete all of a user's login sessions."""
        ...

    def delete_user_data(self, owner_id: int) -> None:
        """Delete the user and every record they own."""
        ...


class MediaStore(Protocol):
    """Stores users' photos and videos. Only implementations know where files live.

    `open_for_analysis` is the security seam from ADR 002: analysis reads media only inside
    it. In the prototype it yields the plain file; in the final product it decrypts on entry
    and wipes the plaintext on exit.
    """

    def save(self, owner_id: int, data: BinaryIO, suffix: str) -> str:
        """Store a file for the owner and return its media ID."""
        ...

    def exists(self, owner_id: int, media_id: str) -> bool:
        """Whether the owner has a file with this media ID."""
        ...

    def open_for_analysis(self, owner_id: int, media_id: str) -> AbstractContextManager[Path]:
        """Give temporary read access to a file. Raises MediaNotFound for unknown IDs."""
        ...

    def delete(self, owner_id: int, media_id: str) -> None:
        """Delete one file (no error if it doesn't exist)."""
        ...

    def delete_all(self, owner_id: int) -> None:
        """Delete all of the owner's files."""
        ...

    def list_ids(self, owner_id: int) -> Iterator[str]:
        """List the owner's media IDs."""
        ...


class WallRepository(Protocol):
    """Stores walls, their sections, holds and problems (ADR 008, ADR 009).

    Every method takes the owner's ID; another owner's wall, hold or problem behaves as if
    it doesn't exist (ADR 002).
    """

    def add_wall(self, wall: Wall) -> Wall:
        """Store a new wall and return it with its ID."""
        ...

    def get_wall(self, owner_id: int, wall_id: int) -> Wall | None:
        """Return the owner's wall, if any."""
        ...

    def list_walls(self, owner_id: int) -> list[Wall]:
        """Return the owner's walls, newest first."""
        ...

    def save_wall(self, wall: Wall) -> None:
        """Save changes to a wall the owner already has (no-op for another owner's wall)."""
        ...

    def delete_wall(self, owner_id: int, wall_id: int) -> None:
        """Delete a wall with its holds and problems (no error if it doesn't exist)."""
        ...

    def add_section(self, section: WallSection) -> WallSection:
        """Store a section on one of the owner's walls; raises WallNotFound."""
        ...

    def list_sections(self, owner_id: int, wall_id: int) -> list[WallSection]:
        """Return the sections of one of the owner's walls, in order."""
        ...

    def delete_section(self, owner_id: int, section_id: int) -> None:
        """Delete one of the owner's sections."""
        ...

    def add_holds(self, owner_id: int, wall_id: int, holds: list[Hold]) -> list[Hold]:
        """Store holds on the owner's wall and return them with IDs."""
        ...

    def list_holds(self, owner_id: int, wall_id: int) -> list[Hold]:
        """Return the holds on the owner's wall."""
        ...

    def delete_hold(self, owner_id: int, hold_id: int) -> None:
        """Delete a hold and its links to problems (no error if it doesn't exist)."""
        ...

    def hold_in_use(self, owner_id: int, hold_id: int) -> bool:
        """Whether any of the owner's problems uses the hold."""
        ...

    def add_problem(self, problem: Problem) -> Problem:
        """Store a new problem and return it with its ID."""
        ...

    def get_problem(self, owner_id: int, problem_id: int) -> Problem | None:
        """Return the owner's problem, if any."""
        ...

    def list_problems(self, owner_id: int, wall_id: int) -> list[Problem]:
        """Return the problems on the owner's wall, oldest first."""
        ...

    def save_problem(self, problem: Problem) -> None:
        """Save changes to a problem the owner already has."""
        ...

    def delete_problem(self, owner_id: int, problem_id: int) -> None:
        """Delete a problem and its hold links (no error if it doesn't exist)."""
        ...

    def problem_roles(self, owner_id: int, problem_id: int) -> dict[int, HoldRole]:
        """Return each hold in the problem with its role."""
        ...

    def set_role(self, owner_id: int, problem_id: int, hold_id: int, role: HoldRole | None) -> None:
        """Put a hold in the problem with a role, or take it out (None)."""
        ...


class DepthEstimator(Protocol):
    """Estimates relative depth from one image (ADR 011)."""

    def estimate(self, image: NDArray[Any]) -> NDArray[np.float32]:
        """Return relative inverse depth (larger is nearer) at the BGR image's size.

        Units are arbitrary and change from image to image; compare depths within one image.
        """
        ...


class HoldDetector(Protocol):
    """Finds holds in a wall photo: of a chosen colour, or every hold (F2.2, F2.15; ADR 009)."""

    def detect(
        self,
        image_path: Path,
        colour: HoldColour | None,
        sections: Sequence[Sequence[tuple[float, float]]] = (),
    ) -> list[CandidateHold]:
        """Return candidate holds with centres and outlines in 0-1 photo coordinates.

        No colour means every hold. With sections (ordered corners), only holds inside count.
        """
        ...


class AttemptRepository(Protocol):
    """Stores attempt videos' metadata, quality results and registration (ADR 010).

    Every method but fail_unfinished takes the owner's ID; another owner's attempt behaves as if
    it doesn't exist (ADR 002).
    """

    def add_attempt(self, attempt: Attempt) -> Attempt:
        """Store a new attempt on one of the owner's problems; raises ProblemNotFound."""
        ...

    def get_attempt(self, owner_id: int, attempt_id: int) -> Attempt | None:
        """Return the owner's attempt, if any."""
        ...

    def list_attempts(self, owner_id: int, problem_id: int) -> list[Attempt]:
        """Return the attempts on one of the owner's problems, newest first."""
        ...

    def save_attempt(self, attempt: Attempt) -> None:
        """Save changes to an attempt, only if the stored attempt has the same owner."""
        ...

    def delete_attempt(self, owner_id: int, attempt_id: int) -> None:
        """Delete one of the owner's attempts."""
        ...

    def media_ids(
        self, owner_id: int, wall_id: int | None = None, problem_id: int | None = None
    ) -> list[str]:
        """Media IDs (videos and frames) of the attempts on a wall or problem."""
        ...

    def fail_unfinished(self, message: str) -> int:
        """Mark every attempt still processing as failed (at startup); return how many."""
        ...
