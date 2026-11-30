"""Tests for app/services/walls.py."""

from pathlib import Path

import pytest

from app.db import create_db_engine, init_db
from app.exceptions import HoldNotFound, InvalidPhoto, ProblemNotFound, WallNotFound
from app.schemas.wall import (
    CandidateHold,
    HoldColour,
    HoldRole,
    ProblemInput,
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

    def detect(self, image_path: Path, colour: HoldColour) -> list[CandidateHold]:
        assert image_path.is_file()
        self.calls += 1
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


def _wall(service: WallService, owner: int) -> int:
    wall = service.create_wall(owner, WallInput(name="Cave", kind=WallKind.GYM), wall_photo())
    assert wall.id is not None
    return wall.id


def _problem(service: WallService, owner: int, colour: HoldColour | None = HoldColour.RED) -> int:
    problem = service.create_problem(
        owner, _wall(service, owner), ProblemInput(name="P", colour=colour)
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


def test_problem_without_colour_skips_detection(
    setup: tuple[WallService, int], detector: FakeDetector
) -> None:
    service, owner = setup
    assert service.detect_holds(owner, _problem(service, owner, colour=None)) == 0
    assert detector.calls == 0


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
