"""Walls, sections, holds and problems (F2.1-F2.4, F2.9, F2.11-F2.15, F8.8; ADR 006, 008, 009)."""

import io
import logging
import math

from app.exceptions import (
    HoldNotFound,
    InvalidPhoto,
    InvalidSection,
    ProblemNotFound,
    SectionNotFound,
    WallNotFound,
)
from app.interfaces import AttemptRepository, HoldDetector, MediaStore, WallRepository
from app.models import Hold, Problem, Wall, WallSection
from app.schemas.wall import (
    MAX_SECTIONS,
    HoldColour,
    HoldRole,
    HoldView,
    ProblemInput,
    ProblemSummary,
    ReferenceLine,
    SectionInput,
    SectionView,
    WallAngle,
    WallInput,
    WallKind,
)
from app.vision import sections as geometry
from app.vision.photos import prepare_photo
from app.vision.scale import REFERENCE_LINE, USER, px_per_metre

logger = logging.getLogger(__name__)

# A detected hold within this distance (fraction of the photo's longest side) of an existing
# hold is the same hold, so detecting again doesn't duplicate holds.
SAME_HOLD_DISTANCE = 0.015
FLAT_LONGEST_PX = 1200  # longest side of a straightened section image


class WallService:
    """Creates walls from photos, detects and edits holds, and builds problems."""

    def __init__(
        self,
        repository: WallRepository,
        media_store: MediaStore,
        detector: HoldDetector,
        photo_max_px: int,
        upload_max_bytes: int,
        attempts: AttemptRepository | None = None,
    ) -> None:
        """Create the service.

        Args:
            repository: Owner-scoped wall storage.
            media_store: Where photos are kept.
            detector: Finds holds of a colour, or every hold.
            photo_max_px: Longest side of a stored photo.
            upload_max_bytes: Largest upload accepted.
            attempts: Attempt storage, so a wall or problem's videos go when it's deleted.
        """
        self._repo = repository
        self._media = media_store
        self._detector = detector
        self._photo_max_px = photo_max_px
        self._upload_max_bytes = upload_max_bytes
        self._attempts = attempts

    # --- walls -------------------------------------------------------------------------------

    def create_wall(self, owner_id: int, data: WallInput, photo: bytes) -> Wall:
        """Store a wall photo with its metadata stripped (F2.1, F8.8).

        Args:
            owner_id: The owner's ID.
            data: Name and kind.
            photo: The uploaded file's bytes.

        Returns:
            The new wall.

        Raises:
            InvalidPhoto: If the upload is too large or isn't a usable photo.
        """
        if len(photo) > self._upload_max_bytes:
            raise InvalidPhoto("the photo is too large")
        prepared = prepare_photo(photo, self._photo_max_px)
        media_id = self._media.save(owner_id, io.BytesIO(prepared.content), prepared.suffix)
        wall = Wall(
            owner_id=owner_id,
            name=data.name,
            kind=data.kind,
            photo_media_id=media_id,
            photo_width=prepared.width,
            photo_height=prepared.height,
        )
        wall = self._repo.add_wall(wall)
        logger.info("Wall %s created (%dx%d)", wall.id, prepared.width, prepared.height)
        return wall

    def list_walls(self, owner_id: int) -> list[Wall]:
        """Return the owner's walls, newest first.

        Args:
            owner_id: The owner's ID.

        Returns:
            The walls.
        """
        return self._repo.list_walls(owner_id)

    def get_wall(self, owner_id: int, wall_id: int) -> Wall:
        """Return one of the owner's walls.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            The wall.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        wall = self._repo.get_wall(owner_id, wall_id)
        if wall is None:
            raise WallNotFound(wall_id)
        return wall

    def photo(self, owner_id: int, wall_id: int) -> bytes:
        """Return a wall's stored photo.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            JPEG bytes.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        wall = self.get_wall(owner_id, wall_id)
        with self._media.open_for_analysis(owner_id, wall.photo_media_id) as path:
            return path.read_bytes()

    def set_scale(self, owner_id: int, wall_id: int, line: ReferenceLine) -> Wall:
        """Set the scale from a reference line of known length (F2.13).

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            line: The line and its real length.

        Returns:
            The updated wall.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        wall = self.get_wall(owner_id, wall_id)
        wall.px_per_m = px_per_metre(line, wall.photo_width, wall.photo_height)
        wall.scale_source = REFERENCE_LINE
        wall.scale_line = [line.x1, line.y1, line.x2, line.y2]
        wall.scale_length_m = line.length_m
        self._repo.save_wall(wall)
        return wall

    def set_angle(self, owner_id: int, wall_id: int, angle: WallAngle) -> Wall:
        """Set the wall angle entered by the user (F2.13).

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            angle: Degrees from vertical.

        Returns:
            The updated wall.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        wall = self.get_wall(owner_id, wall_id)
        wall.angle_deg = angle.angle_deg
        wall.angle_source = USER
        self._repo.save_wall(wall)
        return wall

    def delete_wall(self, owner_id: int, wall_id: int) -> None:
        """Delete a wall, its holds and problems, and its photo.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        wall = self.get_wall(owner_id, wall_id)
        videos = self._attempts.media_ids(owner_id, wall_id=wall_id) if self._attempts else []
        self._repo.delete_wall(owner_id, wall_id)
        for media_id in [wall.photo_media_id, *videos]:
            self._media.delete(owner_id, media_id)
        logger.info("Wall %s deleted", wall_id)

    # --- sections (ADR 009) ------------------------------------------------------------------

    def list_sections(self, owner_id: int, wall_id: int) -> list[SectionView]:
        """Return a wall's sections, numbered from 1.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            The sections, in order.
        """
        return [
            SectionView(
                id=section.id or 0,
                number=number,
                corners=[(x, y) for x, y in section.corners],
                width_m=section.width_m,
                height_m=section.height_m,
            )
            for number, section in enumerate(self._repo.list_sections(owner_id, wall_id), start=1)
        ]

    def add_section(self, owner_id: int, wall_id: int, data: SectionInput) -> WallSection:
        """Mark a flat section of the wall by its four corners (F2.14).

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            data: Corners in any order and an optional real size.

        Returns:
            The new section, with its corners in order.

        Raises:
            WallNotFound: If the owner has no such wall.
            InvalidSection: If the corners don't make a usable section, or the wall is full.
        """
        wall = self.get_wall(owner_id, wall_id)
        existing = self._repo.list_sections(owner_id, wall_id)
        if len(existing) >= MAX_SECTIONS:
            raise InvalidSection(f"A wall can have up to {MAX_SECTIONS} sections")
        corners = geometry.order_corners(
            [(point.x, point.y) for point in data.corners], wall.photo_width, wall.photo_height
        )
        section = WallSection(
            owner_id=owner_id,
            wall_id=wall_id,
            position=max((s.position for s in existing), default=-1) + 1,
            corners=[[round(x, 4), round(y, 4)] for x, y in corners],
            width_m=data.width_m,
            height_m=data.height_m,
        )
        return self._repo.add_section(section)

    def delete_section(self, owner_id: int, wall_id: int, section_id: int) -> None:
        """Delete one of a wall's sections.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            section_id: The section's ID.

        Raises:
            WallNotFound: If the owner has no such wall.
            SectionNotFound: If the wall has no such section.
        """
        self._section(owner_id, wall_id, section_id)
        self._repo.delete_section(owner_id, section_id)

    def flat_section(self, owner_id: int, wall_id: int, section_id: int) -> bytes:
        """Return a section of the photo straightened, as JPEG (F2.14).

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            section_id: The section's ID.

        Returns:
            JPEG bytes; proportions from the real size if known, otherwise estimated.

        Raises:
            WallNotFound: If the owner has no such wall.
            SectionNotFound: If the wall has no such section.
        """
        wall, section = self._section(owner_id, wall_id, section_id)
        corners = [(x, y) for x, y in section.corners]
        size = geometry.plane_size(
            corners, wall.photo_width, wall.photo_height, section.width_m, section.height_m
        )
        with self._media.open_for_analysis(owner_id, wall.photo_media_id) as path:
            return geometry.flatten_jpeg(path, corners, size, FLAT_LONGEST_PX)

    # --- problems ----------------------------------------------------------------------------

    def create_problem(self, owner_id: int, wall_id: int, data: ProblemInput) -> Problem:
        """Create a problem on a wall; no colour means its holds are tagged by hand.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            data: Name and optional colour.

        Returns:
            The new problem.

        Raises:
            WallNotFound: If the owner has no such wall.
        """
        self.get_wall(owner_id, wall_id)
        problem = Problem(owner_id=owner_id, wall_id=wall_id, name=data.name, colour=data.colour)
        return self._repo.add_problem(problem)

    def get_problem(self, owner_id: int, problem_id: int) -> Problem:
        """Return one of the owner's problems.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The problem.

        Raises:
            ProblemNotFound: If the owner has no such problem.
        """
        problem = self._repo.get_problem(owner_id, problem_id)
        if problem is None:
            raise ProblemNotFound(problem_id)
        return problem

    def list_problems(self, owner_id: int, wall_id: int) -> list[tuple[Problem, ProblemSummary]]:
        """Return the problems on a wall with their hold counts.

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.

        Returns:
            Each problem and its summary, oldest first.
        """
        return [
            (problem, self._summarise(owner_id, problem))
            for problem in self._repo.list_problems(owner_id, wall_id)
        ]

    def summary(self, owner_id: int, problem_id: int) -> ProblemSummary:
        """Count a problem's holds, start holds and top holds.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The counts.

        Raises:
            ProblemNotFound: If the owner has no such problem.
        """
        return self._summarise(owner_id, self.get_problem(owner_id, problem_id))

    def holds(self, owner_id: int, wall_id: int, problem_id: int | None = None) -> list[HoldView]:
        """Return a wall's holds, each with its role in a problem (if one is given).

        Args:
            owner_id: The owner's ID.
            wall_id: The wall's ID.
            problem_id: The problem whose roles to show, if any.

        Returns:
            The holds.
        """
        roles = self._repo.problem_roles(owner_id, problem_id) if problem_id else {}
        return [
            HoldView(
                id=hold.id,
                x=hold.x,
                y=hold.y,
                outline=[(x, y) for x, y in hold.outline],
                user_added=hold.user_added,
                role=roles.get(hold.id),
            )
            for hold in self._repo.list_holds(owner_id, wall_id)
            if hold.id is not None
        ]

    def detect_holds(self, owner_id: int, problem_id: int) -> int:
        """Detect holds and add them to the problem (F2.2, F2.15).

        A problem with a colour gets holds of that colour; one without (on a gym or home wall)
        gets every hold. With wall sections, only holds inside them count (ADR 009). Holds
        already on the wall at the same place are reused, so detecting twice doesn't create
        duplicates.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The number of holds found.

        Raises:
            ProblemNotFound: If the owner has no such problem.
        """
        problem = self.get_problem(owner_id, problem_id)
        wall = self.get_wall(owner_id, problem.wall_id)
        if not detection_available(wall, problem):
            return 0
        colour = HoldColour(problem.colour) if problem.colour else None
        sections = [
            [(x, y) for x, y in section.corners]
            for section in self._repo.list_sections(owner_id, problem.wall_id)
        ]
        with self._media.open_for_analysis(owner_id, wall.photo_media_id) as path:
            candidates = self._detector.detect(path, colour, sections)
        existing = self._repo.list_holds(owner_id, wall.id or 0)
        scale = max(wall.photo_width, wall.photo_height)
        new: list[Hold] = []
        matched: list[Hold] = []
        for candidate in candidates:
            same = _nearest(existing, candidate.x, candidate.y, wall, scale)
            if same is not None:
                matched.append(same)
            else:
                new.append(
                    Hold(
                        owner_id=owner_id,
                        wall_id=problem.wall_id,
                        x=candidate.x,
                        y=candidate.y,
                        outline=[[x, y] for x, y in candidate.outline],
                        colour=problem.colour,
                        confidence=candidate.confidence,
                    )
                )
        stored = self._repo.add_holds(owner_id, problem.wall_id, new) if new else []
        roles = self._repo.problem_roles(owner_id, problem_id)
        for hold in [*matched, *stored]:
            if hold.id is not None and hold.id not in roles:
                self._repo.set_role(owner_id, problem_id, hold.id, HoldRole.HOLD)
        problem.detected_count = len(candidates)
        self._repo.save_problem(problem)
        what = problem.colour or "any-colour"
        logger.info("Problem %s: %d %s holds detected", problem_id, len(candidates), what)
        return len(candidates)

    def add_hold(self, owner_id: int, problem_id: int, x: float, y: float) -> None:
        """Tag a new hold by hand and add it to the problem (F2.3, F2.9).

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.
            x: Centre, as a fraction of the photo width.
            y: Centre, as a fraction of the photo height.

        Raises:
            ProblemNotFound: If the owner has no such problem.
        """
        problem = self.get_problem(owner_id, problem_id)
        hold = Hold(owner_id=owner_id, wall_id=problem.wall_id, x=x, y=y, user_added=True)
        [stored] = self._repo.add_holds(owner_id, problem.wall_id, [hold])
        assert stored.id is not None
        self._repo.set_role(owner_id, problem_id, stored.id, HoldRole.HOLD)
        self._count_correction(problem)

    def toggle_hold(self, owner_id: int, problem_id: int, hold_id: int) -> None:
        """Put a wall hold into the problem, or take it out (F2.3).

        A hand-tagged hold taken out of its last problem is deleted from the wall.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.
            hold_id: A hold on the problem's wall.

        Raises:
            ProblemNotFound: If the owner has no such problem.
            HoldNotFound: If the hold isn't on the problem's wall.
        """
        problem = self.get_problem(owner_id, problem_id)
        hold = self._wall_hold(owner_id, problem, hold_id)
        if hold_id in self._repo.problem_roles(owner_id, problem_id):
            self._repo.set_role(owner_id, problem_id, hold_id, None)
            if hold.user_added and not self._repo.hold_in_use(owner_id, hold_id):
                self._repo.delete_hold(owner_id, hold_id)
        else:
            self._repo.set_role(owner_id, problem_id, hold_id, HoldRole.HOLD)
        self._count_correction(problem)

    def toggle_role(self, owner_id: int, problem_id: int, hold_id: int, role: HoldRole) -> None:
        """Mark a hold as a start or top hold, or unmark it if it already is (F2.4).

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.
            hold_id: A hold on the problem's wall; added to the problem if needed.
            role: START or TOP.

        Raises:
            ProblemNotFound: If the owner has no such problem.
            HoldNotFound: If the hold isn't on the problem's wall.
        """
        problem = self.get_problem(owner_id, problem_id)
        self._wall_hold(owner_id, problem, hold_id)
        current = self._repo.problem_roles(owner_id, problem_id).get(hold_id)
        new_role = HoldRole.HOLD if current is role else role
        self._repo.set_role(owner_id, problem_id, hold_id, new_role)

    def delete_problem(self, owner_id: int, problem_id: int) -> int:
        """Delete a problem and any hand-tagged holds only it used.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The ID of the wall the problem was on.

        Raises:
            ProblemNotFound: If the owner has no such problem.
        """
        problem = self.get_problem(owner_id, problem_id)
        hold_ids = list(self._repo.problem_roles(owner_id, problem_id))
        videos = self._attempts.media_ids(owner_id, problem_id=problem_id) if self._attempts else []
        self._repo.delete_problem(owner_id, problem_id)
        for media_id in videos:
            self._media.delete(owner_id, media_id)
        holds = {hold.id: hold for hold in self._repo.list_holds(owner_id, problem.wall_id)}
        for hold_id in hold_ids:
            hold = holds.get(hold_id)
            if hold and hold.user_added and not self._repo.hold_in_use(owner_id, hold_id):
                self._repo.delete_hold(owner_id, hold_id)
        return problem.wall_id

    # --- helpers -----------------------------------------------------------------------------

    def _summarise(self, owner_id: int, problem: Problem) -> ProblemSummary:
        roles = list(self._repo.problem_roles(owner_id, problem.id or 0).values())
        return ProblemSummary(
            holds=len(roles),
            starts=roles.count(HoldRole.START),
            tops=roles.count(HoldRole.TOP),
        )

    def _section(self, owner_id: int, wall_id: int, section_id: int) -> tuple[Wall, WallSection]:
        wall = self.get_wall(owner_id, wall_id)
        for section in self._repo.list_sections(owner_id, wall_id):
            if section.id == section_id:
                return wall, section
        raise SectionNotFound(section_id)

    def _wall_hold(self, owner_id: int, problem: Problem, hold_id: int) -> Hold:
        for hold in self._repo.list_holds(owner_id, problem.wall_id):
            if hold.id == hold_id:
                return hold
        raise HoldNotFound(hold_id)

    def _count_correction(self, problem: Problem) -> None:
        """Count a user add or remove after detection (ADR 006 success metric)."""
        if problem.detected_count:
            problem.corrections += 1
            self._repo.save_problem(problem)


def detection_available(wall: Wall, problem: Problem) -> bool:
    """Whether a problem's holds can be detected: by colour, or every hold off outdoor rock.

    Args:
        wall: The problem's wall.
        problem: The problem.

    Returns:
        True if the editor should offer detection.
    """
    return problem.colour is not None or wall.kind != WallKind.OUTDOOR


def describe_angle(angle_deg: float) -> str:
    """Describe a wall angle in climbers' terms.

    Args:
        angle_deg: Degrees from vertical; negative is slab, positive is overhang.

    Returns:
        E.g. "Vertical", "10° slab" or "30° overhang".
    """
    if angle_deg == 0:
        return "Vertical"
    kind = "overhang" if angle_deg > 0 else "slab"
    return f"{abs(angle_deg):g}° {kind}"


def _nearest(holds: list[Hold], x: float, y: float, wall: Wall, scale: int) -> Hold | None:
    def distance(hold: Hold) -> float:
        dx = (hold.x - x) * wall.photo_width / scale
        dy = (hold.y - y) * wall.photo_height / scale
        return math.hypot(dx, dy)

    closest = min(holds, key=distance, default=None)
    if closest is not None and distance(closest) <= SAME_HOLD_DISTANCE:
        return closest
    return None
