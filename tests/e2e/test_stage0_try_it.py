"""End-to-end checks of the stage 0 Try it scenarios (user manual) in a real browser."""

from playwright.sync_api import Page, expect


def test_home_page_opens_in_browser(page: Page, live_url: str) -> None:
    page.goto(live_url)
    expect(page.get_by_role("heading", name="Ready to climb?")).to_be_visible()


def test_health_endpoint_reports_app_and_database_up(page: Page, live_url: str) -> None:
    page.goto(f"{live_url}/health")
    expect(page.locator("body")).to_contain_text('"database":"ok"')
