"""Contract tests: every WallRepository implementation must behave the same way."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from app.db import create_db_engine, init_db
from app.exceptions import HoldNotFound, ProblemNotFound, WallNotFound
from app.interfaces import WallRepository
from app.models import Hold, Problem, Wall, WallSection
from app.schemas.wall import HoldRole
from app.storage.repository import SqlAccountRepository
from app.storage.wall_repository import SqlWallRepository
from tests.conftest import make_settings


@dataclass
class Setup:
    repo: WallRepository
    ana: int
    ben: int


def _sql(tmp_path: Path) -> Setup:
    engine = create_db_engine(make_settings(tmp_path, database_url="sqlite:///:memory:"))
    init_db(engine)
    accounts = SqlAccountRepository(engine)
    ana, ben = (accounts.add_user(f"{n}@example.com", "hash").id for n in ("ana", "ben"))
    assert ana is not None and ben is not None
    return Setup(SqlWallRepository(engine), ana, ben)


IMPLEMENTATIONS: dict[str, Callable[[Path], Setup]] = {"sql": _sql}


@pytest.fixture(params=list(IMPLEMENTATIONS))
def s(request: pytest.FixtureRequest, tmp_path: Path) -> Setup:
    return IMPLEMENTATIONS[request.param](tmp_path)


def _wall(s: Setup, owner: int | None = None, name: str = "Cave") -> int:
    wall = s.repo.add_wall(
        Wall(
            owner_id=owner or s.ana,
            name=name,
            kind="gym",
            photo_media_id="a" * 32 + ".jpg",
            photo_width=1200,
            photo_height=900,
        )
    )
    assert wall.id is not None
    return wall.id


def _hold(s: Setup, wall_id: int, owner: int | None = None) -> int:
    [hold] = s.repo.add_holds(owner or s.ana, wall_id, [Hold(owner_id=0, wall_id=0, x=0.5, y=0.5)])
    assert hold.id is not None
    return hold.id


def _problem(s: Setup, wall_id: int, owner: int | None = None) -> int:
    problem = s.repo.add_problem(Problem(owner_id=owner or s.ana, wall_id=wall_id, name="P"))
    assert problem.id is not None
    return problem.id


def test_wall_is_found_by_its_owner_only(s: Setup) -> None:
    wall_id = _wall(s)
    assert s.repo.get_wall(s.ana, wall_id) is not None
    assert s.repo.get_wall(s.ben, wall_id) is None


def test_walls_are_listed_per_owner_newest_first(s: Setup) -> None:
    _wall(s, name="Old")
    _wall(s, name="New")
    _wall(s, owner=s.ben, name="Ben's")
    assert [wall.name for wall in s.repo.list_walls(s.ana)] == ["New", "Old"]


def test_saving_a_wall_persists_changes(s: Setup) -> None:
    wall = s.repo.get_wall(s.ana, _wall(s))
    assert wall is not None
    wall.angle_deg = 20.0
    s.repo.save_wall(wall)
    stored = s.repo.get_wall(s.ana, wall.id or 0)
    assert stored is not None and stored.angle_deg == 20.0


def test_saving_a_wall_as_another_owner_changes_nothing(s: Setup) -> None:
    wall = s.repo.get_wall(s.ana, _wall(s))
    assert wall is not None
    wall.owner_id, wall.name = s.ben, "Stolen"
    s.repo.save_wall(wall)
    stored = s.repo.get_wall(s.ana, wall.id or 0)
    assert stored is not None and stored.name == "Cave"


def test_another_owner_cannot_delete_a_wall(s: Setup) -> None:
    wall_id = _wall(s)
    s.repo.delete_wall(s.ben, wall_id)
    assert s.repo.get_wall(s.ana, wall_id) is not None


def test_deleting_a_wall_deletes_its_holds_and_problems(s: Setup) -> None:
    wall_id = _wall(s)
    _hold(s, wall_id)
    problem_id = _problem(s, wall_id)
    s.repo.delete_wall(s.ana, wall_id)
    assert s.repo.list_holds(s.ana, wall_id) == []
    assert s.repo.get_problem(s.ana, problem_id) is None


def test_holds_cannot_be_added_to_another_owners_wall(s: Setup) -> None:
    with pytest.raises(WallNotFound):
        _hold(s, _wall(s), owner=s.ben)


def test_holds_are_listed_for_their_owner_only(s: Setup) -> None:
    wall_id = _wall(s)
    _hold(s, wall_id)
    assert len(s.repo.list_holds(s.ana, wall_id)) == 1
    assert s.repo.list_holds(s.ben, wall_id) == []


def test_another_owner_cannot_delete_a_hold(s: Setup) -> None:
    wall_id = _wall(s)
    hold_id = _hold(s, wall_id)
    s.repo.delete_hold(s.ben, hold_id)
    assert len(s.repo.list_holds(s.ana, wall_id)) == 1


def test_problem_cannot_be_added_to_another_owners_wall(s: Setup) -> None:
    with pytest.raises(WallNotFound):
        _problem(s, _wall(s), owner=s.ben)


def test_problem_is_found_by_its_owner_only(s: Setup) -> None:
    problem_id = _problem(s, _wall(s))
    assert s.repo.get_problem(s.ana, problem_id) is not None
    assert s.repo.get_problem(s.ben, problem_id) is None


def test_problems_are_listed_oldest_first(s: Setup) -> None:
    wall_id = _wall(s)
    first, second = _problem(s, wall_id), _problem(s, wall_id)
    assert [p.id for p in s.repo.list_problems(s.ana, wall_id)] == [first, second]


def test_saving_a_problem_as_another_owner_changes_nothing(s: Setup) -> None:
    problem = s.repo.get_problem(s.ana, _problem(s, _wall(s)))
    assert problem is not None
    problem.owner_id, problem.name = s.ben, "Stolen"
    s.repo.save_problem(problem)
    stored = s.repo.get_problem(s.ana, problem.id or 0)
    assert stored is not None and stored.name == "P"


def test_roles_can_be_set_changed_and_removed(s: Setup) -> None:
    wall_id = _wall(s)
    hold_id, problem_id = _hold(s, wall_id), _problem(s, wall_id)
    s.repo.set_role(s.ana, problem_id, hold_id, HoldRole.HOLD)
    s.repo.set_role(s.ana, problem_id, hold_id, HoldRole.START)
    assert s.repo.problem_roles(s.ana, problem_id) == {hold_id: HoldRole.START}
    assert s.repo.hold_in_use(s.ana, hold_id)
    s.repo.set_role(s.ana, problem_id, hold_id, None)
    assert s.repo.problem_roles(s.ana, problem_id) == {}
    assert not s.repo.hold_in_use(s.ana, hold_id)


def test_removing_a_hold_not_in_the_problem_is_harmless(s: Setup) -> None:
    wall_id = _wall(s)
    s.repo.set_role(s.ana, _problem(s, wall_id), _hold(s, wall_id), None)


def test_roles_are_hidden_from_another_owner(s: Setup) -> None:
    wall_id = _wall(s)
    hold_id, problem_id = _hold(s, wall_id), _problem(s, wall_id)
    s.repo.set_role(s.ana, problem_id, hold_id, HoldRole.TOP)
    assert s.repo.problem_roles(s.ben, problem_id) == {}


def test_another_owner_cannot_set_roles(s: Setup) -> None:
    wall_id = _wall(s)
    with pytest.raises(ProblemNotFound):
        s.repo.set_role(s.ben, _problem(s, wall_id), _hold(s, wall_id), HoldRole.HOLD)


def test_a_hold_from_another_wall_cannot_join_a_problem(s: Setup) -> None:
    problem_id = _problem(s, _wall(s))
    other_hold = _hold(s, _wall(s, name="Other"))
    with pytest.raises(HoldNotFound):
        s.repo.set_role(s.ana, problem_id, other_hold, HoldRole.HOLD)


def test_deleting_a_hold_removes_it_from_problems(s: Setup) -> None:
    wall_id = _wall(s)
    hold_id, problem_id = _hold(s, wall_id), _problem(s, wall_id)
    s.repo.set_role(s.ana, problem_id, hold_id, HoldRole.HOLD)
    s.repo.delete_hold(s.ana, hold_id)
    assert s.repo.problem_roles(s.ana, problem_id) == {}


def test_another_owner_cannot_delete_a_problem(s: Setup) -> None:
    problem_id = _problem(s, _wall(s))
    s.repo.delete_problem(s.ben, problem_id)
    assert s.repo.get_problem(s.ana, problem_id) is not None


# --- sections (stage 3, ADR 009) -----------------------------------------------------------

CORNERS = [[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]


def _section(s: Setup, wall_id: int, owner: int | None = None, position: int = 0) -> int:
    section = s.repo.add_section(
        WallSection(owner_id=owner or s.ana, wall_id=wall_id, position=position, corners=CORNERS)
    )
    assert section.id is not None
    return section.id


def test_sections_are_listed_in_position_order(s: Setup) -> None:
    wall_id = _wall(s)
    second = _section(s, wall_id, position=1)
    first = _section(s, wall_id, position=0)
    assert [section.id for section in s.repo.list_sections(s.ana, wall_id)] == [first, second]
    assert s.repo.list_sections(s.ana, wall_id)[0].corners == CORNERS


def test_sections_belong_to_their_owner_only(s: Setup) -> None:
    wall_id = _wall(s)
    section_id = _section(s, wall_id)
    assert s.repo.list_sections(s.ben, wall_id) == []
    s.repo.delete_section(s.ben, section_id)
    assert len(s.repo.list_sections(s.ana, wall_id)) == 1
    with pytest.raises(WallNotFound):
        _section(s, wall_id, owner=s.ben)


def test_deleting_a_section_or_its_wall_removes_it(s: Setup) -> None:
    wall_id = _wall(s)
    section_id = _section(s, wall_id)
    s.repo.delete_section(s.ana, section_id)
    assert s.repo.list_sections(s.ana, wall_id) == []
    _section(s, wall_id)
    s.repo.delete_wall(s.ana, wall_id)
    assert s.repo.list_sections(s.ana, wall_id) == []
