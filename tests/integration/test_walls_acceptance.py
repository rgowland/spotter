"""Acceptance tests for stage 2 requirements: walls, holds, problems, scale and angle."""

import io

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import ExifTags, Image
from sqlmodel import Session, select

from app.models import Hold, Problem, Wall
from tests.conftest import sign_up
from tests.images import BLUE_HOLDS, RED_HOLDS, wall_photo
from tests.walls_helpers import create_problem, create_wall, edit, holds_on, in_problem, near


def _wall(app: FastAPI, wall_id: int) -> Wall:
    with Session(app.state.engine) as session:
        wall = session.get(Wall, wall_id)
        assert wall is not None
        return wall


def _detected_red_problem(client: TestClient) -> tuple[int, str]:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client), colour="red")
    response = client.post(f"/problems/{problem_id}/detect")
    assert response.status_code == 200
    return problem_id, response.text


# --- REQ-WALL-001: photograph a wall and detect holds of a chosen colour --------------------


@pytest.mark.req("REQ-WALL-001")
def test_uploaded_wall_photo_is_shown(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, name="Cave")
    page = client.get(f"/walls/{wall_id}").text
    assert "Cave" in page and f"/walls/{wall_id}/photo" in page
    photo = client.get(f"/walls/{wall_id}/photo")
    assert photo.status_code == 200 and photo.headers["content-type"] == "image/jpeg"


@pytest.mark.req("REQ-WALL-001")
def test_detection_finds_every_hold_of_the_chosen_colour(client: TestClient) -> None:
    _, editor = _detected_red_problem(client)
    found = in_problem(editor)
    assert all(any(near(hold, point) for hold in found) for point in RED_HOLDS)


@pytest.mark.req("REQ-WALL-001")
def test_detection_ignores_holds_of_other_colours(client: TestClient) -> None:
    _, editor = _detected_red_problem(client)
    found = in_problem(editor)
    assert len(found) == len(RED_HOLDS)
    assert not any(near(hold, point) for hold in found for point in BLUE_HOLDS)


@pytest.mark.req("REQ-WALL-001")
def test_detected_holds_have_outlines(client: TestClient) -> None:
    _, editor = _detected_red_problem(client)
    assert editor.count("<polygon") >= len(RED_HOLDS)


@pytest.mark.req("REQ-WALL-001")
def test_location_metadata_is_stripped_on_upload(client: TestClient) -> None:
    """F8.8: GPS, camera serial and other EXIF data never reach storage."""
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, photo=wall_photo(gps=True))
    stored = client.get(f"/walls/{wall_id}/photo").content
    exif = Image.open(io.BytesIO(stored)).getexif()
    assert len(exif) == 0 and not exif.get_ifd(ExifTags.IFD.GPSInfo)
    assert b"SN-12345" not in stored and b"TestPhone" not in stored


@pytest.mark.req("REQ-WALL-001")
def test_photo_is_turned_upright_before_metadata_is_dropped(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, photo=wall_photo(orientation=6, width=600, height=400))
    stored = Image.open(io.BytesIO(client.get(f"/walls/{wall_id}/photo").content))
    assert stored.size == (400, 600)


