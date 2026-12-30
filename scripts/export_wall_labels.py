"""Export a problem tagged in the app as a wall-photo evaluation label (WallPhotoLabel).

Upload the evaluation photo as a wall, create a problem, tag its holds in the hold editor,
then export it. The problem is exported, not the wall: holds taken out in the editor stay on
the wall but leave the problem. A problem with no colour gives a label with colour "any", so
for a find-every-hold label tag every hold on the wall into one problem.

Tag the holds by hand rather than correcting "Find all holds": a label made from the
detector's own output favours the detector. The export notes how many holds came from it.

Usage:
    uv run python -m scripts.export_wall_labels --list
    uv run python -m scripts.export_wall_labels --problem 7 \\
        --photo-file sessions/2026-12-29-gallery/wall-02.jpg [--split dev|test] [--force]
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path, PurePosixPath

from PIL import Image
from sqlalchemy import Engine
from sqlmodel import Session, col, select

from app.config import get_settings
from app.db import create_db_engine
from app.models.wall import Hold, Problem, ProblemHold, Wall, WallSection
from app.schemas.wall import HoldColour
from evaluation.hold_detection import SPLITS
from evaluation.schema import HoldLabel, HoldRole, WallPhotoLabel, WallType

ASPECT_TOLERANCE = 0.01  # the app resizes photos; a bigger change means a different photo
ROLES = {"start": HoldRole.START, "top": HoldRole.TOP, "hold": HoldRole.INTERMEDIATE}


class ExportError(Exception):
    """The problem can't be exported as asked."""


def build_label(
    engine: Engine, problem_id: int, photo_file: str, colour: str | None = None
) -> tuple[WallPhotoLabel, int]:
    """Build a wall-photo label from a problem's holds and its wall's sections.

    Args:
        engine: The app's database engine.
        problem_id: The problem to export.
        photo_file: The photo's path inside EVAL_DATA_DIR.
        colour: The label's hold colour, or "any"; defaults to the problem's colour.

    Returns:
        The validated label, holds numbered top to bottom then left to right, and how many
        of its holds were kept from detection rather than tagged by hand.

    Raises:
        ExportError: If there's no such problem or it has no holds.
    """
    with Session(engine) as session:
        problem = session.get(Problem, problem_id)
        if problem is None:
            raise ExportError(f"No problem {problem_id}. Use --list to see them.")
        wall = session.get(Wall, problem.wall_id)
        assert wall is not None  # foreign key
        rows = session.exec(
            select(Hold, ProblemHold.role)
            .join(ProblemHold, col(ProblemHold.hold_id) == col(Hold.id))
            .where(ProblemHold.problem_id == problem_id)
        ).all()
        sections = session.exec(
            select(WallSection)
            .where(WallSection.wall_id == wall.id)
            .order_by(col(WallSection.position))
        ).all()
    if not rows:
        raise ExportError(f'Problem {problem_id} ("{problem.name}") has no holds.')
    ordered = sorted(rows, key=lambda row: (row[0].y, row[0].x))
    holds = [
        HoldLabel(id=f"h{n}", x=round(hold.x, 4), y=round(hold.y, 4), role=ROLES[role])
        for n, (hold, role) in enumerate(ordered, start=1)
    ]
    by_hand = sum(hold.user_added for hold, _ in rows)
    notes = (
        f'Exported from app problem {problem_id} ("{problem.name}") on {date.today()}: '
        f"{by_hand} of {len(rows)} holds tagged by hand, {len(rows) - by_hand} kept from detection."
    )
    label = WallPhotoLabel(
        photo_file=photo_file,
        wall_type=WallType(wall.kind),
        colour=colour or problem.colour or "any",
        sections=[[(x, y) for x, y in section.corners] for section in sections],
        holds=holds,
        notes=notes,
    )
    return label, len(rows) - by_hand


def check_photo(engine: Engine, problem_id: int, photo: Path) -> None:
    """Check the evaluation photo exists and has the shape of the photo in the app.

    Args:
        engine: The app's database engine.
        problem_id: The exported problem.
        photo: The photo's full path.

    Raises:
        ExportError: If the photo is missing or its shape doesn't match.
    """
    if not photo.is_file():
        raise ExportError(f"Photo not found: {photo}")
    with Session(engine) as session:
        problem = session.get(Problem, problem_id)
        wall = session.get(Wall, problem.wall_id) if problem else None
    if wall is None:
        raise ExportError(f"No problem {problem_id}. Use --list to see them.")
    with Image.open(photo) as image:
        width, height = image.size
    in_app = wall.photo_width / wall.photo_height
    if abs(width / height - in_app) > ASPECT_TOLERANCE * in_app:
        raise ExportError(
            f"{photo.name} is {width} x {height} but the app's photo is "
            f"{wall.photo_width} x {wall.photo_height}: is it the same photo, the right way up?"
        )


