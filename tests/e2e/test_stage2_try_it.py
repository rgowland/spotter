"""End-to-end checks of the stage 2 Try it scenarios (user manual) in a real browser."""

import contextlib
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator, Page, Route, expect

from tests.images import RED_HOLDS, wall_photo

PASSWORD = "correct-horse-battery"


def _sign_up(page: Page, base: str) -> None:
    page.goto(f"{base}/signup")
    page.get_by_label("Email").fill("ana@example.com")
    page.get_by_label("Password", exact=False).first.fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()


def _upload_wall(page: Page, tmp_path: Path, name: str, kind: str) -> None:
    photo = tmp_path / f"{name}.jpg"
    photo.write_bytes(wall_photo())
    page.get_by_role("link", name="Walls").click()
    page.get_by_label("Name").fill(name)
    page.get_by_role("radio", name=kind).check()
    page.get_by_label("Photo").set_input_files(photo)
    page.get_by_role("button", name="Upload").click()
    expect(page.get_by_role("heading", name=name)).to_be_visible()


def _tap(svg: Locator, x: float, y: float) -> None:
    box = svg.bounding_box()
    assert box is not None
    svg.click(position={"x": x * box["width"], "y": y * box["height"]})


def _role(page: Page, role: str) -> Locator:
    return page.locator(f'svg.hold-editor g[data-role="{role}"]')


def test_detect_fix_and_mark_a_gym_problem(page: Page, live_url: str, tmp_path: Path) -> None:
    _sign_up(page, live_url)
    _upload_wall(page, tmp_path, "Cave", "Gym")
    page.get_by_label("New problem").fill("Red one")
    page.get_by_label("Hold colour").select_option("red")
    page.get_by_role("button", name="Create problem").click()

    page.get_by_role("button", name="Detect holds").click()
    expect(_role(page, "hold")).to_have_count(len(RED_HOLDS))

    _role(page, "hold").first.locator("circle").click()  # remove a "wrong" hold
    expect(_role(page, "hold")).to_have_count(len(RED_HOLDS) - 1)
    _tap(page.locator("svg.hold-editor"), 0.9, 0.1)  # add a missed one
    expect(_role(page, "hold")).to_have_count(len(RED_HOLDS))

    page.get_by_label("Mark start holds").check()
    _role(page, "hold").last.locator("circle").click()
    expect(_role(page, "start")).to_have_count(1)
    page.get_by_label("Mark top holds").check()
    _role(page, "hold").first.locator("circle").click()
    expect(_role(page, "top")).to_have_count(1)
    expect(page.get_by_text("Ready for analysis")).to_be_visible()


def test_set_scale_and_angle(page: Page, live_url: str, tmp_path: Path) -> None:
    _sign_up(page, live_url)
    _upload_wall(page, tmp_path, "Cave", "Gym")
    svg = page.locator("svg.scale-tool")
    _tap(svg, 0.25, 0.5)
    expect(page.get_by_text("Now tap the other end.")).to_be_visible()
    _tap(svg, 0.75, 0.5)
    page.get_by_label("Its real length (cm)").fill("150")
    page.get_by_role("button", name="Set scale").click()
    expect(page.get_by_text("1 m ≈ 400 px")).to_be_visible()
    page.get_by_label("Degrees from vertical").fill("20")
    page.get_by_role("button", name="Set angle").click()
    expect(page.get_by_text("20° overhang")).to_be_visible()


def test_tag_an_outdoor_boulder_by_hand(page: Page, live_url: str, tmp_path: Path) -> None:
    _sign_up(page, live_url)
    _upload_wall(page, tmp_path, "Boulder", "Outdoor")
    page.get_by_label("New problem").fill("Arete")
    page.get_by_role("button", name="Create problem").click()
    expect(page.get_by_role("button", name="Detect holds")).to_have_count(0)
    svg = page.locator("svg.hold-editor")
    for count, (x, y) in enumerate([(0.3, 0.8), (0.4, 0.5), (0.6, 0.2)], start=1):
        _tap(svg, x, y)
        expect(_role(page, "hold")).to_have_count(count)


def test_clicking_upload_repeatedly_creates_one_wall(
    page: Page, live_url: str, tmp_path: Path
) -> None:
    _sign_up(page, live_url)
    photo = tmp_path / "wall.jpg"
    photo.write_bytes(wall_photo())
    page.get_by_role("link", name="Walls", exact=True).click()
    held: list[Route] = []  # uploads held back, as if a big phone photo were still arriving
    page.route("**/walls", lambda route: held.append(route))
    page.get_by_label("Name").fill("Garage")
    page.get_by_label("Photo").set_input_files(photo)
    page.get_by_role("button", name="Upload").evaluate(
        "b => [0, 150, 300].forEach(ms => setTimeout(() => b.click(), ms))"
    )
    page.wait_for_timeout(600)
    page.unroute("**/walls")
    for route in held:
        with contextlib.suppress(PlaywrightError):  # the browser gave up on earlier ones
            route.continue_()
    expect(page.get_by_role("heading", name="Garage")).to_be_visible()
    assert len(held) == 1, f"the form was sent {len(held)} times"