@pytest.mark.req("REQ-WALL-001")
def test_a_file_that_is_not_a_photo_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = client.post(
        "/walls",
        data={"name": "Cave", "kind": "gym"},
        files={"photo": ("notes.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 400 and "JPEG, PNG or WebP" in response.text


@pytest.mark.req("REQ-WALL-001")
def test_another_user_cannot_see_a_wall(client: TestClient, other_client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, name="Ana's secret spot")
    problem_id = create_problem(client, wall_id, colour="red")
    sign_up(other_client, "ben@example.com")
    assert other_client.get(f"/walls/{wall_id}").status_code == 404
    assert other_client.get(f"/walls/{wall_id}/photo").status_code == 404
    assert other_client.get(f"/problems/{problem_id}").status_code == 404
    assert other_client.post(f"/problems/{problem_id}/detect").status_code == 404
    assert "secret spot" not in other_client.get("/walls").text


# --- REQ-WALL-002: add or remove holds manually and mark start and top holds ----------------


@pytest.mark.req("REQ-WALL-002")
def test_a_wrongly_detected_hold_can_be_removed(client: TestClient) -> None:
    problem_id, editor = _detected_red_problem(client)
    victim = in_problem(editor)[0]
    editor = edit(client, problem_id, action="toggle", hold_id=victim.id)
    assert victim.id not in [hold.id for hold in in_problem(editor)]


@pytest.mark.req("REQ-WALL-002")
def test_a_missed_hold_can_be_added_by_tapping(client: TestClient) -> None:
    problem_id, _ = _detected_red_problem(client)
    editor = edit(client, problem_id, action="add", x=0.9, y=0.1)
    assert any(near(hold, (0.9, 0.1), 0.001) for hold in in_problem(editor))


@pytest.mark.req("REQ-WALL-002")
def test_start_and_top_holds_can_be_marked(client: TestClient) -> None:
    problem_id, editor = _detected_red_problem(client)
    assert "Mark at least one start hold and one top hold" in editor
    holds = sorted(in_problem(editor), key=lambda hold: hold.y)
    edit(client, problem_id, action="start", hold_id=holds[-1].id)
    editor = edit(client, problem_id, action="top", hold_id=holds[0].id)
    roles = {hold.id: hold.role for hold in holds_on(editor)}
    assert roles[holds[-1].id] == "start" and roles[holds[0].id] == "top"
    assert "Ready for analysis" in editor


@pytest.mark.req("REQ-WALL-002")
def test_marking_a_start_hold_again_unmarks_it(client: TestClient) -> None:
    problem_id, editor = _detected_red_problem(client)
    hold = in_problem(editor)[0]
    edit(client, problem_id, action="start", hold_id=hold.id)
    editor = edit(client, problem_id, action="start", hold_id=hold.id)
    assert {h.id: h.role for h in holds_on(editor)}[hold.id] == "hold"


@pytest.mark.req("REQ-WALL-002")
def test_corrections_after_detection_are_counted(client: TestClient, app: FastAPI) -> None:
    """ADR 006 success metric: holds found vs. user corrections."""
    problem_id, editor = _detected_red_problem(client)
    edit(client, problem_id, action="toggle", hold_id=in_problem(editor)[0].id)
    edit(client, problem_id, action="add", x=0.9, y=0.1)
    with Session(app.state.engine) as session:
        problem = session.get(Problem, problem_id)
        assert problem is not None
        assert (problem.detected_count, problem.corrections) == (len(RED_HOLDS), 2)


@pytest.mark.req("REQ-WALL-002")
def test_another_user_cannot_edit_holds(client: TestClient, other_client: TestClient) -> None:
    problem_id, editor = _detected_red_problem(client)
    sign_up(other_client, "ben@example.com")
    hold_id = in_problem(editor)[0].id
    response = other_client.post(
        f"/problems/{problem_id}/holds", data={"action": "toggle", "hold_id": str(hold_id)}
    )
    assert response.status_code == 404


# --- REQ-WALL-005: define a problem without colour detection, tagging holds by hand ---------


@pytest.mark.req("REQ-WALL-005")
def test_outdoor_problem_can_be_tagged_by_hand(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client, name="Boulder", kind="outdoor"))
    page = client.get(f"/problems/{problem_id}").text
    assert "Detect holds" not in page and not in_problem(page)
    for x, y in [(0.3, 0.8), (0.4, 0.5), (0.6, 0.2)]:
        editor = edit(client, problem_id, action="add", x=x, y=y)
    holds = sorted(in_problem(editor), key=lambda hold: hold.y)
    edit(client, problem_id, action="start", hold_id=holds[-1].id)
    editor = edit(client, problem_id, action="top", hold_id=holds[0].id)
    assert len(in_problem(editor)) == 3 and "Ready for analysis" in editor


@pytest.mark.req("REQ-WALL-005")
def test_hand_tagged_hold_removed_again_leaves_the_wall(client: TestClient, app: FastAPI) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client, kind="outdoor"))
    hold = in_problem(edit(client, problem_id, action="add", x=0.5, y=0.5))[0]
    edit(client, problem_id, action="toggle", hold_id=hold.id)
    with Session(app.state.engine) as session:
        assert session.get(Hold, hold.id) is None


