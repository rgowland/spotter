"""End-to-end checks of the stage 3 Try it scenarios (user manual) in a real browser."""

import re
from pathlib import Path

from playwright.sync_api import Locator, Page, expect

from tests.images import HOME_HOLDS, HOME_SECTION, WARPED_CORNERS, home_wall_photo, warp_point
from tests.videos import make_video, photo_point_in_video

PASSWORD = "correct-horse-battery"


def _sign_up(page: Page, base: str) -> None:
    page.goto(f"{base}/signup")
    page.get_by_label("Email").fill("ana@example.com")
    page.get_by_label("Password", exact=False).first.fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()


def _upload_home_wall(page: Page, tmp_path: Path, *, warped: bool = False) -> None:
    photo = tmp_path / "garage.jpg"
    photo.write_bytes(home_wall_photo(warped=warped))
    page.get_by_role("link", name="Walls", exact=True).click()
    page.get_by_label("Name").fill("Garage")
    page.get_by_role("radio", name="Home").check()
    page.get_by_label("Photo").set_input_files(photo)
    page.get_by_role("button", name="Upload").click()
    expect(page.get_by_role("heading", name="Garage")).to_be_visible()


def _tap(svg: Locator, x: float, y: float) -> None:
    box = svg.bounding_box()
    assert box is not None
    svg.click(position={"x": x * box["width"], "y": y * box["height"]})


def _mark_section(page: Page, corners: list[tuple[float, float]]) -> None:
    page.get_by_role("radio", name="Mark a wall section").check()
    svg = page.locator("svg.section-tool")
    for x, y in corners:
        _tap(svg, x, y)
    expect(page.get_by_text("Four corners marked")).to_be_visible()
    page.get_by_role("button", name="Add section").click()
    expect(page.locator("li[data-section-id]")).to_have_count(1)


def _home_problem(page: Page, tmp_path: Path) -> None:
    _upload_home_wall(page, tmp_path)
    _mark_section(page, HOME_SECTION)
    page.get_by_label("New problem").fill("Circuit")
    page.get_by_role("button", name="Create problem").click()
    page.get_by_role("button", name="Find all holds").click()
    expect(page.locator('svg.hold-editor g[data-role="hold"]')).to_have_count(len(HOME_HOLDS))


def _upload_video(page: Page, path: Path) -> None:
    page.get_by_label("Attempt video").set_input_files(path)
    page.get_by_role("button", name="Upload video").click()
    expect(page.locator('[data-status="ready"]')).to_be_attached(timeout=30_000)


def test_straighten_a_wall_photographed_at_an_angle(
    page: Page, live_url: str, tmp_path: Path
) -> None:
    _sign_up(page, live_url)
    _upload_home_wall(page, tmp_path, warped=True)
    _mark_section(page, [warp_point(corner, WARPED_CORNERS) for corner in HOME_SECTION])
    with page.expect_popup() as popup:
        page.get_by_role("link", name="View straightened").click()
    flat = popup.value
    flat.wait_for_load_state()
    size = flat.evaluate("[document.images[0].naturalWidth, document.images[0].naturalHeight]")
    assert size[0] > size[1]  # the wide wall comes out wide


def test_find_every_hold_on_a_home_wall(page: Page, live_url: str, tmp_path: Path) -> None:
    _sign_up(page, live_url)
    _home_problem(page, tmp_path)  # finds exactly the 16 holds: none on the brick or sky


def test_upload_an_iphone_video_and_see_the_holds_on_it(
    page: Page, live_url: str, tmp_path: Path
) -> None:
    _sign_up(page, live_url)
    _home_problem(page, tmp_path)
    _upload_video(page, make_video(tmp_path / "IMG_0001.mov", codec="libx265"))
    expect(page.get_by_text("Good enough to analyse")).to_be_visible()
    video = page.locator("video")
    expect(video).to_have_js_property("readyState", 4, timeout=10_000)
    duration = video.evaluate("v => v.duration")
    assert 2.5 < duration < 3.5
    holds = page.locator("g.video-hold")
    expect(holds).to_have_count(len(HOME_HOLDS))
    first = holds.first
    x, y = float(first.get_attribute("data-x") or 0), float(first.get_attribute("data-y") or 0)
    truths = [photo_point_in_video(point) for point in HOME_HOLDS]
    assert min(abs(x - tx) + abs(y - ty) for tx, ty in truths) < 0.02


def test_a_dark_video_says_why_it_cant_be_analysed(
    page: Page, live_url: str, tmp_path: Path
) -> None:
    _sign_up(page, live_url)
    _home_problem(page, tmp_path)
    _upload_video(page, make_video(tmp_path / "dark.mp4", brightness=0.15))
    expect(page.get_by_text("Too poor to analyse")).to_be_visible()
    expect(page.get_by_text(re.compile("too dark"))).to_be_visible()


def test_delete_a_video(page: Page, live_url: str, tmp_path: Path) -> None:
    _sign_up(page, live_url)
    _home_problem(page, tmp_path)
    _upload_video(page, make_video(tmp_path / "a.mp4"))
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete attempt").click()
    expect(page.get_by_text("No attempts yet")).to_be_visible()
