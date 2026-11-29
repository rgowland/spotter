"""Tests for app/services/accounts.py."""

import io
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pwdlib import PasswordHash
from pydantic import ValidationError

from app.db import create_db_engine, init_db
from app.exceptions import AccountNotFound, EmailAlreadyRegistered, InvalidCredentials
from app.schemas.account import (
    BodyArea,
    BodyMeasurements,
    Credentials,
    Injury,
    InjuryStatus,
    ProfileData,
    Side,
    UnitSystem,
    WallType,
)
from app.services.accounts import AccountService, utc_now
from app.storage.media_fs import FileSystemMediaStore
from app.storage.repository import SqlAccountRepository
from tests.conftest import make_settings

PASSWORD = "correct-horse-battery"


class FakeClock:
    """A clock the test can move forward."""

    def __init__(self) -> None:
        self.now = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def media(tmp_path: Path) -> FileSystemMediaStore:
    return FileSystemMediaStore(tmp_path / "media")


@pytest.fixture
def service(tmp_path: Path, clock: FakeClock, media: FileSystemMediaStore) -> AccountService:
    engine = create_db_engine(make_settings(tmp_path, database_url="sqlite:///:memory:"))
    init_db(engine)
    return AccountService(
        SqlAccountRepository(engine), media, PasswordHash.recommended(), timedelta(days=14), clock
    )


def _new_user(service: AccountService, email: str = "ana@example.com") -> int:
    user = service.sign_up(Credentials(email=email, password=PASSWORD))
    assert user.id is not None
    return user.id


def test_utc_now_is_timezone_aware() -> None:
    assert utc_now().tzinfo is not None


def test_password_is_not_stored_in_plain_text(service: AccountService) -> None:
    user = service.sign_up(Credentials(email="ana@example.com", password=PASSWORD))
    assert PASSWORD not in user.password_hash


def test_sign_up_rejects_duplicate_email(service: AccountService) -> None:
    _new_user(service)
    with pytest.raises(EmailAlreadyRegistered):
        _new_user(service)


def test_authenticate_accepts_correct_password(service: AccountService) -> None:
    owner = _new_user(service)
    assert service.authenticate("Ana@Example.com ", PASSWORD).id == owner


def test_authenticate_rejects_unknown_email(service: AccountService) -> None:
    with pytest.raises(InvalidCredentials):
        service.authenticate("nobody@example.com", PASSWORD)


def test_authenticate_rejects_wrong_password(service: AccountService) -> None:
    _new_user(service)
    with pytest.raises(InvalidCredentials):
        service.authenticate("ana@example.com", "wrong-password")


def test_session_token_finds_its_user(service: AccountService) -> None:
    owner = _new_user(service)
    token = service.start_session(owner)
    user = service.user_for_session(token)
    assert user is not None and user.id == owner


def test_missing_token_finds_nobody(service: AccountService) -> None:
    assert service.user_for_session(None) is None


def test_unknown_token_finds_nobody(service: AccountService) -> None:
    assert service.user_for_session("not-a-real-token") is None


def test_expired_session_finds_nobody(service: AccountService, clock: FakeClock) -> None:
    token = service.start_session(_new_user(service))
    clock.now += timedelta(days=15)
    assert service.user_for_session(token) is None


def test_ended_session_finds_nobody(service: AccountService) -> None:
    token = service.start_session(_new_user(service))
    service.end_session(token)
    assert service.user_for_session(token) is None


def test_ending_no_session_is_harmless(service: AccountService) -> None:
    service.end_session(None)


def test_reset_password_allows_new_password(service: AccountService) -> None:
    _new_user(service)
    service.reset_password("ana@example.com", "a-brand-new-password")
    assert service.authenticate("ana@example.com", "a-brand-new-password").email == (
        "ana@example.com"
    )


def test_reset_password_logs_out_everywhere(service: AccountService) -> None:
    token = service.start_session(_new_user(service))
    service.reset_password("ana@example.com", "a-brand-new-password")
    assert service.user_for_session(token) is None


def test_reset_password_for_unknown_email_fails(service: AccountService) -> None:
    with pytest.raises(AccountNotFound):
        service.reset_password("nobody@example.com", "a-brand-new-password")


def test_reset_password_enforces_password_rules(service: AccountService) -> None:
    _new_user(service)
    with pytest.raises(ValidationError):
        service.reset_password("ana@example.com", "short")


def test_new_account_has_empty_profile(service: AccountService) -> None:
    assert service.get_profile(_new_user(service)) == ProfileData()


def test_profile_round_trips(service: AccountService) -> None:
    owner = _new_user(service)
    data = ProfileData(wall_type=WallType.GYM, equipment=["rings"])
    service.update_profile(owner, data)
    assert service.get_profile(owner).wall_type is WallType.GYM


def test_profile_of_unknown_owner_is_empty(service: AccountService) -> None:
    assert service.get_profile(999) == ProfileData()


def test_injuries_are_added_in_order(service: AccountService) -> None:
    owner = _new_user(service)
    for area in (BodyArea.KNEE, BodyArea.WRIST):
        service.add_injury(owner, Injury(area=area, side=Side.LEFT, status=InjuryStatus.PAST))
    assert [i.area for i in service.get_profile(owner).injuries] == [
        BodyArea.KNEE,
        BodyArea.WRIST,
    ]


def test_removing_injury_out_of_range_changes_nothing(service: AccountService) -> None:
    owner = _new_user(service)
    service.add_injury(
        owner, Injury(area=BodyArea.HIP, side=Side.RIGHT, status=InjuryStatus.CURRENT)
    )
    service.remove_injury(owner, 5)
    assert len(service.get_profile(owner).injuries) == 1


def test_body_is_none_until_entered(service: AccountService) -> None:
    assert service.get_body(_new_user(service)) is None


def test_body_round_trips(service: AccountService) -> None:
    owner = _new_user(service)
    service.update_body(owner, BodyMeasurements(height_cm=172, arm_span_cm=176))
    assert service.get_body(owner) == BodyMeasurements(height_cm=172, arm_span_cm=176)


def test_units_preference_is_saved(service: AccountService) -> None:
    owner = _new_user(service)
    service.set_units(owner, UnitSystem.IMPERIAL)
    assert service.authenticate("ana@example.com", PASSWORD).units == "imperial"


def test_delete_account_removes_media(service: AccountService, media: FileSystemMediaStore) -> None:
    owner = _new_user(service)
    media.save(owner, io.BytesIO(b"x"), ".jpg")
    service.delete_account(owner)
    assert list(media.list_ids(owner)) == []


def test_delete_account_removes_login(service: AccountService) -> None:
    owner = _new_user(service)
    service.delete_account(owner)
    with pytest.raises(InvalidCredentials):
        service.authenticate("ana@example.com", PASSWORD)
