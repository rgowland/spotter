"""Tests for evaluation/hold_detection.py, using the synthetic wall."""

import json
from pathlib import Path

import pytest

from app.config import get_settings
from app.vision.holds import PhotoHoldDetector
from evaluation import hold_detection
from evaluation.hold_detection import evaluate_all, main, report
from evaluation.schema import load_wall_label
from tests.depth_helpers import BumpDepth
from tests.images import HOME_HOLDS, HOME_SECTION, RED_HOLDS, home_wall_photo, wall_photo


@pytest.fixture
def dirs(tmp_path: Path) -> tuple[Path, Path]:
    labels, data = tmp_path / "labels", tmp_path / "data"
    labels.mkdir()
    (data / "walls").mkdir(parents=True)
    (data / "walls" / "synthetic.jpg").write_bytes(wall_photo())
    holds = [{"id": f"h{i}", "x": x, "y": y} for i, (x, y) in enumerate(RED_HOLDS)]
    holds.append({"id": "ghost", "x": 0.9, "y": 0.9})  # a hold detection can't find
    label = {
        "photo_file": "walls/synthetic.jpg",
        "wall_type": "gym",
        "colour": "red",
        "holds": holds,
    }
    (labels / "synthetic.json").write_text(json.dumps(label))
    (labels / "_example.json").write_text("not even json")  # skipped
    return labels, data


def test_example_label_is_valid() -> None:
    assert load_wall_label(Path("evaluation/labels/walls/_example.json")).colour == "red"


def test_results_count_matches_misses_and_corrections(dirs: tuple[Path, Path]) -> None:
    [result] = evaluate_all(PhotoHoldDetector(), *dirs)
    assert (result.matched, result.missed, result.false_positives) == (5, 1, 0)
    assert result.corrections == 1 and result.recall == pytest.approx(5 / 6)


def test_rows_are_named_by_label_file(dirs: tuple[Path, Path]) -> None:
    # One photo can have a label per colour, so rows show the label, not the photo
    text = report(evaluate_all(PhotoHoldDetector(), *dirs))
    assert "| synthetic | 6 |" in text and "synthetic.jpg" not in text


def test_report_has_a_total_row(dirs: tuple[Path, Path]) -> None:
    text = report(evaluate_all(PhotoHoldDetector(), *dirs))
    assert "| **Total** | 6 | 5 | 5 | 1 | 0 | 1 |" in text and "Recall 83%" in text


@pytest.fixture(autouse=True)
def depth_calls(monkeypatch: pytest.MonkeyPatch) -> list[BumpDepth]:
    """Replace the downloaded depth model with a fake, so tests don't depend on the machine."""
    made: list[BumpDepth] = []

    def fake(settings: object) -> BumpDepth:
        made.append(BumpDepth(RED_HOLDS))
        return made[-1]

    monkeypatch.setattr(hold_detection, "default_depth_estimator", fake)
    return made


def test_main_prints_the_report(
    dirs: tuple[Path, Path], capsys: pytest.CaptureFixture[str], depth_calls: list[BumpDepth]
) -> None:
    labels, data = dirs
    assert main(["--labels", str(labels), "--data", str(data)]) == 0
    out = capsys.readouterr().out
    assert "| synthetic |" in out and "Depth: on" in out
    assert depth_calls and depth_calls[0].calls == 1


def test_main_can_leave_depth_out(
    dirs: tuple[Path, Path], capsys: pytest.CaptureFixture[str], depth_calls: list[BumpDepth]
) -> None:
    labels, data = dirs
    assert main(["--labels", str(labels), "--data", str(data), "--no-depth"]) == 0
    assert "Depth: off" in capsys.readouterr().out and depth_calls == []


def test_main_without_labels_fails(tmp_path: Path) -> None:
    assert main(["--labels", str(tmp_path), "--data", str(tmp_path)]) == 1


def test_main_without_data_dir_fails(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PORT", "8127")
    monkeypatch.delenv("EVAL_DATA_DIR", raising=False)
    monkeypatch.chdir(tmp_path)  # no .env here
    get_settings.cache_clear()
    try:
        assert main(["--labels", str(tmp_path)]) == 1
    finally:
        get_settings.cache_clear()


def test_home_example_label_is_valid() -> None:
    label = load_wall_label(Path("evaluation/labels/walls/_example_home.json"))
    assert label.colour == "any" and len(label.sections) == 1


def test_every_hold_labels_with_sections_are_evaluated(tmp_path: Path) -> None:
    labels, data = tmp_path / "labels", tmp_path / "data"
    labels.mkdir()
    (data / "walls").mkdir(parents=True)
    (data / "walls" / "home.jpg").write_bytes(home_wall_photo())
    label = {
        "photo_file": "walls/home.jpg",
        "wall_type": "home",
        "colour": "any",
        "sections": [list(reversed(HOME_SECTION))],  # any corner order, as in the app
        "holds": [{"id": f"h{i}", "x": x, "y": y} for i, (x, y) in enumerate(HOME_HOLDS)],
    }
    (labels / "home.json").write_text(json.dumps(label))
    [result] = evaluate_all(PhotoHoldDetector(), labels, data)
    assert (result.matched, result.false_positives) == (len(HOME_HOLDS), 0)


def test_test_split_is_kept_apart_from_tuning_runs(
    dirs: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    labels, data = dirs
    held_back = labels / "test"
    held_back.mkdir()
    (held_back / "held-back.json").write_text((labels / "synthetic.json").read_text())
    monkeypatch.setattr(hold_detection, "SPLITS", {"dev": labels, "test": held_back})

    assert main(["--data", str(data)]) == 0
    dev = capsys.readouterr().out
    assert "over 1 photos" in dev and "Held-back" not in dev  # the test folder isn't read

    assert main(["--split", "test", "--data", str(data)]) == 0
    test = capsys.readouterr().out
    assert test.startswith("Held-back test set") and "over 1 photos" in test


def test_the_test_split_lives_inside_the_wall_labels() -> None:
    assert hold_detection.SPLITS["test"].parent == hold_detection.SPLITS["dev"]
