"""End-to-end checks of the stage 1 Try it scenarios (user manual) in a real browser."""

from playwright.sync_api import Browser, Page, expect

PASSWORD = "correct-horse-battery"


def _sign_up(page: Page, base: str, email: str) -> None:
    page.goto(f"{base}/signup")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password", exact=False).first.fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()


def test_sign_up_log_out_and_log_back_in(page: Page, live_url: str) -> None:
    _sign_up(page, live_url, "ana@example.com")
    expect(page.get_by_role("heading", name="My account")).to_be_visible()
    page.get_by_role("button", name="Log out").click()
    page.get_by_role("link", name="Log in").first.click()
    page.get_by_label("Email").fill("ana@example.com")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_text("logged in as ana@example.com")).to_be_visible()


def test_fill_in_profile_and_change_height(page: Page, live_url: str) -> None:
    _sign_up(page, live_url, "ana@example.com")
    page.get_by_role("radio", name="Home", exact=True).check()
    page.get_by_label("Rings").check()
    page.get_by_role("button", name="Save climbing details").click()
    page.get_by_label("Body area").select_option("shoulder")
    page.get_by_role("button", name="Add injury").click()
    page.get_by_label("Height (cm)").fill("170")
    page.get_by_role("button", name="Save measurements").click()
    page.get_by_label("Height (cm)").fill("172")
    page.get_by_role("button", name="Save measurements").click()
    expect(page.get_by_text("172 cm")).to_be_visible()
    expect(page.get_by_label("Rings")).to_be_checked()
    expect(page.get_by_text("Shoulder (Left)")).to_be_visible()


def test_second_account_cannot_see_first(browser: Browser, live_url: str) -> None:
    first = browser.new_context().new_page()
    _sign_up(first, live_url, "ana@example.com")
    first.get_by_label("Height (cm)").fill("170")
    first.get_by_role("button", name="Save measurements").click()
    second = browser.new_context().new_page()
    _sign_up(second, live_url, "ben@example.com")
    expect(second.get_by_text("ana@example.com")).to_have_count(0)
    expect(second.get_by_text("170 cm")).to_have_count(0)


def test_delete_second_account(browser: Browser, live_url: str) -> None:
    page = browser.new_context().new_page()
    _sign_up(page, live_url, "ben@example.com")
    page.get_by_label("Type your email address to confirm").fill("ben@example.com")
    page.get_by_role("button", name="Delete my account").click()
    expect(page.get_by_text("have been deleted")).to_be_visible()
    page.goto(f"{live_url}/login")
    page.get_by_label("Email").fill("ben@example.com")
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_text("email or password is incorrect")).to_be_visible()
