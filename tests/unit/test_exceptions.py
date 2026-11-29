"""Tests for app/exceptions.py."""

import pytest

from app.exceptions import SpotterError


def test_spotter_error_can_be_caught_as_exception() -> None:
    with pytest.raises(Exception, match="boom"):
        raise SpotterError("boom")
