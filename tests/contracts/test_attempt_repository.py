"""Contract tests: every AttemptRepository implementation must behave the same way."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from app.db import create_db_engine, init_db
from app.exceptions import ProblemNotFound
from app.interfaces import AttemptRepository, WallRepository
from app.models import Attempt, Problem, Wall
from app.storage.attempt_repository import SqlAttemptRepository
from app.storage.repository import SqlAccountRepository
from app.storage.wall_repository import SqlWallRepository
from tests.conftest import make_settings


@dataclass
class Setup:
    repo: AttemptRepository
    walls: WallRepository
    ana: int
    ben: int


def _sql(tmp_path: Path) -> Setup:
    engine = create_db_engine(make_settings(tmp_path, database_url="sqlite:///:memory:"))
    init_db(engine)
    accounts = SqlAccountRepository(engine)
    ana, ben = (accounts.add_user(f"{n}@example.com", "hash").id for n in ("ana", "ben"))
    assert ana is not None and ben is not None
    return Setup(SqlAttemptRepository(engine), SqlWallRepository(engine), ana, ben)


IMPLEMENTATIONS: dict[str, Callable[[Path], Setup]] = {"sql": _sql}


@pytest.fixture(params=list(IMPLEMENTATIONS))
def s(request: pytest.FixtureRequest, tmp_path: Path) -> Setup:
    return IMPLEMENTATIONS[request.param](tmp_path)


def _problem(s: Setup, owner: int | None = None) -> tuple[int, int]:
    owner = owner or s.ana
    wall = s.walls.add_wall(
        Wall(owner_id=owner, name="W", kind="home", photo_media_id="a" * 32 + ".jpg",
             photo_width=1200, photo_height=900)
    )  # fmt: skip
    assert wall.id is not None
    problem = s.walls.add_problem(Problem(owner_id=owner, wall_id=wall.id, name="P"))
    assert problem.id is not None
    return wall.id, problem.id


def _attempt(s: Setup, problem_id: int, owner: int | None = None, **values: object) -> int:
    attempt = s.repo.add_attempt(
        Attempt(owner_id=owner or s.ana, problem_id=problem_id, **values)  # type: ignore[arg-type]
    )
    assert attempt.id is not None
    return attempt.id


def test_attempt_is_found_by_its_owner_only(s: Setup) -> None:
    _, problem_id = _problem(s)
    attempt_id = _attempt(s, problem_id)
    found = s.repo.get_attempt(s.ana, attempt_id)
    assert found is not None and found.status == "processing"
    assert s.repo.get_attempt(s.ben, attempt_id) is None


def test_attempts_cannot_be_added_to_another_owners_problem(s: Setup) -> None:
    _, problem_id = _problem(s)
    with pytest.raises(ProblemNotFound):
        _attempt(s, problem_id, owner=s.ben)


def test_attempts_are_listed_newest_first_per_problem(s: Setup) -> None:
    _, problem_id = _problem(s)
    _, other_problem = _problem(s)
    first, second = _attempt(s, problem_id), _attempt(s, problem_id)
    _attempt(s, other_problem)
    assert [a.id for a in s.repo.list_attempts(s.ana, problem_id)] == [second, first]
    assert s.repo.list_attempts(s.ben, problem_id) == []


def test_saving_keeps_json_fields_and_ignores_other_owners(s: Setup) -> None:
    _, problem_id = _problem(s)
    attempt = s.repo.get_attempt(s.ana, _attempt(s, problem_id))
    assert attempt is not None
    attempt.status = "ready"
    attempt.quality_issues = [{"code": "too_short", "message": "Short", "blocking": False}]
    attempt.registration = {"method": "manual", "sections": {}}
    s.repo.save_attempt(attempt)
    stored = s.repo.get_attempt(s.ana, attempt.id or 0)
    assert stored is not None and stored.status == "ready"
    assert stored.quality_issues[0]["code"] == "too_short"
    assert stored.registration == {"method": "manual", "sections": {}}
    stored.owner_id, stored.status = s.ben, "failed"
    s.repo.save_attempt(stored)
    assert (s.repo.get_attempt(s.ana, attempt.id or 0) or stored).status == "ready"


def test_delete_removes_only_the_owners_attempt(s: Setup) -> None:
    _, problem_id = _problem(s)
    attempt_id = _attempt(s, problem_id)
    s.repo.delete_attempt(s.ben, attempt_id)
    assert s.repo.get_attempt(s.ana, attempt_id) is not None
    s.repo.delete_attempt(s.ana, attempt_id)
    assert s.repo.get_attempt(s.ana, attempt_id) is None


def test_media_ids_by_wall_or_problem(s: Setup) -> None:
    wall_id, problem_id = _problem(s)
    _attempt(s, problem_id, video_media_id="v1.mp4", frame_media_id="f1.jpg")
    _attempt(s, problem_id, upload_media_id="u2.mov")
    assert sorted(s.repo.media_ids(s.ana, wall_id=wall_id)) == ["f1.jpg", "u2.mov", "v1.mp4"]
    assert sorted(s.repo.media_ids(s.ana, problem_id=problem_id)) == ["f1.jpg", "u2.mov", "v1.mp4"]
    assert s.repo.media_ids(s.ben, wall_id=wall_id) == []
    assert s.repo.media_ids(s.ana) == []


def test_deleting_the_problem_removes_its_attempts(s: Setup) -> None:
    _, problem_id = _problem(s)
    attempt_id = _attempt(s, problem_id)
    s.walls.delete_problem(s.ana, problem_id)
    assert s.repo.get_attempt(s.ana, attempt_id) is None


def test_fail_unfinished_marks_only_processing_attempts(s: Setup) -> None:
    _, problem_id = _problem(s)
    stuck = _attempt(s, problem_id)
    done = _attempt(s, problem_id, status="ready")
    assert s.repo.fail_unfinished("Restarted") == 1
    failed = s.repo.get_attempt(s.ana, stuck)
    assert failed is not None and failed.status == "failed" and failed.status_message == "Restarted"
    assert (s.repo.get_attempt(s.ana, done) or failed).status == "ready"
