"""Tests for app/schemas/account.py."""

import pytest
from pydantic import ValidationError

from app.schemas.account import Credentials, Equipment, ProfileData, normalise_email


def test_email_is_normalised() -> None:
    assert normalise_email("  Ana@Example.COM ") == "ana@example.com"


def test_credentials_normalise_email() -> None:
    assert Credentials(email="Ana@Example.com", password="long-enough").email == "ana@example.com"


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "a b@c.com", ""])
def test_invalid_email_is_rejected(email: str) -> None:
    with pytest.raises(ValidationError):
        Credentials(email=email, password="long-enough")


def test_short_password_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Credentials(email="ana@example.com", password="short")


def test_equipment_duplicates_are_removed() -> None:
    profile = ProfileData(equipment=[Equipment.RINGS, Equipment.RINGS])
    assert profile.equipment == [Equipment.RINGS]
