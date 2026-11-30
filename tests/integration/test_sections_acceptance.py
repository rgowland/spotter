"""Acceptance tests for stage 3 wall requirements: wall sections and finding every hold."""

import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from tests.conftest import sign_up
from tests.images import (
    HOME_HOLD_COLOURS,
    HOME_HOLDS,
    HOME_SECTION,
    WARPED_CORNERS,
    home_wall_photo,
    warp_point,
)
from tests.walls_helpers import (
    add_section,
    create_problem,
    create_wall,
    in_problem,
    near,
    section_form,
    section_ids,
)

# The home wall's section as it appears in the photo taken at an angle.
WARPED_SECTION = [warp_point(corner, WARPED_CORNERS) for corner in HOME_SECTION]


def _home_wall(client: TestClient, *, warped: bool = False, kind: str = "home") -> int:
    sign_up(client, "ana@example.com")
    return create_wall(client, name="Garage", kind=kind, photo=home_wall_photo(warped=warped))


def _find_all(client: TestClient, wall_id: int, colour: str = "") -> str:
    problem_id = create_problem(client, wall_id, name="Circuit", colour=colour)
    response = client.post(f"/problems/{problem_id}/detect")
    assert response.status_code == 200, response.text
    return response.text


# --- REQ-WALL-007: mark flat wall sections and correct perspective ---------------------------


@pytest.mark.req("REQ-WALL-007")
def test_a_section_is_marked_by_four_corners_in_any_order(client: TestClient) -> None:
    wall_id = _home_wall(client)
    shuffled = [HOME_SECTION[2], HOME_SECTION[0], HOME_SECTION[3], HOME_SECTION[1]]
    section_id = add_section(client, wall_id, shuffled)
    page = client.get(f"/walls/{wall_id}").text
    assert section_ids(page) == [section_id]
    assert f"/walls/{wall_id}/sections/{section_id}/flat" in page


@pytest.mark.req("REQ-WALL-007")
def test_the_flattened_section_undoes_the_camera_angle(client: TestClient) -> None:
    wall_id = _home_wall(client, warped=True)
    section_id = add_section(client, wall_id, WARPED_SECTION)
    response = client.get(f"/walls/{wall_id}/sections/{section_id}/flat")
    assert response.status_code == 200 and response.headers["content-type"] == "image/jpeg"
    flat = np.asarray(Image.open(io.BytesIO(response.content)).convert("RGB")).astype(int)
    height, width = flat.shape[:2]
    (left, top), (right, bottom) = HOME_SECTION[0], HOME_SECTION[2]
    # Each hold is back where it was on the straight-on wall, in its own colour.
    for index, (x, y) in enumerate(HOME_HOLDS):
        fx, fy = (x - left) / (right - left), (y - top) / (bottom - top)
        px, py = int(fx * width), int(fy * height)
        offset = 8 * width // 1000  # beside the dark bolt in the hold's middle
        sample = flat[py, min(width - 1, px + offset)]
        expected = np.array(HOME_HOLD_COLOURS[index % len(HOME_HOLD_COLOURS)])
        assert np.abs(sample - expected).max() < 60, (index, sample, expected)


@pytest.mark.req("REQ-WALL-007")
def test_a_section_with_its_real_size_shows_the_scale(client: TestClient) -> None:
    wall_id = _home_wall(client)
    add_section(client, wall_id, HOME_SECTION, width="420", height="250")
    page = client.get(f"/walls/{wall_id}").text
    assert "420 × 250 cm" in page
    flat = client.get(f"/walls/{wall_id}/sections/{section_ids(page)[0]}/flat")
    image = Image.open(io.BytesIO(flat.content))
    assert image.width / image.height == pytest.approx(420 / 250, rel=0.02)


@pytest.mark.req("REQ-WALL-007")
def test_detection_ignores_everything_outside_the_sections(client: TestClient) -> None:
    wall_id = _home_wall(client)
    # The brick pillars are red: without a section, red detection finds bricks.
    unsectioned = in_problem(_find_all(client, wall_id, colour="red"))
    assert unsectioned, "the brick should fool colour detection without a section"
    add_section(client, wall_id, HOME_SECTION)
    for colour in ("red", ""):
        found = in_problem(_find_all(client, wall_id, colour=colour))
        left, top = HOME_SECTION[0]
        right, bottom = HOME_SECTION[2]
        assert all(left < h.x < right and top < h.y < bottom for h in found), colour


