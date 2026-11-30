"""SQL implementation of WallRepository: every query is filtered by owner (ADR 002, ADR 008)."""

from sqlalchemy import Engine
from sqlmodel import Session, col, delete, select

from app.exceptions import HoldNotFound, ProblemNotFound, WallNotFound
from app.models import Hold, Problem, ProblemHold, Wall, WallSection
from app.schemas.wall import HoldRole


class SqlWallRepository:
    """Stores walls, holds, problems and problem-hold links in the database."""

    def __init__(self, engine: Engine) -> None:
        """Create the repository.

        Args:
            engine: The database engine.
        """
        self._engine = engine

    # --- walls -------------------------------------------------------------------------------

    def add_wall(self, wall: Wall) -> Wall:
        """Store a new wall.

        Args:
            wall: The wall, including its owner_id.

        Returns:
            The wall with its ID.
        """
        with Session(self._engine) as session:
            session.add(wall)
            session.commit()
            session.refresh(wall)
            return wall

    def get_wall(self, owner_id: int, wall_id: int) -> Wall | None:
        """Return one of the owner's walls.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            The wall, or None if the owner has no such wall.
        """
        with Session(self._engine) as session:
            return _owned(session, Wall, owner_id, wall_id)

    def list_walls(self, owner_id: int) -> list[Wall]:
        """Return the owner's walls, newest first.

        Args:
            owner_id: The owner's ID.

        Returns:
            The walls.
        """
        with Session(self._engine) as session:
            statement = (
                select(Wall)
                .where(Wall.owner_id == owner_id)
                .order_by(col(Wall.created_at).desc(), col(Wall.id).desc())
            )
            return list(session.exec(statement))

    def save_wall(self, wall: Wall) -> None:
        """Save changes to a wall, only if the stored wall has the same owner.

        Args:
            wall: The changed wall.
        """
        with Session(self._engine) as session:
            stored = session.get(Wall, wall.id)
            if stored is None or stored.owner_id != wall.owner_id:
                return
            session.merge(wall)
            session.commit()

    def delete_wall(self, owner_id: int, wall_id: int) -> None:
        """Delete a wall; its holds, problems and links go with it (foreign-key cascades).

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
        """
        with Session(self._engine) as session:
            session.exec(
                delete(Wall).where(col(Wall.id) == wall_id, col(Wall.owner_id) == owner_id)
            )
            session.commit()

    # --- sections ----------------------------------------------------------------------------

    def add_section(self, section: WallSection) -> WallSection:
        """Store a section on one of the owner's walls.

        Args:
            section: The section, including owner_id and wall_id.

        Returns:
            The section with its ID.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        with Session(self._engine) as session:
            if _owned(session, Wall, section.owner_id, section.wall_id) is None:
                raise WallNotFound(section.wall_id)
            session.add(section)
            session.commit()
            session.refresh(section)
            return section

    def list_sections(self, owner_id: int, wall_id: int) -> list[WallSection]:
        """Return the sections of one of the owner's walls, in order.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            The sections.
        """
        with Session(self._engine) as session:
            statement = (
                select(WallSection)
                .where(WallSection.owner_id == owner_id, WallSection.wall_id == wall_id)
                .order_by(col(WallSection.position), col(WallSection.id))
            )
            return list(session.exec(statement))

    def delete_section(self, owner_id: int, section_id: int) -> None:
        """Delete one of the owner's sections.

        Args:
            owner_id: The owner's ID.
            section_id: The section's ID.
        """
        with Session(self._engine) as session:
            session.exec(
                delete(WallSection).where(
                    col(WallSection.id) == section_id, col(WallSection.owner_id) == owner_id
                )
            )
            session.commit()

    # --- holds -------------------------------------------------------------------------------

    def add_holds(self, owner_id: int, wall_id: int, holds: list[Hold]) -> list[Hold]:
        """Store holds on one of the owner's walls.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            holds: The holds; their owner_id and wall_id are set here.

        Returns:
            The holds with IDs.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        with Session(self._engine) as session:
            if _owned(session, Wall, owner_id, wall_id) is None:
                raise WallNotFound(wall_id)
            for hold in holds:
                hold.owner_id, hold.wall_id = owner_id, wall_id
                session.add(hold)
            session.commit()
            for hold in holds:
                session.refresh(hold)
            return holds

    def list_holds(self, owner_id: int, wall_id: int) -> list[Hold]:
        """Return the holds on one of the owner's walls.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            The holds, in the order they were added.
        """
        with Session(self._engine) as session:
            statement = (
                select(Hold)
                .where(Hold.owner_id == owner_id, Hold.wall_id == wall_id)
                .order_by(col(Hold.id))
            )
            return list(session.exec(statement))

    def delete_hold(self, owner_id: int, hold_id: int) -> None:
        """Delete a hold; its problem links go with it.

        Args:
            owner_id: The owner's ID.
            hold_id: The hold's ID.
        """
        with Session(self._engine) as session:
            session.exec(
                delete(Hold).where(col(Hold.id) == hold_id, col(Hold.owner_id) == owner_id)
            )
            session.commit()

    def hold_in_use(self, owner_id: int, hold_id: int) -> bool:
        """Whether any of the owner's problems uses a hold.

        Args:
            owner_id: The owner's ID.
            hold_id: The hold's ID.

        Returns:
            True if at least one problem links to the hold.
        """
        with Session(self._engine) as session:
            statement = (
                select(ProblemHold)
                .join(Problem, col(Problem.id) == col(ProblemHold.problem_id))
                .where(ProblemHold.hold_id == hold_id, Problem.owner_id == owner_id)
            )
            return session.exec(statement).first() is not None

    # --- problems ----------------------------------------------------------------------------

    def add_problem(self, problem: Problem) -> Problem:
        """Store a new problem on one of the owner's walls.

        Args:
            problem: The problem, including owner_id and wall_id.

        Returns:
            The problem with its ID.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        with Session(self._engine) as session:
            if _owned(session, Wall, problem.owner_id, problem.wall_id) is None:
                raise WallNotFound(problem.wall_id)
            session.add(problem)
            session.commit()
            session.refresh(problem)
            return problem

    def get_problem(self, owner_id: int, problem_id: int) -> Problem | None:
        """Return one of the owner's problems.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The problem, or None.
        """
        with Session(self._engine) as session:
            return _owned(session, Problem, owner_id, problem_id)

    def list_problems(self, owner_id: int, wall_id: int) -> list[Problem]:
        """Return the problems on one of the owner's walls, oldest first.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            The problems.
        """
        with Session(self._engine) as session:
            statement = (
                select(Problem)
                .where(Problem.owner_id == owner_id, Problem.wall_id == wall_id)
                .order_by(col(Problem.id))
            )
            return list(session.exec(statement))

    def save_problem(self, problem: Problem) -> None:
        """Save changes to a problem, only if the stored problem has the same owner.

        Args:
            problem: The changed problem.
        """
        with Session(self._engine) as session:
            stored = session.get(Problem, problem.id)
            if stored is None or stored.owner_id != problem.owner_id:
                return
            session.merge(problem)
            session.commit()

    def delete_problem(self, owner_id: int, problem_id: int) -> None:
        """Delete a problem; its hold links go with it.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.
        """
        with Session(self._engine) as session:
            session.exec(
                delete(Problem).where(
                    col(Problem.id) == problem_id, col(Problem.owner_id) == owner_id
                )
            )
            session.commit()

    def problem_roles(self, owner_id: int, problem_id: int) -> dict[int, HoldRole]:
        """Return the holds in one of the owner's problems with their roles.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            Hold ID to role; empty if the owner has no such problem.
        """
        with Session(self._engine) as session:
            statement = (
                select(ProblemHold)
                .join(Problem, col(Problem.id) == col(ProblemHold.problem_id))
                .where(ProblemHold.problem_id == problem_id, Problem.owner_id == owner_id)
            )
            return {link.hold_id: HoldRole(link.role) for link in session.exec(statement)}

    def set_role(self, owner_id: int, problem_id: int, hold_id: int, role: HoldRole | None) -> None:
        """Put a hold in a problem with a role, or take it out.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.
            hold_id: A hold on the problem's wall.
            role: The hold's role, or None to remove it from the problem.

        Raises:
            ProblemNotFound: If the owner has no such problem.
            HoldNotFound: If the hold isn't on the problem's wall.
        """
        with Session(self._engine) as session:
            problem = _owned(session, Problem, owner_id, problem_id)
            if problem is None:
                raise ProblemNotFound(problem_id)
            hold = _owned(session, Hold, owner_id, hold_id)
            if hold is None or hold.wall_id != problem.wall_id:
                raise HoldNotFound(hold_id)
            link = session.get(ProblemHold, (problem_id, hold_id))
            if role is None:
                if link is not None:
                    session.delete(link)
            elif link is None:
                session.add(ProblemHold(problem_id=problem_id, hold_id=hold_id, role=role))
            else:
                link.role = role
                session.add(link)
            session.commit()


def _owned[T: (Wall, Hold, Problem, WallSection)](
    session: Session, table: type[T], owner_id: int, row_id: int
) -> T | None:
    row = session.get(table, row_id)
    return row if row is not None and row.owner_id == owner_id else None
