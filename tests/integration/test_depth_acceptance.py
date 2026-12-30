"""Acceptance tests: hold detection with a depth estimator (REQ-WALL-001, REQ-WALL-008; ADR 011).

The pale wall's white holds barely differ from the wall in colour, so colour thresholds alone
can't separate them; depth shows that they stand out from it.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import make_settings, sign_up
from tests.depth_helpers import BumpDepth
from tests.images import PALE_BLUE_HOLDS, PALE_WHITE_HOLDS, pale_wall_photo
from tests.walls_helpers import HoldOnPage, create_problem, create_wall, in_problem, near

ALL_HOLDS = PALE_WHITE_HOLDS + PALE_BLUE_HOLDS


@pytest.fixture
def depth_client(tmp_path: Path) -> Iterator[TestClient]:
    app = create_app(make_settings(tmp_path), depth_estimator=BumpDepth(ALL_HOLDS))
    with TestClient(app) as client:
        yield client


def _detect(client: TestClient, colour: str, kind: str = "gym") -> list[HoldOnPage]:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, name="Pale", kind=kind, photo=pale_wall_photo())
    problem_id = create_problem(client, wall_id, name="Problem", colour=colour)
    response = client.post(f"/problems/{problem_id}/detect")
    assert response.status_code == 200, response.text
    return in_problem(response.text)


def _hits(found: list[HoldOnPage], truth: list[tuple[float, float]]) -> int:
    return sum(any(near(hold, point, 0.02) for hold in found) for point in truth)


@pytest.mark.req("REQ-WALL-001")
def test_white_holds_on_a_pale_wall_are_found_with_depth(depth_client: TestClient) -> None:
    found = _detect(depth_client, "white")
    assert _hits(found, PALE_WHITE_HOLDS) == len(PALE_WHITE_HOLDS)
    assert _hits(found, PALE_BLUE_HOLDS) == 0, "a blue hold isn't white"
    assert len(found) == len(PALE_WHITE_HOLDS), found


@pytest.mark.req("REQ-WALL-001")
def test_detection_still_works_without_a_depth_model(client: TestClient) -> None:
    found = _detect(client, "blue")
    assert _hits(found, PALE_BLUE_HOLDS) == 1


@pytest.mark.req("REQ-WALL-008")
def test_find_all_holds_uses_depth_for_holds_that_match_the_wall(
    depth_client: TestClient,
) -> None:
    found = _detect(depth_client, "", kind="home")
    assert _hits(found, ALL_HOLDS) == len(ALL_HOLDS)
    assert len(found) <= len(ALL_HOLDS) + 1, found
