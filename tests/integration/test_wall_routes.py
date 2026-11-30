"""Integration tests for wall and problem page edge cases."""

from fastapi.testclient import TestClient

from tests.conftest import sign_up
from tests.walls_helpers import create_problem, create_wall, in_problem


def test_walls_page_requires_login(client: TestClient) -> None:
    assert client.get("/walls", follow_redirects=False).headers["location"] == "/login"


def test_walls_page_lists_walls(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    assert "No walls yet" in client.get("/walls").text
    create_wall(client, name="Cave left")
    assert "Cave left" in client.get("/walls").text


def test_navigation_links_to_walls(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    assert 'href="/walls"' in client.get("/").text


def test_blank_wall_name_is_refused_and_kind_kept(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = client.post(
        "/walls",
        data={"name": "  ", "kind": "home"},
        files={"photo": ("w.jpg", b"x", "image/jpeg")},
    )
    assert response.status_code == 400 and 'value="home" required checked' in response.text


def test_scale_without_a_line_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    response = client.post(f"/walls/{wall_id}/scale", data={"length": "100"})
    assert response.status_code == 400 and "Tap two different points" in response.text


def test_non_numeric_scale_length_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    line = {"x1": "0.1", "y1": "0.1", "x2": "0.5", "y2": "0.5"}
    response = client.post(f"/walls/{wall_id}/scale", data={**line, "length": "long"})
    assert response.status_code == 400


def test_non_numeric_angle_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    assert client.post(f"/walls/{wall_id}/angle", data={"angle_deg": "steep"}).status_code == 400


def test_problem_needs_a_name(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    response = client.post(f"/walls/{wall_id}/problems", data={"name": "", "colour": "red"})
    assert response.status_code == 400


def test_problem_colour_must_be_known(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    response = client.post(f"/walls/{wall_id}/problems", data={"name": "P", "colour": "plaid"})
    assert response.status_code == 400


def test_wall_page_lists_problems_with_status(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    create_problem(client, wall_id, name="Crimpy", colour="red")
    page = client.get(f"/walls/{wall_id}").text
    assert "Crimpy" in page and "needs start and top" in page


def test_tap_outside_the_photo_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client))
    response = client.post(
        f"/problems/{problem_id}/holds", data={"action": "add", "x": "1.5", "y": "0.2"}
    )
    assert response.status_code == 400


def test_unknown_editor_action_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client))
    response = client.post(f"/problems/{problem_id}/holds", data={"action": "explode"})
    assert response.status_code == 400


def test_unknown_hold_is_not_found(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client))
    response = client.post(
        f"/problems/{problem_id}/holds", data={"action": "toggle", "hold_id": "999"}
    )
    assert response.status_code == 404


def test_detection_report_shows_corrections(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client), colour="red")
    editor = client.post(f"/problems/{problem_id}/detect").text
    assert "Detection found 5 holds; you made 0 corrections" in editor
    assert in_problem(editor)


def test_deleting_a_problem_returns_to_its_wall(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client)
    problem_id = create_problem(client, wall_id, name="Gone soon")
    response = client.post(f"/problems/{problem_id}/delete", follow_redirects=False)
    assert response.headers["location"] == f"/walls/{wall_id}"
    assert "Gone soon" not in client.get(f"/walls/{wall_id}").text


def test_editor_knows_where_to_send_taps(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    problem_id = create_problem(client, create_wall(client))
    assert (
        f'data-edit-url="/problems/{problem_id}/holds"'
        in client.get(f"/problems/{problem_id}").text
    )