@pytest.mark.req("REQ-WALL-007")
@pytest.mark.parametrize(
    "corners",
    [
        [(0.1, 0.1), (0.5, 0.5), (0.9, 0.9), (0.3, 0.3)],  # all on a line
        [(0.1, 0.1), (0.12, 0.1), (0.12, 0.12), (0.1, 0.12)],  # tiny
        [(0.1, 0.1), (0.9, 0.9), (0.9, 0.1), (0.5, 0.2)],  # one corner inside the others
    ],
)
def test_corners_that_dont_make_a_section_are_refused(
    client: TestClient, corners: list[tuple[float, float]]
) -> None:
    wall_id = _home_wall(client)
    response = client.post(f"/walls/{wall_id}/sections", data=section_form(corners))
    assert response.status_code == 400
    assert "four corners" in response.text
    assert section_ids(client.get(f"/walls/{wall_id}").text) == []


@pytest.mark.req("REQ-WALL-007")
def test_a_section_can_be_deleted(client: TestClient) -> None:
    wall_id = _home_wall(client)
    section_id = add_section(client, wall_id, HOME_SECTION)
    response = client.post(f"/walls/{wall_id}/sections/{section_id}/delete", follow_redirects=False)
    assert response.status_code == 303
    assert section_ids(client.get(f"/walls/{wall_id}").text) == []


@pytest.mark.req("REQ-WALL-007")
def test_another_user_cannot_see_or_change_a_section(
    client: TestClient, other_client: TestClient
) -> None:
    wall_id = _home_wall(client)
    section_id = add_section(client, wall_id, HOME_SECTION)
    sign_up(other_client, "ben@example.com")
    assert other_client.get(f"/walls/{wall_id}/sections/{section_id}/flat").status_code == 404
    form = section_form(HOME_SECTION)
    assert other_client.post(f"/walls/{wall_id}/sections", data=form).status_code == 404
    delete = other_client.post(f"/walls/{wall_id}/sections/{section_id}/delete")
    assert delete.status_code == 404
    assert section_ids(client.get(f"/walls/{wall_id}").text) == [section_id]


# --- REQ-WALL-008: detect every hold, whatever its colour --------------------------------------


@pytest.mark.req("REQ-WALL-008")
def test_a_problem_without_a_colour_offers_find_all_holds(client: TestClient) -> None:
    wall_id = _home_wall(client)
    problem_id = create_problem(client, wall_id, name="Circuit")
    page = client.get(f"/problems/{problem_id}").text
    assert "Find all holds" in page


@pytest.mark.req("REQ-WALL-008")
def test_outdoor_walls_keep_tagging_by_hand(client: TestClient) -> None:
    wall_id = _home_wall(client, kind="outdoor")
    problem_id = create_problem(client, wall_id, name="Arete")
    page = client.get(f"/problems/{problem_id}").text
    assert "Find all holds" not in page and "Detect holds" not in page


@pytest.mark.req("REQ-WALL-008")
def test_find_all_holds_finds_holds_of_every_colour(client: TestClient) -> None:
    wall_id = _home_wall(client)
    add_section(client, wall_id, HOME_SECTION)
    found = in_problem(_find_all(client, wall_id))
    hits = [point for point in HOME_HOLDS if any(near(h, point, 0.02) for h in found)]
    false = [h for h in found if not any(near(h, point, 0.02) for point in HOME_HOLDS)]
    assert len(hits) >= 0.9 * len(HOME_HOLDS), f"found {len(hits)} of {len(HOME_HOLDS)}"
    assert len(false) <= 2, false


@pytest.mark.req("REQ-WALL-008")
def test_holds_found_on_a_photo_taken_at_an_angle(client: TestClient) -> None:
    wall_id = _home_wall(client, warped=True)
    add_section(client, wall_id, WARPED_SECTION)
    found = in_problem(_find_all(client, wall_id))
    expected = [warp_point(point, WARPED_CORNERS) for point in HOME_HOLDS]
    hits = [point for point in expected if any(near(h, point, 0.02) for h in found)]
    assert len(hits) >= 0.85 * len(expected), f"found {len(hits)} of {len(expected)}"
