"""Helpers for driving the wall and problem pages through the test client."""

import math
import re
from dataclasses import dataclass

from fastapi.testclient import TestClient

from tests.images import wall_photo

_HOLD = re.compile(r'data-hold-id="(\d+)" data-role="(\w+)" data-x="([0-9.]+)" data-y="([0-9.]+)"')


@dataclass(frozen=True)
class HoldOnPage:
    """A hold as drawn in the editor."""

    id: int
    role: str  # "none" (on the wall, not in this problem), "hold", "start" or "top"
    x: float
    y: float


def create_wall(
    client: TestClient,
    name: str = "Cave",
    kind: str = "gym",
    photo: bytes | None = None,
    filename: str = "wall.jpg",
) -> int:
    """Upload a wall photo and return the new wall's ID."""
    response = client.post(
        "/walls",
        data={"name": name, "kind": kind},
        files={"photo": (filename, photo if photo is not None else wall_photo(), "image/jpeg")},
        follow_redirects=False,
    )
    assert response.status_code == 303, response.text
    return int(response.headers["location"].rsplit("/", 1)[1])


def create_problem(
    client: TestClient, wall_id: int, name: str = "Red one", colour: str = ""
) -> int:
    """Create a problem on a wall and return its ID."""
    response = client.post(
        f"/walls/{wall_id}/problems",
        data={"name": name, "colour": colour},
        follow_redirects=False,
    )
    assert response.status_code == 303, response.text
    return int(response.headers["location"].rsplit("/", 1)[1])


def holds_on(page: str) -> list[HoldOnPage]:
    """Parse the holds drawn in an editor page or partial."""
    return [HoldOnPage(int(i), role, float(x), float(y)) for i, role, x, y in _HOLD.findall(page)]


def in_problem(page: str) -> list[HoldOnPage]:
    """Holds that belong to the problem (any role)."""
    return [hold for hold in holds_on(page) if hold.role != "none"]


def near(hold: HoldOnPage, point: tuple[float, float], tolerance: float = 0.03) -> bool:
    """Whether a hold's centre is within tolerance of a normalised point."""
    return math.dist((hold.x, hold.y), point) <= tolerance


def edit(client: TestClient, problem_id: int, **values: object) -> str:
    """Send one hold-editor action and return the redrawn editor."""
    response = client.post(
        f"/problems/{problem_id}/holds", data={k: str(v) for k, v in values.items()}
    )
    assert response.status_code == 200, response.text
    return response.text
