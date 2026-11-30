"""Edge cases of the attempt routes beyond the acceptance tests."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import Attempt
from app.storage.attempt_repository import SqlAttemptRepository
from app.storage.media_fs import FileSystemMediaStore
from tests.conftest import log_in, make_settings, sign_up
from tests.images import HOME_SECTION, home_wall_photo
from tests.videos import make_video
from tests.walls_helpers import (
    add_section,
    attempt_page,
    create_problem,
    create_wall,
    upload_attempt,
)


def _problem(client: TestClient, sections: bool = False) -> int:
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, kind="home", photo=home_wall_photo())
    if sections:
        add_section(client, wall_id, HOME_SECTION)
    return create_problem(client, wall_id, name="Circuit")


@pytest.fixture
def ready(client: TestClient, tmp_path: Path) -> int:
    problem_id = _problem(client)
    return upload_attempt(client, problem_id, make_video(tmp_path / "a.mp4").read_bytes())


@pytest.mark.parametrize(
    ("header", "code", "length"),
    [
        ("bytes=-50", 206, 50),
        ("bytes=10-", 206, None),
        ("bytes=10-5", 416, 0),
        ("lines=1-2", 416, 0),
    ],
)
def test_range_requests(
    client: TestClient, ready: int, header: str, code: int, length: int | None
) -> None:
    whole = client.get(f"/attempts/{ready}/video").content
    response = client.get(f"/attempts/{ready}/video", headers={"Range": header})
    assert response.status_code == code
    if code == 206:
        expected = whole[-50:] if header == "bytes=-50" else whole[10:]
        assert response.content == expected
        assert length is None or len(response.content) == length


def test_a_range_past_the_end_is_refused(client: TestClient, ready: int) -> None:
    size = len(client.get(f"/attempts/{ready}/video").content)
    response = client.get(f"/attempts/{ready}/video", headers={"Range": f"bytes={size}-"})
    assert response.status_code == 416
    assert response.headers["content-range"] == f"bytes */{size}"


def test_the_status_partial_tells_htmx_to_reload_when_done(client: TestClient, ready: int) -> None:
    response = client.get(f"/attempts/{ready}/status")
    assert response.status_code == 200 and response.headers["hx-refresh"] == "true"
    assert 'data-status="ready"' in response.text


def test_an_upload_that_is_too_large_is_refused(tmp_path: Path) -> None:
    app = create_app(make_settings(tmp_path, video_upload_max_mb=1))
    with TestClient(app) as client:
        problem_id = _problem(client)
        response = client.post(
            f"/problems/{problem_id}/attempts", files={"video": ("big.mp4", b"\0" * 1_100_000)}
        )
        assert response.status_code == 400
        assert "up to 1 MB" in response.text


def test_bad_corners_on_the_frame_are_refused(client: TestClient, tmp_path: Path) -> None:
    problem_id = _problem(client, sections=True)
    video = make_video(tmp_path / "plain.mp4", plain_wall=True).read_bytes()
    attempt_id = upload_attempt(client, problem_id, video)
    section_id = int(
        attempt_page(client, attempt_id).text.split('data-manual-section="')[1].split('"')[0]
    )
    url = f"/attempts/{attempt_id}/sections/{section_id}/corners"
    assert client.post(url, data={"x1": "0.1"}).status_code == 400
    line = {f"{a}{i}": str(0.1 * i) for i in range(1, 5) for a in "xy"}
    assert client.post(url, data=line).status_code == 400
    corners = {
        "x1": "0.1",
        "y1": "0.1",
        "x2": "0.9",
        "y2": "0.1",
        "x3": "0.9",
        "y3": "0.9",
        "x4": "0.1",
        "y4": "0.9",
    }
    assert (
        client.post(f"/attempts/{attempt_id}/sections/99999/corners", data=corners).status_code
        == 404
    )


def test_a_wall_without_sections_points_to_the_wall_page(
    client: TestClient, tmp_path: Path
) -> None:
    problem_id = _problem(client)
    video = make_video(tmp_path / "plain.mp4", plain_wall=True).read_bytes()
    page = attempt_page(client, upload_attempt(client, problem_id, video))
    assert page.registration == "none" and "Mark the wall's sections" in page.text


def test_a_failed_attempt_has_no_video_or_frame(client: TestClient) -> None:
    problem_id = _problem(client)
    attempt_id = upload_attempt(client, problem_id, b"junk", filename="x.mov")
    assert client.get(f"/attempts/{attempt_id}/video").status_code == 404
    assert client.get(f"/attempts/{attempt_id}/frame").status_code == 404


def test_attempts_left_processing_are_failed_at_startup(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    with TestClient(create_app(settings)) as client:
        problem_id = _problem(client)
    app = create_app(settings)  # first start: create the stuck attempt directly
    SqlAttemptRepository(app.state.engine).add_attempt(Attempt(owner_id=1, problem_id=problem_id))
    with TestClient(create_app(settings)) as client:  # restart
        log_in(client, "ana@example.com")
        page = attempt_page(client, 1)
        assert page.status == "failed" and "upload it again" in page.text


def test_deleting_a_wall_removes_its_attempt_videos(
    app: FastAPI, client: TestClient, ready: int
) -> None:
    media = FileSystemMediaStore(app.state.settings.media_dir)
    assert len(list(media.list_ids(1))) == 3  # photo, video, frame
    client.post("/walls/1/delete")
    assert list(media.list_ids(1)) == []
