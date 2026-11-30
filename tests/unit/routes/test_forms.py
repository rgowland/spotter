"""Tests for app/routes/forms.py."""

import pytest
from pydantic import ValidationError

from app.routes.forms import error_messages, optional_float
from app.schemas.account import Credentials


@pytest.mark.parametrize(
    ("raw", "expected"), [("", None), ("  ", None), (None, None), ("1.5", 1.5)]
)
def test_optional_float(raw: str | None, expected: float | None) -> None:
    assert optional_float(raw) == expected


def test_optional_float_rejects_text() -> None:
    with pytest.raises(ValueError):
        optional_float("tall")


def test_validation_messages_drop_prefix() -> None:
    with pytest.raises(ValidationError) as caught:
        Credentials(email="bad", password="long-enough")
    assert error_messages(caught.value) == ["Enter a valid email address"]


def test_value_error_message() -> None:
    assert error_messages(ValueError("x")) == ["Please enter numbers only."]
