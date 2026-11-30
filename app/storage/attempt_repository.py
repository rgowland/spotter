"""SQL implementation of AttemptRepository: every query is filtered by owner (ADR 002, ADR 010)."""

from sqlalchemy import Engine
from sqlmodel import Session, col, delete, select

from app.exceptions import ProblemNotFound
from app.models import Attempt, Problem


class SqlAttemptRepository:
    """Stores attempts (video metadata, quality results, registration) in the database."""

    def __init__(self, engine: Engine) -> None:
        """Create the repository.

        Args:
            engine: The database engine.
        """
        self._engine = engine

    def add_attempt(self, attempt: Attempt) -> Attempt:
        """Store a new attempt on one of the owner's problems.

        Args:
            attempt: The attempt, including owner_id and problem_id.

        Returns:
            The attempt with its ID.

        Raises:
            ProblemNotFound: If the owner has no such problem.
        """
        with Session(self._engine) as session:
            problem = session.get(Problem, attempt.problem_id)
            if problem is None or problem.owner_id != attempt.owner_id:
                raise ProblemNotFound(attempt.problem_id)
            session.add(attempt)
            session.commit()
            session.refresh(attempt)
            return attempt

    def get_attempt(self, owner_id: int, attempt_id: int) -> Attempt | None:
        """Return one of the owner's attempts.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.

        Returns:
            The attempt, or None.
        """
        with Session(self._engine) as session:
            attempt = session.get(Attempt, attempt_id)
            return attempt if attempt is not None and attempt.owner_id == owner_id else None

    def list_attempts(self, owner_id: int, problem_id: int) -> list[Attempt]:
        """Return the attempts on one of the owner's problems, newest first.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The attempts.
        """
        with Session(self._engine) as session:
            statement = (
                select(Attempt)
                .where(Attempt.owner_id == owner_id, Attempt.problem_id == problem_id)
                .order_by(col(Attempt.created_at).desc(), col(Attempt.id).desc())
            )
            return list(session.exec(statement))

    def save_attempt(self, attempt: Attempt) -> None:
        """Save changes to an attempt, only if the stored attempt has the same owner.

        Args:
            attempt: The changed attempt.
        """
        with Session(self._engine) as session:
            stored = session.get(Attempt, attempt.id)
            if stored is None or stored.owner_id != attempt.owner_id:
                return
            session.merge(attempt)
            session.commit()

    def delete_attempt(self, owner_id: int, attempt_id: int) -> None:
        """Delete one of the owner's attempts.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.
        """
        with Session(self._engine) as session:
            session.exec(
                delete(Attempt).where(
                    col(Attempt.id) == attempt_id, col(Attempt.owner_id) == owner_id
                )
            )
            session.commit()

    def media_ids(
        self, owner_id: int, wall_id: int | None = None, problem_id: int | None = None
    ) -> list[str]:
        """Media IDs (uploads, videos and frames) of the attempts on a wall or a problem.

        Args:
            owner_id: The owner's ID.
            wall_id: Attempts on any problem of this wall.
            problem_id: Attempts on this problem.

        Returns:
            The media IDs; empty if neither wall nor problem is given.
        """
        if wall_id is None and problem_id is None:
            return []
        with Session(self._engine) as session:
            statement = (
                select(Attempt)
                .join(Problem, col(Problem.id) == col(Attempt.problem_id))
                .where(Attempt.owner_id == owner_id)
            )
            if wall_id is not None:
                statement = statement.where(Problem.wall_id == wall_id)
            if problem_id is not None:
                statement = statement.where(Attempt.problem_id == problem_id)
            ids: list[str] = []
            for attempt in session.exec(statement):
                ids += [
                    media_id
                    for media_id in (
                        attempt.upload_media_id,
                        attempt.video_media_id,
                        attempt.frame_media_id,
                    )
                    if media_id
                ]
            return ids

    def fail_unfinished(self, message: str) -> int:
        """Mark every attempt still processing as failed (the server stopped mid-job).

        Args:
            message: The reason shown to the user.

        Returns:
            How many attempts were marked.
        """
        with Session(self._engine) as session:
            unfinished = list(session.exec(select(Attempt).where(Attempt.status == "processing")))
            for attempt in unfinished:
                attempt.status, attempt.status_message = "failed", message
                session.add(attempt)
            session.commit()
            return len(unfinished)
