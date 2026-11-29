"""Account management: sign-up, login sessions, profile, body measurements and deletion."""

import hashlib
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from pwdlib import PasswordHash

from app.exceptions import AccountNotFound, InvalidCredentials
from app.interfaces import AccountRepository, MediaStore
from app.models import BodyProfile, Profile, User
from app.schemas.account import (
    BodyMeasurements,
    Credentials,
    Injury,
    ProfileData,
    UnitSystem,
    normalise_email,
)

logger = logging.getLogger(__name__)

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    """Return the current time in UTC.

    Returns:
        A timezone-aware datetime.
    """
    return datetime.now(UTC)


def _as_utc(moment: datetime) -> datetime:
    # SQLite returns naive datetimes; everything is stored in UTC
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AccountService:
    """Business logic for accounts. Holds no state of its own beyond its collaborators."""

    def __init__(
        self,
        repository: AccountRepository,
        media_store: MediaStore,
        password_hasher: PasswordHash,
        session_lifetime: timedelta,
        clock: Clock = utc_now,
    ) -> None:
        """Create the service.

        Args:
            repository: Owner-scoped account storage.
            media_store: Storage for users' media files.
            password_hasher: Argon2 password hasher.
            session_lifetime: How long a login session lasts.
            clock: Source of the current time (injected for tests).
        """
        self._repo = repository
        self._media = media_store
        self._hasher = password_hasher
        self._lifetime = session_lifetime
        self._clock = clock
        self._dummy_hash = password_hasher.hash(secrets.token_urlsafe(16))

    # --- sign-up and login -------------------------------------------------------------

    def sign_up(self, credentials: Credentials) -> User:
        """Create an account with an empty profile.

        Args:
            credentials: Validated email and password.

        Returns:
            The new user.

        Raises:
            EmailAlreadyRegistered: If the email is already used.
        """
        user = self._repo.add_user(credentials.email, self._hasher.hash(credentials.password))
        assert user.id is not None
        self._repo.save_profile(Profile(owner_id=user.id))
        logger.info("Account created: user %s", user.id)
        return user

    def authenticate(self, email: str, password: str) -> User:
        """Check an email and password.

        Args:
            email: Email as entered.
            password: Password as entered.

        Returns:
            The matching user.

        Raises:
            InvalidCredentials: If the email is unknown or the password is wrong.
        """
        user = self._repo.get_user_by_email(normalise_email(email))
        if user is None:
            self._hasher.verify(password, self._dummy_hash)  # equalise timing
            raise InvalidCredentials
        if not self._hasher.verify(password, user.password_hash):
            raise InvalidCredentials
        return user

    def start_session(self, owner_id: int) -> str:
        """Create a login session.

        Args:
            owner_id: The user's ID.

        Returns:
            The session token to put in the browser's cookie (only its hash is stored).
        """
        token = secrets.token_urlsafe(32)
        expires = self._clock() + self._lifetime
        self._repo.add_login_session(owner_id, _hash_token(token), expires)
        return token

    def user_for_session(self, token: str | None) -> User | None:
        """Find the user a session token belongs to.

        Args:
            token: The token from the browser's cookie, if any.

        Returns:
            The user, or None if the token is missing, unknown or expired.
        """
        if not token:
            return None
        token_hash = _hash_token(token)
        login = self._repo.get_login_session(token_hash)
        if login is None:
            return None
        if _as_utc(login.expires_at) <= self._clock():
            self._repo.delete_login_session(token_hash)
            return None
        return self._repo.get_user(login.owner_id)

    def end_session(self, token: str | None) -> None:
        """Log out one session.

        Args:
            token: The token from the browser's cookie, if any.
        """
        if token:
            self._repo.delete_login_session(_hash_token(token))

    def reset_password(self, email: str, new_password: str) -> None:
        """Set a new password (admin command) and log the user out everywhere.

        Args:
            email: The account's email.
            new_password: The new password.

        Raises:
            AccountNotFound: If no account has this email.
            pydantic.ValidationError: If the password doesn't meet the rules.
        """
        credentials = Credentials(email=email, password=new_password)
        user = self._repo.get_user_by_email(credentials.email)
        if user is None or user.id is None:
            raise AccountNotFound(credentials.email)
        self._repo.set_password_hash(user.id, self._hasher.hash(credentials.password))
        self._repo.delete_login_sessions(user.id)
        logger.info("Password reset: user %s", user.id)

    # --- profile ---------------------------------------------------------------------

    def get_profile(self, owner_id: int) -> ProfileData:
        """Return the user's profile.

        Args:
            owner_id: The user's ID.

        Returns:
            Wall type, equipment and injuries (empty if never saved).
        """
        profile = self._repo.get_profile(owner_id)
        if profile is None:
            return ProfileData()
        return ProfileData.model_validate(
            {
                "wall_type": profile.wall_type,
                "equipment": profile.equipment,
                "injuries": profile.injuries,
            }
        )

    def update_profile(self, owner_id: int, data: ProfileData) -> None:
        """Replace the user's wall type, equipment and injuries.

        Args:
            owner_id: The user's ID.
            data: The new profile.
        """
        self._repo.save_profile(
            Profile(
                owner_id=owner_id,
                wall_type=data.wall_type.value if data.wall_type else None,
                equipment=[item.value for item in data.equipment],
                injuries=[injury.model_dump(mode="json") for injury in data.injuries],
            )
        )

    def add_injury(self, owner_id: int, injury: Injury) -> None:
        """Add an entry to the user's injury history.

        Args:
            owner_id: The user's ID.
            injury: The injury to add.
        """
        profile = self.get_profile(owner_id)
        self.update_profile(
            owner_id, profile.model_copy(update={"injuries": [*profile.injuries, injury]})
        )

    def remove_injury(self, owner_id: int, index: int) -> None:
        """Remove an entry from the user's injury history (no error if out of range).

        Args:
            owner_id: The user's ID.
            index: Position of the entry in the list.
        """
        profile = self.get_profile(owner_id)
        if 0 <= index < len(profile.injuries):
            injuries = [i for n, i in enumerate(profile.injuries) if n != index]
            self.update_profile(owner_id, profile.model_copy(update={"injuries": injuries}))

    # --- body measurements and units -------------------------------------------------

    def get_body(self, owner_id: int) -> BodyMeasurements | None:
        """Return the user's body measurements.

        Args:
            owner_id: The user's ID.

        Returns:
            Metric measurements, or None if never entered.
        """
        body = self._repo.get_body(owner_id)
        if body is None:
            return None
        return BodyMeasurements(
            height_cm=body.height_cm, weight_kg=body.weight_kg, arm_span_cm=body.arm_span_cm
        )

    def update_body(self, owner_id: int, measurements: BodyMeasurements) -> None:
        """Replace the user's body measurements.

        Args:
            owner_id: The user's ID.
            measurements: Validated metric measurements.
        """
        self._repo.save_body(BodyProfile(owner_id=owner_id, **measurements.model_dump()))

    def set_units(self, owner_id: int, units: UnitSystem) -> None:
        """Set the units the user enters and sees measurements in.

        Args:
            owner_id: The user's ID.
            units: Metric or imperial.
        """
        self._repo.set_units(owner_id, units.value)

    # --- deletion --------------------------------------------------------------------

    def delete_account(self, owner_id: int) -> None:
        """Delete the account, every record it owns and all its media files (REQ-ACC-004).

        Args:
            owner_id: The user's ID.
        """
        self._media.delete_all(owner_id)
        self._repo.delete_user_data(owner_id)
        logger.info("Account deleted: user %s", owner_id)
