"""Tests for scripts/export_wall_labels.py (problem in the app -> wall-photo label)."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy import Engine
from sqlmodel import Session

from app.config import get_settings
from app.db import create_db_engine, init_db
from app.models.user import User
from app.models.wall import Hold, Problem, ProblemHold, Wall, WallSection
from evaluation.schema import HoldRole, load_wall_label
from scripts import export_wall_labels
from scripts.export_wall_labels import ExportError, build_label, default_output, main

PHOTO = "sessions/2026-12-29-gym/wall-02.jpg"


@pytest.fixture(autouse=True)
def settings_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    eval_dir = tmp_path / "eval"
    monkeypatch.setenv("PORT", "8127")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("EVAL_DATA_DIR", str(eval_dir))
    labels = tmp_path / "labels"
    monkeypatch.setattr(
        export_wall_labels, "SPLITS", {"dev": labels, "test": labels / "test"}, raising=True
    )
    get_settings.cache_clear()
    yield eval_dir
    get_settings.cache_clear()


@pytest.fixture
def engine() -> Engine:
    engine = create_db_engine(get_settings())
    init_db(engine)
    return engine


def add_problem(engine: Engine, colour: str | None = None) -> int:
    """A gym wall (1200 x 900 photo) with one section and a problem of three holds.

    The problem uses a start hold (tagged by hand), a top hold and an intermediate hold (both
    from detection); a fourth detected hold was taken out of the problem and stays on the wall.
    """
    with Session(engine) as session:
        user = User(email="ana@example.com", password_hash="x")
        session.add(user)
        session.flush()
        assert user.id is not None
        wall = Wall(
            owner_id=user.id,
            name="Gallery 2",
            kind="gym",
            photo_media_id="p.jpg",
            photo_width=1200,
            photo_height=900,
        )
        session.add(wall)
        session.flush()
        assert wall.id is not None
        corners = [[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]
        session.add(WallSection(owner_id=user.id, wall_id=wall.id, corners=corners))
        problem = Problem(owner_id=user.id, wall_id=wall.id, name="Green 3", colour=colour)
        session.add(problem)
        holds = [
            Hold(owner_id=user.id, wall_id=wall.id, x=0.3, y=0.8, user_added=True),
            Hold(owner_id=user.id, wall_id=wall.id, x=0.5, y=0.2),
            Hold(owner_id=user.id, wall_id=wall.id, x=0.4, y=0.5),
            Hold(owner_id=user.id, wall_id=wall.id, x=0.7, y=0.6),  # taken out: not exported
        ]
        session.add_all(holds)
        session.flush()
        assert problem.id is not None
        for hold, role in zip(holds[:3], ["start", "top", "hold"], strict=True):
            assert hold.id is not None
            session.add(ProblemHold(problem_id=problem.id, hold_id=hold.id, role=role))
        session.commit()
        return problem.id


def make_photo(eval_dir: Path, size: tuple[int, int] = (2400, 1800)) -> None:
    path = eval_dir / PHOTO
    path.parent.mkdir(parents=True)
    Image.new("RGB", size).save(path)


def test_label_has_the_problems_holds_ordered_top_to_bottom(engine: Engine) -> None:
    label, from_detector = build_label(engine, add_problem(engine), PHOTO)
    assert [(h.id, h.x, h.y, h.role) for h in label.holds] == [
        ("h1", 0.5, 0.2, HoldRole.TOP),
        ("h2", 0.4, 0.5, HoldRole.INTERMEDIATE),
        ("h3", 0.3, 0.8, HoldRole.START),
    ]
    assert from_detector == 2
    assert label.sections == [[(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]]
    assert label.wall_type == "gym"
    assert "1 of 3 holds tagged by hand" in label.notes


def test_colour_comes_from_the_problem(engine: Engine) -> None:
    label, _ = build_label(engine, add_problem(engine, colour="green"), PHOTO)
    assert label.colour == "green"


def test_problem_without_colour_gives_any(engine: Engine) -> None:
    label, _ = build_label(engine, add_problem(engine), PHOTO)
    assert label.colour == "any"


def test_unknown_problem_is_refused(engine: Engine) -> None:
    with pytest.raises(ExportError, match="No problem 99"):
        build_label(engine, 99, PHOTO)


def test_default_output_names_session_photo_and_colour(engine: Engine, tmp_path: Path) -> None:
    label, _ = build_label(engine, add_problem(engine), PHOTO)
    assert default_output(label, "dev") == tmp_path / "labels" / "2026-12-29-gym-wall-02-any.json"
    assert default_output(label, "test").parent == tmp_path / "labels" / "test"


def test_main_writes_a_valid_label(
    engine: Engine, settings_env: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    make_photo(settings_env)
    problem = str(add_problem(engine, colour="green"))
    assert main(["--problem", problem, "--photo-file", PHOTO, "--split", "test"]) == 0
    written = tmp_path / "labels" / "test" / "2026-12-29-gym-wall-02-green.json"
    assert load_wall_label(written).photo_file == PHOTO
    assert "2 holds were kept from detection" in capsys.readouterr().err


def test_main_refuses_to_overwrite_without_force(engine: Engine, settings_env: Path) -> None:
    make_photo(settings_env)
    args = ["--problem", str(add_problem(engine)), "--photo-file", PHOTO]
    assert main(args) == 0
    assert main(args) == 1
    assert main([*args, "--force"]) == 0


def test_main_refuses_a_photo_of_a_different_shape(
    engine: Engine, settings_env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    make_photo(settings_env, size=(1800, 2400))  # portrait; the app's photo is landscape
    assert main(["--problem", str(add_problem(engine)), "--photo-file", PHOTO]) == 1
    assert "is it the same photo" in capsys.readouterr().err


def test_main_refuses_a_missing_photo(engine: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--problem", str(add_problem(engine)), "--photo-file", PHOTO]) == 1
    assert "Photo not found" in capsys.readouterr().err


def test_main_refuses_a_path_outside_the_data_folder(
    engine: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--problem", str(add_problem(engine)), "--photo-file", "../x.jpg"]) == 1
    assert "relative path inside EVAL_DATA_DIR" in capsys.readouterr().err


def test_main_needs_eval_data_dir(
    engine: Engine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    unset = get_settings().model_copy(update={"eval_data_dir": None})
    monkeypatch.setattr(export_wall_labels, "get_settings", lambda: unset)
    assert main(["--problem", str(add_problem(engine)), "--photo-file", PHOTO]) == 1
    assert "Set EVAL_DATA_DIR" in capsys.readouterr().err


def test_list_describes_each_problem(engine: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    problem = add_problem(engine)
    assert main(["--list"]) == 0
    line = capsys.readouterr().out.strip()
    assert line.startswith(f'problem {problem}: "Green 3" (any) on wall')
    assert line.endswith("(gym): 3 holds, 1 by hand")


def test_written_file_is_plain_json(engine: Engine, settings_env: Path, tmp_path: Path) -> None:
    make_photo(settings_env)
    out = tmp_path / "out.json"
    main(["--problem", str(add_problem(engine)), "--photo-file", PHOTO, "--out", str(out)])
    assert len(json.loads(out.read_text())["holds"]) == 3


def test_colour_option_overrides_the_problems(engine: Engine) -> None:
    label, _ = build_label(engine, add_problem(engine), PHOTO, colour="white")
    assert label.colour == "white"


def test_colour_option_names_the_file(engine: Engine, settings_env: Path, tmp_path: Path) -> None:
    make_photo(settings_env)
    args = ["--problem", str(add_problem(engine)), "--photo-file", PHOTO, "--colour", "yellow"]
    assert main(args) == 0
    assert (tmp_path / "labels" / "2026-12-29-gym-wall-02-yellow.json").is_file()


def test_warns_when_a_problem_named_after_a_colour_has_none(
    engine: Engine, settings_env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    make_photo(settings_env)
    problem = add_problem(engine)
    with Session(engine) as session:
        row = session.get(Problem, problem)
        assert row is not None
        row.name = "White"
        session.add(row)
        session.commit()
    assert main(["--problem", str(problem), "--photo-file", PHOTO]) == 0
    assert "add --colour white" in capsys.readouterr().err
    assert main(["--problem", str(problem), "--photo-file", PHOTO, "--colour", "white"]) == 0
    assert "add --colour" not in capsys.readouterr().err
