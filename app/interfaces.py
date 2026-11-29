"""Protocol definitions for the interfaces between layers.

Protocols are added stage by stage as they are baselined in sys_eng/diagrams/interfaces.md.
Each has a contract test in tests/contracts/.
"""

from collections.abc import Iterator
from contextlib import AbstractContextManager
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Protocol

from app.models import BodyProfile, LoginSession, Profile, User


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