def default_output(label: WallPhotoLabel, split: str) -> Path:
    """Where a label goes by default: <session>-<photo name>-<colour>.json in the split's folder.

    Args:
        label: The label.
        split: "dev" or "test".

    Returns:
        The label file's path.
    """
    photo = PurePosixPath(label.photo_file)
    folder = photo.parent.name
    stem = f"{folder}-{photo.stem}" if folder else photo.stem
    return SPLITS[split] / f"{stem}-{label.colour}.json"


def colour_in_name(engine: Engine, problem_id: int) -> str | None:
    """The problem's name, if it's a hold colour (like "White"), when the problem has no colour.

    Args:
        engine: The app's database engine.
        problem_id: The problem.

    Returns:
        The name, or None if the problem has a colour or isn't named after one.
    """
    with Session(engine) as session:
        problem = session.get(Problem, problem_id)
    if problem is None or problem.colour or problem.name.strip().lower() not in set(HoldColour):
        return None
    return problem.name.strip()


def list_problems(engine: Engine) -> list[str]:
    """Describe every problem in the app, one line each, for choosing one to export.

    Args:
        engine: The app's database engine.

    Returns:
        One line per problem.
    """
    with Session(engine) as session:
        walls = {wall.id: wall for wall in session.exec(select(Wall)).all()}
        problems = session.exec(select(Problem).order_by(col(Problem.id))).all()
        rows = session.exec(select(ProblemHold.problem_id, Hold.user_added).join(Hold)).all()
    lines = []
    for problem in problems:
        flags = [added for problem_id, added in rows if problem_id == problem.id]
        wall = walls[problem.wall_id]
        lines.append(
            f'problem {problem.id}: "{problem.name}" ({problem.colour or "any"}) on wall '
            f'{wall.id} "{wall.name}" ({wall.kind}): {len(flags)} holds, {sum(flags)} by hand'
        )
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    """Export one problem as a label file, or list the problems.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).

    Returns:
        Process exit code: 0 on success, 1 on failure.
    """
    parser = argparse.ArgumentParser(prog="export_wall_labels", description=__doc__.splitlines()[0])
    parser.add_argument("--list", action="store_true", help="list the problems and stop")
    parser.add_argument("--problem", type=int, help="ID of the problem to export")
    parser.add_argument("--photo-file", help="the photo's path inside EVAL_DATA_DIR")
    parser.add_argument("--split", choices=sorted(SPLITS), default="dev")
    parser.add_argument("--out", type=Path, help="label file to write (default: by split)")
    parser.add_argument(
        "--colour",
        choices=["any", *HoldColour],
        help="the label's hold colour (default: the problem's colour, or any if it has none)",
    )
    parser.add_argument("--force", action="store_true", help="overwrite an existing label")
    args = parser.parse_args(argv)

    settings = get_settings()
    engine = create_db_engine(settings)
    if args.list:
        print("\n".join(list_problems(engine)) or "No problems in the app yet.")
        return 0
    if args.problem is None or not args.photo_file:
        parser.error("--problem and --photo-file are needed (or --list)")
    if settings.eval_data_dir is None:
        print("Set EVAL_DATA_DIR in .env to the evaluation data folder.", file=sys.stderr)
        return 1
    try:
        label, from_detector = build_label(engine, args.problem, args.photo_file, args.colour)
        check_photo(engine, args.problem, settings.eval_data_dir / args.photo_file)
    except (ExportError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    named = colour_in_name(engine, args.problem)
    if label.colour == "any" and named:
        print(
            f'Warning: the problem is called "{named}" but has no colour, so this label says '
            f"it lists every hold on the wall. If it's the {named.lower()} holds, add "
            f"--colour {named.lower()}.",
            file=sys.stderr,
        )
    out: Path = args.out or default_output(label, args.split)
    if out.exists() and not args.force:
        print(f"{out} exists; use --force to overwrite it.", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(label.model_dump_json(indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(label.holds)} holds to {out}.")
    if from_detector:
        print(
            f"Warning: {from_detector} holds were kept from detection, so this label may "
            "favour the detector. For hold-detection labels, tag every hold by hand.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
