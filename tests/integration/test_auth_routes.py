"""Integration tests for sign-up, log-in and account form edge cases."""

from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, sign_up


def test_signup_page_shows_form(client: TestClient) -> None:
    assert "Create your account" in client.get("/signup").text


def test_login_page_shows_form(client: TestClient) -> None:
    assert "Log in" in client.get("/login").text


def test_logged_in_user_is_sent_home_from_signup(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    assert client.get("/signup", follow_redirects=False).headers["location"] == "/"


def test_logged_in_user_is_sent_home_from_login(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    assert client.get("/login", follow_redirects=False).headers["location"] == "/"


def test_mismatched_passwords_are_refused(client: TestClient) -> None:
    response = client.post(
        "/signup",
        data={"email": "ana@example.com", "password": PASSWORD, "password_confirm": "other-one"},
    )
    assert response.status_code == 400 and "do not match" in response.text


def test_invalid_email_is_refused(client: TestClient) -> None:
    response = client.post(
        "/signup",
        data={"email": "not-an-email", "password": PASSWORD, "password_confirm": PASSWORD},
    )
    assert "valid email" in response.text


def test_short_password_is_refused(client: TestClient) -> None:
    response = client.post(
        "/signup",
        data={"email": "ana@example.com", "password": "short", "password_confirm": "short"},
    )
    assert response.status_code == 400


def test_refused_signup_keeps_the_email_typed(client: TestClient) -> None:
    response = client.post(
        "/signup", data={"email": "ana@example.com", "password": "short", "password_confirm": "x"}
    )
    assert 'value="ana@example.com"' in response.text


def test_session_cookie_is_http_only(client: TestClient) -> None:
    response = client.post(
        "/signup",
        data={"email": "ana@example.com", "password": PASSWORD, "password_confirm": PASSWORD},
        follow_redirects=False,
    )
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_home_page_greets_logged_in_user(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    assert "logged in as ana@example.com" in client.get("/").text


def test_home_page_confirms_deletion(client: TestClient) -> None:
    assert "have been deleted" in client.get("/?deleted=1").text


def test_non_numeric_measurement_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = client.post("/account/body", data={"units": "metric", "height_cm": "tall"})
    assert "numbers only" in response.text


def test_imperial_form_shows_saved_values(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/units", data={"units": "imperial"})
    client.post(
        "/account/body",
        data={
            "units": "imperial",
            "height_ft": "5",
            "height_in": "9",
            "weight_lb": "150",
            "arm_span_ft": "5",
            "arm_span_in": "11",
        },
    )
    page = client.get("/account").text
    assert 'name="arm_span_ft" type="number" step="1" value="5"' in page


def test_clearing_wall_type_is_allowed(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/profile", data={"wall_type": "gym"})
    client.post("/account/profile", data={})
    assert 'value="gym" checked' not in client.get("/account").text
