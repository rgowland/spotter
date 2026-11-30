"""Helpers for driving the wall and problem pages through the test client."""

import html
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


# --- stage 3: wall sections and attempts --------------------------------------------------------

_SECTION = re.compile(r'data-section-id="(\d+)"')
_VIDEO_HOLD = re.compile(
    r'class="video-hold[^"]*" data-hold-id="(\d+)" data-x="([0-9.]+)" data-y="([0-9.]+)"'
)
_ISSUE = re.compile(r'class="quality-issue" data-code="(\w+)" data-blocking="(true|false)"')
_STATUS = re.compile(r'data-status="(\w+)"')
_REGISTRATION = re.compile(r'data-registration="(\w+)"')


def section_form(
    corners: list[tuple[float, float]], width: str = "", height: str = ""
) -> dict[str, str]:
    """Form fields for four corners (any order) and an optional size in the user's units."""
    data = {"width": width, "height": height}
    for index, (x, y) in enumerate(corners, start=1):
        data[f"x{index}"], data[f"y{index}"] = str(x), str(y)
    return data


def add_section(
    client: TestClient,
    wall_id: int,
    corners: list[tuple[float, float]],
    width: str = "",
    height: str = "",
) -> int:
    """Mark a wall section and return its ID."""
    response = client.post(
        f"/walls/{wall_id}/sections",
        data=section_form(corners, width, height),
        follow_redirects=False,
    )
    assert response.status_code == 303, response.text
    return max(int(i) for i in _SECTION.findall(client.get(f"/walls/{wall_id}").text))


def section_ids(page: str) -> list[int]:
    """The sections drawn on a wall page."""
    return sorted({int(i) for i in _SECTION.findall(page)})


def upload_attempt(
    client: TestClient, problem_id: int, video: bytes, filename: str = "attempt.mp4"
) -> int:
    """Upload an attempt video; background processing finishes before TestClient returns."""
    response = client.post(
        f"/problems/{problem_id}/attempts",
        files={"video": (filename, video, "application/octet-stream")},
        follow_redirects=False,
    )
    assert response.status_code == 303, response.text
    return int(response.headers["location"].rsplit("/", 1)[1])


@dataclass(frozen=True)
class AttemptPage:
    """What an attempt page shows."""

    status: str
    issues: dict[str, bool]  # code -> blocking
    registration: str | None
    holds: dict[int, tuple[float, float]]  # hold ID -> position in the video (fractions)
    text: str


def attempt_page(client: TestClient, attempt_id: int) -> AttemptPage:
    """Fetch and parse an attempt page."""
    response = client.get(f"/attempts/{attempt_id}")
    assert response.status_code == 200, response.text
    text = html.unescape(response.text)
    status = _STATUS.search(text)
    registration = _REGISTRATION.search(text)
    return AttemptPage(
        status=status.group(1) if status else "",
        issues={code: blocking == "true" for code, blocking in _ISSUE.findall(text)},
        registration=registration.group(1) if registration else None,
        holds={int(i): (float(x), float(y)) for i, x, y in _VIDEO_HOLD.findall(text)},
        text=text,
    )
