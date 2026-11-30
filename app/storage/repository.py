"""SQL implementation of AccountRepository: every query on user data is filtered by owner."""

from datetime import datetime

from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, delete, select

from app.exceptions import EmailAlreadyRegistered
from app.models import BodyProfile, LoginSession, Profile, User


class SqlAccountRepository:
    """Stores accounts, profiles, body measurements and login sessions in the database."""

    def __init__(self, engine: Engine) -> None:
        """Create the repository.

        Args:
            engine: The database engine.
        """
        self._engine = engine

    def add_user(self, email: str, password_hash: str) -> User:
        """Create a user.

        Args:
            email: Normalised email address.
            password_hash: Argon2 hash of the password.

        Returns:
            The new user, with its ID.

        Raises:
            EmailAlreadyRegistered: If the email is already used.
        """
        user = User(email=email, password_hash=password_hash)
        with Session(self._engine) as session:
            session.add(user)
            try:
                session.commit()
            except IntegrityError as error:
                raise EmailAlreadyRegistered(email) from error
            session.refresh(user)
            return user

    def get_user(self, owner_id: int) -> User | None:
        """Return the user with this ID.

        Args:
            owner_id: The user's ID.

        Returns:
            The user, or None.
        """
        with Session(self._engine) as session:
            return session.get(User, owner_id)

    def get_user_by_email(self, email: str) -> User | None:
        """Return the user with this email.

        Args:
            email: Normalised email address.

        Returns:
            The user, or None.
        """
        with Session(self._engine) as session:
            return session.exec(select(User).where(User.email == email)).first()

    def set_password_hash(self, owner_id: int, password_hash: str) -> None:
        """Replace the user's password hash.

        Args:
            owner_id: The user's ID.
            password_hash: The new hash.
        """
        self._update_user(owner_id, password_hash=password_hash)

    def set_units(self, owner_id: int, units: str) -> None:
        """Set the user's preferred unit system.

        Args:
            owner_id: The user's ID.
            units: "metric" or "imperial".
        """
        self._update_user(owner_id, units=units)

    def _update_user(self, owner_id: int, **values: str) -> None:
        with Session(self._engine) as session:
            user = session.get(User, owner_id)
            if user is None:
                return
            for name, value in values.items():
                setattr(user, name, value)
            session.add(user)
            session.commit()

    def get_profile(self, owner_id: int) -> Profile | None:
        """Return the user's profile.

        Args:
            owner_id: The user's ID.

        Returns:
            The profile, or None if not yet saved.
        """
        with Session(self._engine) as session:
            return session.get(Profile, owner_id)

    def save_profile(self, profile: Profile) -> None:
        """Create or replace a profile.

        Args:
            profile: The profile, including its owner_id.
        """
        with Session(self._engine) as session:
            session.merge(profile)
            session.commit()

    def get_body(self, owner_id: int) -> BodyProfile | None:
        """Return the user's body measurements.

        Args:
            owner_id: The user's ID.

        Returns:
            The measurements, or None if not yet saved.
        """
        with Session(self._engine) as session:
            return session.get(BodyProfile, owner_id)

    def save_body(self, body: BodyProfile) -> None:
        """Create or replace body measurements.

        Args:
            body: The measurements, including owner_id.
        """
        with Session(self._engine) as session:
            session.merge(body)
            session.commit()

    def add_login_session(self, owner_id: int, token_hash: str, expires_at: datetime) -> None:
        """Store a login session.

        Args:
            owner_id: The user's ID.
            token_hash: SHA-256 hash of the session token.
            expires_at: When the session expires (UTC).
        """
        with Session(self._engine) as session:
            session.add(
                LoginSession(owner_id=owner_id, token_hash=token_hash, expires_at=expires_at)
            )
            session.commit()

    def get_login_session(self, token_hash: str) -> LoginSession | None:
        """Return a login session by token hash.

        Args:
            token_hash: SHA-256 hash of the session token.

        Returns:
            The session, or None.
        """
        with Session(self._engine) as session:
            statement = select(LoginSession).where(LoginSession.token_hash == token_hash)
            return session.exec(statement).first()

    def delete_login_session(self, token_hash: str) -> None:
        """Delete one login session.

        Args:
            token_hash: SHA-256 hash of the session token.
        """
        with Session(self._engine) as session:
            session.exec(delete(LoginSession).where(col(LoginSession.token_hash) == token_hash))
            session.commit()

    def delete_login_sessions(self, owner_id: int) -> None:
        """Delete all of a user's login sessions.

        Args:
            owner_id: The user's ID.
        """
        with Session(self._engine) as session:
            session.exec(delete(LoginSession).where(col(LoginSession.owner_id) == owner_id))
            session.commit()

    def delete_user_data(self, owner_id: int) -> None:
        """Delete the user and everything they own, in one transaction.

        Args:
            owner_id: The user's ID.
        """
        with Session(self._engine) as session:
            for table in (LoginSession, BodyProfile, Profile):
                session.exec(delete(table).where(col(table.owner_id) == owner_id))
            session.exec(delete(User).where(col(User.id) == owner_id))
            session.commit()
