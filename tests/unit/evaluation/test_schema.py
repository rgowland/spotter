"""Tests for evaluation/schema.py."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from evaluation.schema import VideoLabel, load_label

EXAMPLE = Path(__file__).parents[3] / "evaluation" / "labels" / "_example.json"


def example_data() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(EXAMPLE.read_text())
    return data


def test_example_label_is_valid() -> None:
    assert load_label(EXAMPLE).wall_type == "gym"


def test_label_without_consent_is_rejected() -> None:
    data = example_data()
    data["consent"]["consented"] = False
    with pytest.raises(ValidationError):
        VideoLabel.model_validate(data)


def test_absolute_video_path_is_rejected() -> None:
    data = example_data()
    data["video_file"] = "/home/someone/video.mp4"
    with pytest.raises(ValidationError):
        VideoLabel.model_validate(data)


def test_parent_directory_video_path_is_rejected() -> None:
    data = example_data()
    data["video_file"] = "../outside.mp4"
    with pytest.raises(ValidationError):
        VideoLabel.model_validate(data)


def test_span_ending_before_it_starts_is_rejected() -> None:
    data = example_data()
    data["faults"][0]["end_s"] = 0.1
    with pytest.raises(ValidationError):
        VideoLabel.model_validate(data)


def test_contact_on_unknown_hold_is_rejected() -> None:
    data = example_data()
    data["contacts"][0]["hold_id"] = "h99"
    with pytest.raises(ValidationError):
        VideoLabel.model_validate(data)


def test_unknown_fields_are_rejected() -> None:
    data = example_data()
    data["unexpected"] = True
    with pytest.raises(ValidationError):
        VideoLabel.model_validate(data)


def test_downloaded_video_with_owner_permission_is_accepted() -> None:
    data = example_data()
    data["consent"]["basis"] = "copyright_owner"
    data["consent"]["source_url"] = "https://www.youtube.com/shorts/da332Qv5HSM"
    assert VideoLabel.model_validate(data).consent.basis == "copyright_owner"


def test_downloaded_video_without_its_source_is_rejected() -> None:
    data = example_data()
    data["consent"]["basis"] = "copyright_owner"
    with pytest.raises(ValidationError, match="source_url"):
        VideoLabel.model_validate(data)
