"""Evaluate hold detection against labelled wall photos (stages 2-3, ADR 006, ADR 009).

For each label in evaluation/labels/walls/ (files starting with "_" are skipped), runs the
detector on the photo under EVAL_DATA_DIR and reports holds found, missed and false
positives. Labels in evaluation/labels/walls/test/ are the held-back test set: they're only
read with --split test, to check a finished change, never while tuning.

"Corrections" is missed + false positives: the taps a user would need to fix the detection in
the hold editor. A label with colour "any" tests finding every hold; labels may give wall
sections, which limit detection to them as in the app.

Depth (ADR 011) is used when the model has been downloaded (scripts/download_models.py), as in
the app; --no-depth compares with colour only.

Usage:
    uv run python -m evaluation.hold_detection [--split dev|test] [--labels DIR] [--data DIR]
        [--no-depth]
"""

import argparse
import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from PIL import Image

from app.config import get_settings
from app.interfaces import HoldDetector
from app.main import default_depth_estimator
from app.schemas.wall import HoldColour
from app.vision.holds import PhotoHoldDetector
from app.vision.sections import order_corners
from evaluation.schema import WallPhotoLabel, load_wall_label

LABELS_DIR = Path(__file__).parent / "labels" / "walls"
SPLITS = {"dev": LABELS_DIR, "test": LABELS_DIR / "test"}
MATCH_DISTANCE = 0.03  # fraction of the photo, after which a candidate isn't that hold


@dataclass(frozen=True)
class PhotoResult:
    """Detection results for one labelled photo."""

    name: str  # the label file's name, since one photo can have a label per colour
    expected: int
    found: int
    matched: int

    @property
    def missed(self) -> int:
        """Labelled holds with no matching candidate."""
        return self.expected - self.matched

    @property
    def false_positives(self) -> int:
        """Candidates that match no labelled hold."""
        return self.found - self.matched

    @property
    def corrections(self) -> int:
        """Taps needed in the hold editor to fix the detection."""
        return self.missed + self.false_positives

    @property
    def recall(self) -> float:
        """Share of labelled holds found."""
        return self.matched / self.expected if self.expected else 1.0


def evaluate_photo(detector: HoldDetector, photo: Path, label: WallPhotoLabel) -> PhotoResult:
    """Run the detector on one photo and match candidates to labelled holds one-to-one.

    Args:
        detector: The detector under test.
        photo: The photo file.
        label: Its ground truth.

    Returns:
        The counts for this photo.
    """
    colour = None if label.colour == "any" else HoldColour(label.colour)
    with Image.open(photo) as image:
        width, height = image.size
    sections = [order_corners(corners, width, height) for corners in label.sections]
    candidates = detector.detect(photo, colour, sections)
    unmatched = [(c.x, c.y) for c in candidates]
    matched = 0
    for hold in label.holds:
        nearest = min(unmatched, key=lambda p: math.dist(p, (hold.x, hold.y)), default=None)
        if nearest is not None and math.dist(nearest, (hold.x, hold.y)) <= MATCH_DISTANCE:
            unmatched.remove(nearest)
            matched += 1
    return PhotoResult(photo.name, len(label.holds), len(candidates), matched)


def evaluate_all(detector: HoldDetector, labels_dir: Path, data_dir: Path) -> list[PhotoResult]:
    """Evaluate every real label in a folder.

    Args:
        detector: The detector under test.
        labels_dir: Folder of wall-photo label files.
        data_dir: EVAL_DATA_DIR, where the photos are.

    Returns:
        One result per label, in file-name order.
    """
    results = []
    for path in sorted(labels_dir.glob("*.json")):
        if path.name.startswith("_"):
            continue
        label = load_wall_label(path)
        result = evaluate_photo(detector, data_dir / label.photo_file, label)
        results.append(replace(result, name=path.stem))
    return results


def report(results: list[PhotoResult]) -> str:
    """Format results as a Markdown table with a total row.

    Args:
        results: Per-photo results.

    Returns:
        The table.
    """
    lines = [
        "| Label | Labelled | Found | Matched | Missed | False positives | Corrections |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r.name} | {r.expected} | {r.found} | {r.matched} | {r.missed} "
            f"| {r.false_positives} | {r.corrections} |"
        )
    expected = sum(r.expected for r in results)
    matched = sum(r.matched for r in results)
    recall = matched / expected if expected else 0.0
    corrections = sum(r.corrections for r in results)
    lines.append(
        f"| **Total** | {expected} | {sum(r.found for r in results)} | {matched} "
        f"| {expected - matched} | {sum(r.false_positives for r in results)} | {corrections} |"
    )
    lines.append(f"\nRecall {recall:.0%}; {corrections} corrections over {len(results)} photos.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the evaluation from the command line.

    Args:
        argv: Arguments (defaults to sys.argv).

    Returns:
        Exit code: 0 on success, 1 if there is nothing to evaluate.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--split",
        choices=sorted(SPLITS),
        default="dev",
        help="dev (default) for tuning; test for the held-back photos",
    )
    parser.add_argument("--labels", type=Path, default=None, help="overrides --split")
    parser.add_argument("--data", type=Path, default=None, help="defaults to EVAL_DATA_DIR")
    parser.add_argument("--no-depth", action="store_true", help="colour detection only")
    args = parser.parse_args(argv)
    settings = get_settings()
    data_dir = args.data or settings.eval_data_dir
    if data_dir is None:
        print("Set EVAL_DATA_DIR in .env or pass --data.", file=sys.stderr)
        return 1
    labels_dir = args.labels or SPLITS[args.split]
    depth = None if args.no_depth else default_depth_estimator(settings)
    results = evaluate_all(PhotoHoldDetector(depth=depth), labels_dir, data_dir)
    if not results:
        print(f"No wall-photo labels in {labels_dir}.", file=sys.stderr)
        return 1
    if args.labels is None and args.split == "test":
        print("Held-back test set: report these results, don't tune against them.\n")
    print(f"Depth: {'on' if depth else 'off'}.\n")
    print(report(results))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
