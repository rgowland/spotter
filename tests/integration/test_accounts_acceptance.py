"""Acceptance tests for stage 1 requirements: accounts, profile and body measurements."""

import io

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.models import BodyProfile, LoginSession, Profile, User
from app.services.accounts import AccountService
from tests.conftest import PASSWORD, log_in, sign_up


def _accounts(app: FastAPI) -> AccountService:
    service: AccountService = app.state.account_service
    return service


# --- REQ-ACC-001: create an account and set wall type, equipment and injury history ----------


@pytest.mark.req("REQ-ACC-001")
def test_sign_up_leads_to_profile_set_up(client: TestClient) -> None:
    response = client.post(
        "/signup",
        data={"email": "ana@example.com", "password": PASSWORD, "password_confirm": PASSWORD},
    )
    assert "Welcome to Spotter" in response.text


@pytest.mark.req("REQ-ACC-001")
def test_new_account_can_set_wall_type_and_equipment(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/profile", data={"wall_type": "home", "equipment": ["rings", "home_wall"]})
    page = client.get("/account").text
    assert 'value="home" checked' in page and 'value="rings" checked' in page


@pytest.mark.req("REQ-ACC-001")
def test_new_account_can_record_an_injury(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post(
        "/account/injuries",
        data={"area": "shoulder", "side": "left", "status": "recovering", "note": "rotator cuff"},
    )
    assert "Shoulder (Left), recovering: rotator cuff" in client.get("/account").text


@pytest.mark.req("REQ-ACC-001")
def test_duplicate_email_is_refused(client: TestClient, other_client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = other_client.post(
        "/signup",
        data={"email": "ANA@example.com", "password": PASSWORD, "password_confirm": PASSWORD},
    )
    assert "already exists" in response.text


# --- REQ-ACC-002: log in and out; each user sees and changes only their own data -----------


@pytest.mark.req("REQ-ACC-002")
def test_account_page_requires_login(client: TestClient) -> None:
    response = client.get("/account", follow_redirects=False)
    assert response.headers["location"] == "/login"


@pytest.mark.req("REQ-ACC-002")
def test_user_can_log_out_and_back_in(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/logout")
    assert client.get("/account", follow_redirects=False).status_code == 303
    log_in(client, "ana@example.com")
    assert client.get("/account").status_code == 200


@pytest.mark.req("REQ-ACC-002")
def test_wrong_password_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/logout")
    response = client.post("/login", data={"email": "ana@example.com", "password": "nope-nope"})
    assert "email or password is incorrect" in response.text


@pytest.mark.req("REQ-ACC-002")
def test_logged_out_session_cookie_no_longer_works(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    old_cookie = client.cookies["spotter_session"]
    client.post("/logout")
    client.cookies.set("spotter_session", old_cookie)
    assert client.get("/account", follow_redirects=False).status_code == 303


@pytest.mark.req("REQ-ACC-002")
def test_user_cannot_see_another_users_profile(
    client: TestClient, other_client: TestClient
) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/injuries", data={"area": "knee", "side": "right", "status": "current"})
    sign_up(other_client, "ben@example.com")
    page = other_client.get("/account").text
    assert "ana@example.com" not in page and "Knee (Right)" not in page


@pytest.mark.req("REQ-ACC-002")
def test_user_cannot_change_another_users_profile(
    app: FastAPI, client: TestClient, other_client: TestClient
) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/injuries", data={"area": "knee", "side": "right", "status": "current"})
    sign_up(other_client, "ben@example.com")
    other_client.post("/account/injuries/0/delete")
    ana = _accounts(app).authenticate("ana@example.com", PASSWORD)
    assert ana.id is not None
    assert len(_accounts(app).get_profile(ana.id).injuries) == 1


# --- REQ-ACC-003: edit profile details ------------------------------------------------------


@pytest.mark.req("REQ-ACC-003")
def test_profile_changes_are_saved(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/profile", data={"wall_type": "gym", "equipment": ["pull_up_bar"]})
    client.post("/account/profile", data={"wall_type": "outdoor", "equipment": ["exercise_mat"]})
    page = client.get("/account").text
    assert 'value="outdoor" checked' in page and 'value="pull_up_bar" checked' not in page


@pytest.mark.req("REQ-ACC-003")
def test_injury_can_be_removed(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/injuries", data={"area": "wrist", "side": "left", "status": "past"})
    client.post("/account/injuries/0/delete")
    assert "No injuries recorded." in client.get("/account").text


@pytest.mark.req("REQ-ACC-003")
def test_saving_equipment_keeps_injuries(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/injuries", data={"area": "elbow", "side": "both", "status": "current"})
    client.post("/account/profile", data={"wall_type": "gym"})
    assert "Elbow (Both)" in client.get("/account").text


# --- REQ-ACC-004: delete the account and all of its data ------------------------------------


@pytest.mark.req("REQ-ACC-004")
def test_deleted_account_can_no_longer_log_in(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/delete", data={"confirm_email": "ana@example.com"})
    response = client.post("/login", data={"email": "ana@example.com", "password": PASSWORD})
    assert "email or password is incorrect" in response.text


@pytest.mark.req("REQ-ACC-004")
def test_deleting_account_removes_all_its_records(app: FastAPI, client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/body", data={"units": "metric", "height_cm": "170"})
    client.post("/account/delete", data={"confirm_email": "ana@example.com"})
    with Session(app.state.engine) as session:
        remaining = [
            session.exec(select(table)).all()
            for table in (User, Profile, BodyProfile, LoginSession)
        ]
    assert remaining == [[], [], [], []]


@pytest.mark.req("REQ-ACC-004")
def test_deleting_account_removes_its_media(app: FastAPI, client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    ana = _accounts(app).authenticate("ana@example.com", PASSWORD)
    assert ana.id is not None
    store = _accounts(app)._media
    store.save(ana.id, io.BytesIO(b"video bytes"), ".mp4")
    client.post("/account/delete", data={"confirm_email": "ana@example.com"})
    assert list(store.list_ids(ana.id)) == []


@pytest.mark.req("REQ-ACC-004")
def test_deletion_needs_the_email_typed(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = client.post("/account/delete", data={"confirm_email": "wrong@example.com"})
    assert response.status_code == 400 and "type your email address" in response.text


@pytest.mark.req("REQ-ACC-004")
def test_deleting_one_account_leaves_others(client: TestClient, other_client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    sign_up(other_client, "ben@example.com")
    client.post("/account/delete", data={"confirm_email": "ana@example.com"})
    assert other_client.get("/account").status_code == 200


# --- REQ-BODY-001: height required; weight and arm span optional; metric or imperial ---------


@pytest.mark.req("REQ-BODY-001")
def test_height_is_required(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = client.post("/account/body", data={"units": "metric", "weight_kg": "60"})
    assert response.status_code == 400 and "Height is required" in response.text


@pytest.mark.req("REQ-BODY-001")
def test_height_alone_is_enough(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/body", data={"units": "metric", "height_cm": "168"})
    page = client.get("/account").text
    assert "168 cm" in page and "not given" in page


@pytest.mark.req("REQ-BODY-001")
def test_measurements_can_be_updated(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/body", data={"units": "metric", "height_cm": "168"})
    client.post(
        "/account/body",
        data={"units": "metric", "height_cm": "169", "weight_kg": "61", "arm_span_cm": "172"},
    )
    page = client.get("/account").text
    assert "169 cm" in page and "61 kg" in page and "172 cm" in page


@pytest.mark.req("REQ-BODY-001")
def test_imperial_entry_is_shown_in_imperial(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/units", data={"units": "imperial"})
    client.post(
        "/account/body",
        data={"units": "imperial", "height_ft": "5", "height_in": "9", "weight_lb": "150"},
    )
    page = client.get("/account").text
    assert "5 ft 9 in" in page and "150 lb" in page


@pytest.mark.req("REQ-BODY-001")
def test_imperial_entry_is_stored_metric(app: FastAPI, client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    client.post("/account/body", data={"units": "imperial", "height_ft": "6", "height_in": "0"})
    ana = _accounts(app).authenticate("ana@example.com", PASSWORD)
    assert ana.id is not None
    body = _accounts(app).get_body(ana.id)
    assert body is not None and round(body.height_cm, 1) == 182.9


@pytest.mark.req("REQ-BODY-001")
def test_implausible_height_is_refused(client: TestClient) -> None:
    sign_up(client, "ana@example.com")
    response = client.post("/account/body", data={"units": "metric", "height_cm": "30"})
    assert response.status_code == 400