# --- REQ-WALL-006: scale and wall angle, set and corrected by the user ----------------------


@pytest.mark.req("REQ-WALL-006")
def test_reference_line_sets_the_scale(client: TestClient, app: FastAPI) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    # A horizontal line across half of a 1200 px wide photo = 600 px, said to be 150 cm
    client.post(
        f"/walls/{wall_id}/scale",
        data={"x1": "0.25", "y1": "0.5", "x2": "0.75", "y2": "0.5", "length": "150"},
    )
    wall = _wall(app, wall_id)
    assert wall.px_per_m == pytest.approx(400.0, rel=1e-3)
    assert wall.scale_source == "reference_line"
    assert "1 m ≈ 400 px" in client.get(f"/walls/{wall_id}").text


@pytest.mark.req("REQ-WALL-006")
def test_reference_length_uses_the_users_units(client: TestClient, app: FastAPI) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/units", data={"units": "imperial"})
    wall_id = create_wall(client)
    client.post(
        f"/walls/{wall_id}/scale",
        data={"x1": "0.25", "y1": "0.5", "x2": "0.75", "y2": "0.5", "length": "39.37"},
    )
    assert _wall(app, wall_id).px_per_m == pytest.approx(600.0, rel=1e-3)


@pytest.mark.req("REQ-WALL-006")
def test_scale_can_be_corrected(client: TestClient, app: FastAPI) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    line = {"x1": "0.25", "y1": "0.5", "x2": "0.75", "y2": "0.5"}
    client.post(f"/walls/{wall_id}/scale", data={**line, "length": "150"})
    client.post(f"/walls/{wall_id}/scale", data={**line, "length": "100"})
    assert _wall(app, wall_id).px_per_m == pytest.approx(600.0, rel=1e-3)


@pytest.mark.req("REQ-WALL-006")
def test_zero_length_reference_line_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    response = client.post(
        f"/walls/{wall_id}/scale",
        data={"x1": "0.5", "y1": "0.5", "x2": "0.5", "y2": "0.5", "length": "100"},
    )
    assert response.status_code == 400 and "two different points" in response.text


@pytest.mark.req("REQ-WALL-006")
def test_wall_angle_can_be_set_and_corrected(client: TestClient, app: FastAPI) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    client.post(f"/walls/{wall_id}/angle", data={"angle_deg": "30"})
    client.post(f"/walls/{wall_id}/angle", data={"angle_deg": "-10"})
    wall = _wall(app, wall_id)
    assert (wall.angle_deg, wall.angle_source) == (-10.0, "user")
    assert "10° slab" in client.get(f"/walls/{wall_id}").text


@pytest.mark.req("REQ-WALL-006")
def test_impossible_wall_angle_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    response = client.post(f"/walls/{wall_id}/angle", data={"angle_deg": "120"})
    assert response.status_code == 400


# --- Deletion (REQ-ACC-004 extended to stage 2 data) ----------------------------------------


@pytest.mark.req("REQ-ACC-004")
def test_deleting_an_account_removes_walls_holds_problems_and_photos(
    client: TestClient, app: FastAPI
) -> None:
    _detected_red_problem(client)
    client.post("/account/delete", data={"confirm_email": "ana@example.com"})
    with Session(app.state.engine) as session:
        for table in (Wall, Hold, Problem):
            assert session.exec(select(table)).first() is None
    media_root = app.state.settings.media_dir
    assert not any(path.is_file() for path in media_root.rglob("*"))


def test_deleting_a_wall_removes_its_problems_and_photo(client: TestClient, app: FastAPI) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    create_problem(client, wall_id)
    client.post(f"/walls/{wall_id}/delete")
    assert client.get(f"/walls/{wall_id}").status_code == 404
    with Session(app.state.engine) as session:
        assert session.exec(select(Problem)).first() is None
    assert not any(path.is_file() for path in app.state.settings.media_dir.rglob("*"))
