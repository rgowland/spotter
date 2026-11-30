"""Contract tests: every AccountRepository implementation must behave the same way."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.db import create_db_engine, init_db
from app.exceptions import EmailAlreadyRegistered
from app.interfaces import AccountRepository
from app.models import BodyProfile, Profile
from app.storage.repository import SqlAccountRepository
from tests.conftest import make_settings


def _sql(tmp_path: Path) -> AccountRepository:
    engine = create_db_engine(make_settings(tmp_path, database_url="sqlite:///:memory:"))
    init_db(engine)
    return SqlAccountRepository(engine)


IMPLEMENTATIONS: dict[str, Callable[[Path], AccountRepository]] = {"sql": _sql}
LATER = datetime(2030, 1, 1, tzinfo=UTC)


@pytest.fixture(params=list(IMPLEMENTATIONS))
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> AccountRepository:
    return IMPLEMENTATIONS[request.param](tmp_path)


def _user(repo: AccountRepository, email: str = "ana@example.com") -> int:
    user = repo.add_user(email, "hash")
    assert user.id is not None
    return user.id


def test_added_user_can_be_found_by_email(repo: AccountRepository) -> None:
    owner = _user(repo)
    found = repo.get_user_by_email("ana@example.com")
    assert found is not None and found.id == owner


def test_duplicate_email_is_refused(repo: AccountRepository) -> None:
    _user(repo)
    with pytest.raises(EmailAlreadyRegistered):
        _user(repo)


def test_unknown_user_is_none(repo: AccountRepository) -> None:
    assert repo.get_user(123) is None


def test_password_hash_can_be_replaced(repo: AccountRepository) -> None:
    owner = _user(repo)
    repo.set_password_hash(owner, "new-hash")
    user = repo.get_user(owner)
    assert user is not None and user.password_hash == "new-hash"


def test_updating_unknown_user_is_harmless(repo: AccountRepository) -> None:
    repo.set_units(999, "imperial")


def test_profiles_are_kept_per_owner(repo: AccountRepository) -> None:
    ana, ben = _user(repo), _user(repo, "ben@example.com")
    repo.save_profile(Profile(owner_id=ana, wall_type="gym"))
    repo.save_profile(Profile(owner_id=ben, wall_type="outdoor"))
    profile = repo.get_profile(ana)
    assert profile is not None and profile.wall_type == "gym"


def test_saving_profile_twice_replaces_it(repo: AccountRepository) -> None:
    owner = _user(repo)
    repo.save_profile(Profile(owner_id=owner, wall_type="gym"))
    repo.save_profile(Profile(owner_id=owner, wall_type="home"))
    profile = repo.get_profile(owner)
    assert profile is not None and profile.wall_type == "home"


def test_body_is_kept_per_owner(repo: AccountRepository) -> None:
    ana, ben = _user(repo), _user(repo, "ben@example.com")
    repo.save_body(BodyProfile(owner_id=ana, height_cm=170))
    assert repo.get_body(ben) is None


def test_login_sessions_can_be_found_and_deleted(repo: AccountRepository) -> None:
    owner = _user(repo)
    repo.add_login_session(owner, "token-hash", LATER)
    found = repo.get_login_session("token-hash")
    repo.delete_login_session("token-hash")
    assert found is not None and repo.get_login_session("token-hash") is None


def test_delete_login_sessions_removes_only_that_owners(repo: AccountRepository) -> None:
    ana, ben = _user(repo), _user(repo, "ben@example.com")
    repo.add_login_session(ana, "a", LATER)
    repo.add_login_session(ben, "b", LATER)
    repo.delete_login_sessions(ana)
    assert (repo.get_login_session("a"), repo.get_login_session("b") is not None) == (None, True)


def test_delete_user_data_removes_everything_of_that_user(repo: AccountRepository) -> None:
    owner = _user(repo)
    repo.save_profile(Profile(owner_id=owner))
    repo.save_body(BodyProfile(owner_id=owner, height_cm=170))
    repo.add_login_session(owner, "t", LATER)
    repo.delete_user_data(owner)
    remaining = (
        repo.get_user(owner),
        repo.get_profile(owner),
        repo.get_body(owner),
        repo.get_login_session("t"),
    )
    assert remaining == (None, None, None, None)


def test_delete_user_data_leaves_other_users(repo: AccountRepository) -> None:
    ana, ben = _user(repo), _user(repo, "ben@example.com")
    repo.delete_user_data(ana)
    assert repo.get_user(ben) is not None
