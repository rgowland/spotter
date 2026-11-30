"""Acceptance tests for stage 3 video requirements: upload, quality checks and registration."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app
from app.storage.media_fs import FileSystemMediaStore
from tests.conftest import make_settings, sign_up
from tests.images import HOME_HOLDS, HOME_SECTION, home_wall_photo
from tests.videos import make_video, photo_point_in_video, probe
from tests.walls_helpers import (
    add_section,
    attempt_page,
    create_problem,
    create_wall,
    edit,
    upload_attempt,
)


@pytest.fixture
def videos(tmp_path: Path) -> Path:
    folder = tmp_path / "videos"
    folder.mkdir()
    return folder


def _problem(client: TestClient, *, sections: bool = False, holds: bool = True) -> int:
    """A home wall with a problem on it; holds tagged at known places."""
    sign_up(client, "ana@example.com")
    wall_id = create_wall(client, name="Garage", kind="home", photo=home_wall_photo())
    if sections:
        add_section(client, wall_id, HOME_SECTION)
    problem_id = create_problem(client, wall_id, name="Circuit")
    if holds:
        for x, y in HOME_HOLDS[:4]:
            edit(client, problem_id, action="add", x=x, y=y)
    return problem_id


def _media(app: FastAPI) -> FileSystemMediaStore:
    return FileSystemMediaStore(app.state.settings.media_dir)


def _upload(client: TestClient, problem_id: int, path: Path) -> int:
    return upload_attempt(client, problem_id, path.read_bytes(), filename=path.name)


def _stored_video(app: FastAPI, client: TestClient, attempt_id: int, tmp_path: Path) -> Path:
    path = tmp_path / f"served-{attempt_id}.mp4"
    response = client.get(f"/attempts/{attempt_id}/video")
    assert response.status_code == 200
    path.write_bytes(response.content)
    return path


# --- REQ-VID-001: upload a video of an attempt (filming guidance instead of a camera frame) -


@pytest.mark.req("REQ-VID-001")
def test_an_iphone_hevc_mov_is_converted_to_a_browser_playable_mp4(
    app: FastAPI, client: TestClient, videos: Path, tmp_path: Path
) -> None:
    problem_id = _problem(client)
    attempt_id = _upload(client, problem_id, make_video(videos / "IMG_0001.mov", codec="libx265"))
    page = attempt_page(client, attempt_id)
    assert page.status == "ready", page.text
    response = client.get(f"/attempts/{attempt_id}/video")
    assert response.headers["content-type"] == "video/mp4"
    info = probe(_stored_video(app, client, attempt_id, tmp_path))
    streams = info["streams"]
    assert isinstance(streams, list)
    [video] = [s for s in streams if s["codec_type"] == "video"]
    assert video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
    assert video["r_frame_rate"] == "30/1"


@pytest.mark.req("REQ-VID-001")
def test_the_problem_page_lists_its_attempts(client: TestClient, videos: Path) -> None:
    problem_id = _problem(client)
    page = client.get(f"/problems/{problem_id}").text
    assert 'name="video"' in page and "/guide/filming" in page
    attempt_id = _upload(client, problem_id, make_video(videos / "a.mp4"))
    assert f"/attempts/{attempt_id}" in client.get(f"/problems/{problem_id}").text


@pytest.mark.req("REQ-VID-001")
def test_filming_guidance_explains_how_to_film(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    page = client.get("/guide/filming").text
    for advice in ("tripod", "whole problem", "light"):
        assert advice in page.lower()


@pytest.mark.req("REQ-VID-001")
def test_a_file_that_isnt_a_video_fails_with_a_reason(client: TestClient) -> None:
    problem_id = _problem(client)
    attempt_id = upload_attempt(client, problem_id, b"not a video at all", filename="notes.mp4")
    page = attempt_page(client, attempt_id)
    assert page.status == "failed"
    assert "couldn't read this video" in page.text


@pytest.mark.req("REQ-VID-001")
def test_a_video_that_is_too_long_fails_with_a_reason(tmp_path: Path, videos: Path) -> None:
    app = create_app(make_settings(tmp_path, video_max_seconds=2))
    with TestClient(app) as client:
        problem_id = _problem(client)
        attempt_id = _upload(client, problem_id, make_video(videos / "long.mp4", seconds=4))
        page = attempt_page(client, attempt_id)
        assert page.status == "failed"
        assert "longer than 2 seconds" in page.text


@pytest.mark.req("REQ-VID-001")
def test_the_video_can_be_streamed_in_parts_for_seeking(client: TestClient, videos: Path) -> None:
    problem_id = _problem(client)
    attempt_id = _upload(client, problem_id, make_video(videos / "a.mp4"))
    whole = client.get(f"/attempts/{attempt_id}/video")
    part = client.get(f"/attempts/{attempt_id}/video", headers={"Range": "bytes=100-199"})
    assert part.status_code == 206
    assert part.content == whole.content[100:200]
    assert part.headers["content-range"] == f"bytes 100-199/{len(whole.content)}"
    assert whole.headers["accept-ranges"] == "bytes"


@pytest.mark.req("REQ-VID-001")
def test_location_audio_and_device_details_are_removed(
    app: FastAPI, client: TestClient, videos: Path, tmp_path: Path
) -> None:
    problem_id = _problem(client)
    original = make_video(videos / "IMG_0002.mov", codec="libx265", location=True, audio=True)
    original_tags = str(probe(original)["format"])
    assert "+51.5033" in original_tags and "TestPhone" in original_tags
    attempt_id = _upload(client, problem_id, original)
    info = probe(_stored_video(app, client, attempt_id, tmp_path))
    assert "+51.5033" not in str(info) and "TestPhone" not in str(info)
    streams = info["streams"]
    assert isinstance(streams, list)
    assert [s["codec_type"] for s in streams] == ["video"]


@pytest.mark.req("REQ-VID-001")
def test_deleting_an_attempt_removes_its_video_and_frame(
    app: FastAPI, client: TestClient, videos: Path
) -> None:
    problem_id = _problem(client)
    attempt_id = _upload(client, problem_id, make_video(videos / "a.mp4"))
    media_before = set(_media(app).list_ids(1))
    response = client.post(f"/attempts/{attempt_id}/delete", follow_redirects=False)
    assert response.status_code == 303
    assert client.get(f"/attempts/{attempt_id}").status_code == 404
    removed = media_before - set(_media(app).list_ids(1))
    assert len(removed) == 2  # the converted video and the background frame
    assert f"/attempts/{attempt_id}" not in client.get(f"/problems/{problem_id}").text


@pytest.mark.req("REQ-VID-001")
def test_deleting_the_problem_removes_its_videos(
    app: FastAPI, client: TestClient, videos: Path
) -> None:
    problem_id = _problem(client)
    _upload(client, problem_id, make_video(videos / "a.mp4"))
    photo_only = 1
    client.post(f"/problems/{problem_id}/delete")
    assert len(list(_media(app).list_ids(1))) == photo_only


@pytest.mark.req("REQ-VID-001")
def test_another_user_cannot_see_upload_to_or_delete_attempts(
    client: TestClient, other_client: TestClient, videos: Path
) -> None:
    problem_id = _problem(client)
    video = make_video(videos / "a.mp4")
    attempt_id = _upload(client, problem_id, video)
    sign_up(other_client, "ben@example.com")
    for path in ("", "/video", "/frame", "/status"):
        assert other_client.get(f"/attempts/{attempt_id}{path}").status_code == 404, path
    assert other_client.post(f"/attempts/{attempt_id}/delete").status_code == 404
    upload = other_client.post(
        f"/problems/{problem_id}/attempts", files={"video": ("a.mp4", video.read_bytes())}
    )
    assert upload.status_code == 404
    assert attempt_page(client, attempt_id).status == "ready"


# --- REQ-VID-008: check video quality and say why it's too poor ------------------------------


@pytest.mark.req("REQ-VID-008")
def test_a_good_video_passes_the_quality_check(client: TestClient, videos: Path) -> None:
    attempt_id = _upload(client, _problem(client), make_video(videos / "good.mp4"))
    page = attempt_page(client, attempt_id)
    assert not any(page.issues.values()), page.issues
    assert "Good enough to analyse" in page.text


@pytest.mark.req("REQ-VID-008")
@pytest.mark.parametrize(
    ("options", "code", "reason"),
    [
        ({"brightness": 0.15}, "too_dark", "too dark"),
        ({"shake": 0.06}, "camera_moved", "camera moved"),
        ({"climber": False}, "no_climber", "couldn't find a climber"),
    ],
)
def test_a_poor_video_is_flagged_with_the_reason(
    client: TestClient, videos: Path, options: dict[str, object], code: str, reason: str
) -> None:
    attempt_id = _upload(client, _problem(client), make_video(videos / "poor.mp4", **options))  # type: ignore[arg-type]
    page = attempt_page(client, attempt_id)
    assert page.status == "ready"  # kept and playable
    assert page.issues.get(code) is True, page.issues
    assert reason in page.text.lower()
    assert "Too poor to analyse" in page.text


@pytest.mark.req("REQ-VID-008")
def test_a_climber_going_out_of_frame_is_a_warning(client: TestClient, videos: Path) -> None:
    video = make_video(videos / "edge.mp4", climber_x=0.02)
    page = attempt_page(client, _upload(client, _problem(client), video))
    assert page.issues.get("out_of_frame") is False, page.issues
    assert "out of frame" in page.text.lower()
    assert "Good enough to analyse" in page.text


# --- REQ-VID-009: map the problem's holds into the video -------------------------------------


@pytest.mark.req("REQ-VID-009")
def test_the_problems_holds_land_on_the_right_places_in_the_video(
    client: TestClient, videos: Path
) -> None:
    attempt_id = _upload(client, _problem(client), make_video(videos / "a.mp4"))
    page = attempt_page(client, attempt_id)
    assert page.registration == "features", page.text
    assert len(page.holds) == 4
    for position, point in zip(sorted(page.holds.items()), HOME_HOLDS[:4], strict=True):
        truth = photo_point_in_video(point)
        assert abs(position[1][0] - truth[0]) < 0.015 and abs(position[1][1] - truth[1]) < 0.015


@pytest.mark.req("REQ-VID-009")
def test_registration_uses_the_wall_sections(client: TestClient, videos: Path) -> None:
    attempt_id = _upload(client, _problem(client, sections=True), make_video(videos / "a.mp4"))
    page = attempt_page(client, attempt_id)
    assert page.registration == "features"
    for position, point in zip(sorted(page.holds.items()), HOME_HOLDS[:4], strict=True):
        truth = photo_point_in_video(point)
        assert abs(position[1][0] - truth[0]) < 0.015 and abs(position[1][1] - truth[1]) < 0.015


@pytest.mark.req("REQ-VID-009")
def test_when_matching_fails_the_user_taps_the_section_corners(
    client: TestClient, videos: Path
) -> None:
    problem_id = _problem(client, sections=True)
    attempt_id = _upload(client, problem_id, make_video(videos / "plain.mp4", plain_wall=True))
    page = attempt_page(client, attempt_id)
    assert page.registration == "none"
    assert "tap the four corners" in page.text.lower()
    assert client.get(f"/attempts/{attempt_id}/frame").headers["content-type"] == "image/jpeg"
    section_id = int(page.text.split('data-manual-section="')[1].split('"')[0])
    corners = [photo_point_in_video(corner) for corner in HOME_SECTION]
    form = {
        f"{axis}{i}": str(value)
        for i, c in enumerate(corners, 1)
        for axis, value in zip("xy", c, strict=True)
    }
    response = client.post(
        f"/attempts/{attempt_id}/sections/{section_id}/corners", data=form, follow_redirects=False
    )
    assert response.status_code == 303
    page = attempt_page(client, attempt_id)
    assert page.registration == "manual"
    for position, point in zip(sorted(page.holds.items()), HOME_HOLDS[:4], strict=True):
        truth = photo_point_in_video(point)
        assert abs(position[1][0] - truth[0]) < 0.01 and abs(position[1][1] - truth[1]) < 0.01
