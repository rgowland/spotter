"""Tests for app/services/walls.py."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from app.db import create_db_engine, init_db
from app.exceptions import (
    HoldNotFound,
    InvalidPhoto,
    InvalidSection,
    ProblemNotFound,
    SectionNotFound,
    WallNotFound,
)
from app.schemas.wall import (
    CandidateHold,
    HoldColour,
    HoldRole,
    Point,
    ProblemInput,
    SectionInput,
    WallInput,
    WallKind,
)
from app.services.walls import WallService, describe_angle
from app.storage.media_fs import FileSystemMediaStore
from app.storage.repository import SqlAccountRepository
from app.storage.wall_repository import SqlWallRepository
from tests.conftest import make_settings
from tests.images import wall_photo


class FakeDetector:
    """Returns fixed candidates and counts calls."""

    def __init__(self, candidates: list[CandidateHold]) -> None:
        self.candidates = candidates
        self.calls = 0
        self.colour: HoldColour | None = None
        self.sections: list[list[tuple[float, float]]] = []

    def detect(
        self,
        image_path: Path,
        colour: HoldColour | None,
        sections: Sequence[Sequence[tuple[float, float]]] = (),
    ) -> list[CandidateHold]:
        assert image_path.is_file()
        self.calls += 1
        self.colour = colour
        self.sections = [list(section) for section in sections]
        return self.candidates


CANDIDATES = [
    CandidateHold(x=0.2, y=0.3, outline=[(0.19, 0.29), (0.21, 0.29), (0.2, 0.31)], confidence=0.9),
    CandidateHold(x=0.6, y=0.7, confidence=0.8),
]


@pytest.fixture
def detector() -> FakeDetector:
    return FakeDetector(CANDIDATES)


@pytest.fixture
def media(tmp_path: Path) -> FileSystemMediaStore:
    return FileSystemMediaStore(tmp_path / "media")


@pytest.fixture
def setup(
    tmp_path: Path, detector: FakeDetector, media: FileSystemMediaStore
) -> tuple[WallService, int]:
    engine = create_db_engine(make_settings(tmp_path, database_url="sqlite:///:memory:"))
    init_db(engine)
    owner = SqlAccountRepository(engine).add_user("ana@example.com", "hash").id
    assert owner is not None
    service = WallService(SqlWallRepository(engine), media, detector, 2400, 5_000_000)
    return service, owner


def _wall(service: WallService, owner: int, kind: WallKind = WallKind.GYM) -> int:
    wall = service.create_wall(owner, WallInput(name="Cave", kind=kind), wall_photo())
    assert wall.id is not None
    return wall.id


def _problem(
    service: WallService,
    owner: int,
    colour: HoldColour | None = HoldColour.RED,
    kind: WallKind = WallKind.GYM,
) -> int:
    problem = service.create_problem(
        owner, _wall(service, owner, kind), ProblemInput(name="P", colour=colour)
    )
    assert problem.id is not None
    return problem.id


@pytest.mark.parametrize(
    ("angle", "text"), [(0, "Vertical"), (30, "30° overhang"), (-12.5, "12.5° slab")]
)
def test_describe_angle(angle: float, text: str) -> None:
    assert describe_angle(angle) == text


def test_too_large_upload_is_refused(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    with pytest.raises(InvalidPhoto, match="too large"):
        service.create_wall(owner, WallInput(name="x", kind=WallKind.GYM), b"0" * 5_000_001)


def test_unknown_wall_is_not_found(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    with pytest.raises(WallNotFound):
        service.get_wall(owner, 999)


def test_problem_on_unknown_wall_is_refused(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    with pytest.raises(WallNotFound):
        service.create_problem(owner, 999, ProblemInput(name="P"))


def test_unknown_problem_is_not_found(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    with pytest.raises(ProblemNotFound):
        service.summary(owner, 999)


def test_detecting_twice_does_not_duplicate_holds(
    setup: tuple[WallService, int], detector: FakeDetector
) -> None:
    service, owner = setup
    problem_id = _problem(service, owner)
    service.detect_holds(owner, problem_id)
    service.detect_holds(owner, problem_id)
    wall_id = service.get_problem(owner, problem_id).wall_id
    assert detector.calls == 2 and len(service.holds(owner, wall_id)) == 2


def test_second_problem_reuses_holds_already_on_the_wall(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    first = _problem(service, owner)
    wall_id = service.get_problem(owner, first).wall_id
    second = service.create_problem(owner, wall_id, ProblemInput(name="Q", colour=HoldColour.RED))
    assert second.id is not None
    service.detect_holds(owner, first)
    service.detect_holds(owner, second.id)
    assert len(service.holds(owner, wall_id)) == 2
    assert service.summary(owner, second.id).holds == 2


def test_outdoor_problem_without_colour_skips_detection(
    setup: tuple[WallService, int], detector: FakeDetector
) -> None:
    service, owner = setup
    problem_id = _problem(service, owner, colour=None, kind=WallKind.OUTDOOR)
    assert service.detect_holds(owner, problem_id) == 0
    assert detector.calls == 0


def test_problem_without_colour_finds_every_hold(
    setup: tuple[WallService, int], detector: FakeDetector
) -> None:
    service, owner = setup
    problem_id = _problem(service, owner, colour=None, kind=WallKind.HOME)
    assert service.detect_holds(owner, problem_id) == len(CANDIDATES)
    assert detector.calls == 1 and detector.colour is None


SQUARE = [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]


def _section_input(corners: list[tuple[float, float]], size: float | None = None) -> SectionInput:
    return SectionInput(corners=[Point(x=x, y=y) for x, y in corners], width_m=size, height_m=size)


def test_detection_is_given_the_wall_sections(
    setup: tuple[WallService, int], detector: FakeDetector
) -> None:
    service, owner = setup
    problem_id = _problem(service, owner)
    wall_id = service.get_problem(owner, problem_id).wall_id
    service.add_section(owner, wall_id, _section_input(list(reversed(SQUARE))))
    service.detect_holds(owner, problem_id)
    assert detector.sections == [SQUARE]  # put back in order: TL, TR, BR, BL


def test_sections_are_numbered_in_the_order_added(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    wall_id = _wall(service, owner)
    first = service.add_section(owner, wall_id, _section_input(SQUARE, size=2.0))
    second = service.add_section(owner, wall_id, _section_input(SQUARE))
    views = service.list_sections(owner, wall_id)
    assert [(v.id, v.number) for v in views] == [(first.id, 1), (second.id, 2)]
    assert views[0].width_m == 2.0 and views[1].width_m is None


def test_a_wall_has_at_most_six_sections(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    wall_id = _wall(service, owner)
    for _ in range(6):
        service.add_section(owner, wall_id, _section_input(SQUARE))
    with pytest.raises(InvalidSection, match="up to 6"):
        service.add_section(owner, wall_id, _section_input(SQUARE))


def test_sections_of_another_wall_are_not_found(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    wall_a, wall_b = _wall(service, owner), _wall(service, owner)
    section = service.add_section(owner, wall_a, _section_input(SQUARE))
    assert section.id is not None
    with pytest.raises(SectionNotFound):
        service.delete_section(owner, wall_b, section.id)
    with pytest.raises(SectionNotFound):
        service.flat_section(owner, wall_b, section.id)
    service.delete_section(owner, wall_a, section.id)
    assert service.list_sections(owner, wall_a) == []


def test_flat_section_is_a_jpeg_with_the_real_proportions(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    wall_id = _wall(service, owner)
    section = service.add_section(
        owner,
        wall_id,
        SectionInput(corners=[Point(x=x, y=y) for x, y in SQUARE], width_m=3.0, height_m=1.5),
    )
    assert section.id is not None
    content = service.flat_section(owner, wall_id, section.id)
    import io

    from PIL import Image

    image = Image.open(io.BytesIO(content))
    assert image.format == "JPEG" and image.size == (1200, 600)


def test_hand_tagging_does_not_count_as_a_correction(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    problem_id = _problem(service, owner, colour=None)
    service.add_hold(owner, problem_id, 0.5, 0.5)
    assert service.get_problem(owner, problem_id).corrections == 0


def test_detected_hold_removed_stays_on_the_wall(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    problem_id = _problem(service, owner)
    service.detect_holds(owner, problem_id)
    wall_id = service.get_problem(owner, problem_id).wall_id
    hold = service.holds(owner, wall_id, problem_id)[0]
    service.toggle_hold(owner, problem_id, hold.id)
    service.toggle_hold(owner, problem_id, hold.id)  # and back in
    assert len(service.holds(owner, wall_id)) == 2
    assert service.summary(owner, problem_id).holds == 2


def test_hand_tagged_hold_used_elsewhere_survives_removal(
    setup: tuple[WallService, int],
) -> None:
    service, owner = setup
    first = _problem(service, owner, colour=None)
    wall_id = service.get_problem(owner, first).wall_id
    second = service.create_problem(owner, wall_id, ProblemInput(name="Q"))
    assert second.id is not None
    service.add_hold(owner, first, 0.5, 0.5)
    hold_id = service.holds(owner, wall_id)[0].id
    service.toggle_hold(owner, second.id, hold_id)  # add to the second problem too
    service.toggle_hold(owner, first, hold_id)  # remove from the first
    assert [hold.id for hold in service.holds(owner, wall_id)] == [hold_id]


def test_marking_start_adds_a_hold_not_yet_in_the_problem(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    first = _problem(service, owner, colour=None)
    wall_id = service.get_problem(owner, first).wall_id
    service.add_hold(owner, first, 0.5, 0.5)
    hold_id = service.holds(owner, wall_id)[0].id
    second = service.create_problem(owner, wall_id, ProblemInput(name="Q"))
    assert second.id is not None
    service.toggle_role(owner, second.id, hold_id, HoldRole.START)
    assert service.holds(owner, wall_id, second.id)[0].role is HoldRole.START


def test_hold_from_another_wall_is_refused(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    first = _problem(service, owner, colour=None)
    service.add_hold(owner, first, 0.5, 0.5)
    hold_id = service.holds(owner, service.get_problem(owner, first).wall_id)[0].id
    other = _problem(service, owner, colour=None)
    with pytest.raises(HoldNotFound):
        service.toggle_hold(owner, other, hold_id)
    with pytest.raises(HoldNotFound):
        service.toggle_role(owner, other, hold_id, HoldRole.TOP)


def test_deleting_a_problem_removes_its_hand_tagged_holds(setup: tuple[WallService, int]) -> None:
    service, owner = setup
    problem_id = _problem(service, owner)
    service.detect_holds(owner, problem_id)
    service.add_hold(owner, problem_id, 0.9, 0.9)
    wall_id = service.delete_problem(owner, problem_id)
    holds = service.holds(owner, wall_id)
    assert len(holds) == 2 and not any(hold.user_added for hold in holds)


def test_deleting_a_wall_removes_its_photo(
    setup: tuple[WallService, int], media: FileSystemMediaStore
) -> None:
    service, owner = setup
    service.delete_wall(owner, _wall(service, owner))
    assert list(media.list_ids(owner)) == []
