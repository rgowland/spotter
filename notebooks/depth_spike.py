"""Spike: can monocular depth (Depth Anything V2 Small) help find holds and see the climber's
distance from the wall? Exploration only; nothing here is used by the app.

Run (needs the optional `depth` dependency group: PyTorch and transformers):

    uv run --group depth python -m notebooks.depth_spike photos
    uv run --group depth python -m notebooks.depth_spike video \
        sessions/2026-12-29-gallery/climber-001-wall-06-1.mp4

Images and a report go to $EVAL_DATA_DIR/experiments/depth/ (outside the repo: video frames
show climbers). The model weights download once into the Hugging Face cache.

Photos. For each wall-photo label: the depth map, then "relief", how much each point is closer
to the camera than the wall around it (depth minus a smoothed copy). Reported per label:
- separation (AUC): the chance a labelled hold has more relief than a random wall point away
  from labelled holds. 0.5 = no help, 1.0 = holds always stand out. For a colour label, the
  other colours' holds count as wall, which pulls this down;
- depth blobs: raised areas (relief above a threshold), one candidate each, keeping hold-like
  shapes. Recall of all blobs (any colour, so their false positives aren't meaningful for a
  colour label), against "chance": as many random points in the same area; of blobs mostly in
  the label's colour (the app's HSV thresholds); of the app's colour detector; and of colour
  or depth-with-colour together.

Video. Depth of the background frame (the wall, climber removed) and of frames through the
attempt. Each frame's depth is fitted to the background's on the wall (depth models are only
relative, so scale and offset change per frame); the climber is where the frame differs from
the background. Reported per frame: how far the climber stands out from the wall behind them,
compared with the wall in a ring just around them, divided by the depth noise in that ring. A
ratio well above 1, steady from frame to frame, means hips-from-wall (I-06) might be
measurable; near 1 means it's lost in the noise.
"""

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from matplotlib.patches import Ellipse  # noqa: E402
from numpy.typing import NDArray  # noqa: E402
from scipy import ndimage  # noqa: E402
from scipy.stats import rankdata  # noqa: E402
from transformers import AutoImageProcessor, AutoModelForDepthEstimation  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.schemas.wall import HoldColour  # noqa: E402
from app.vision import quality, video  # noqa: E402
from app.vision.holds import PhotoHoldDetector  # noqa: E402
from app.vision.sections import order_corners  # noqa: E402
from evaluation.hold_detection import LABELS_DIR, MATCH_DISTANCE  # noqa: E402
from evaluation.schema import WallPhotoLabel, load_wall_label  # noqa: E402

MODEL = "depth-anything/Depth-Anything-V2-Small-hf"  # Apache-2.0; Base and Large are not
BACKGROUND_FRACTION = 0.06  # smoothing window for the wall, as a fraction of the longer side
HOLD_RADIUS = 0.012  # look this far around a labelled centre for its relief
THRESHOLD = 3.0  # raised: relief above this many robust standard deviations
MIN_AREA, MAX_AREA = 0.0002, 0.03  # blob area as a fraction of the photo (as the app's)
MAX_ELONGATION = 4.0  # longer side / shorter side of the box; volume edges are long and thin
MIN_FILL = 0.35  # blob area / its box area; diagonal edges fill little of their box
COLOUR_SHARE = 0.3  # share of a blob in the label's colour to count it as that colour
Point = tuple[float, float]


class DepthModel:
    """Depth Anything V2 on the GPU if there is one. Output: relative inverse depth, larger
    is nearer, at the input's size."""

    def __init__(self, name: str = MODEL, size: int = 518) -> None:
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.processor = AutoImageProcessor.from_pretrained(name)
        self.model = AutoModelForDepthEstimation.from_pretrained(name).to(self.device).eval()
        self.size = size

    @torch.inference_mode()
    def __call__(self, bgr: NDArray[Any]) -> NDArray[np.float32]:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        inputs = self.processor(
            images=rgb, return_tensors="pt", size={"height": self.size, "width": self.size}
        ).to(self.device)
        outputs = self.model(**inputs)
        [result] = self.processor.post_process_depth_estimation(
            outputs, target_sizes=[rgb.shape[:2]]
        )
        depth: NDArray[np.float32] = result["predicted_depth"].float().cpu().numpy()
        return depth


def relief(depth: NDArray[np.float32]) -> NDArray[np.float32]:
    """How much nearer each point is than the wall around it, in robust standard deviations."""
    height, width = depth.shape
    scale = 256 / max(height, width)
    small = cv2.resize(depth, (round(width * scale), round(height * scale)))
    window = max(3, round(BACKGROUND_FRACTION * 256) | 1)
    wall = ndimage.median_filter(small, size=window)
    wall = cv2.resize(wall, (width, height), interpolation=cv2.INTER_LINEAR)
    raised = depth - wall
    spread = 1.4826 * np.median(np.abs(raised - np.median(raised))) or 1.0
    result: NDArray[np.float32] = (raised / spread).astype(np.float32)
    return result


def _max_near(image: NDArray[Any], x: float, y: float, radius: float) -> float:
    height, width = image.shape
    r = max(1, round(radius * max(width, height)))
    cx, cy = round(x * width), round(y * height)
    patch = image[max(0, cy - r) : cy + r + 1, max(0, cx - r) : cx + r + 1]
    return float(patch.max()) if patch.size else 0.0


def _auc(positive: list[float], negative: list[float]) -> float:
    if not positive or not negative:
        return float("nan")
    combined = rankdata(positive + negative)
    rank_sum = combined[: len(positive)].sum()
    n_pos, n_neg = len(positive), len(negative)
    return float((rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def _blobs(
    score: NDArray[np.float32],
    inside: NDArray[np.bool_],
    threshold: float,
    colour_mask: NDArray[np.float32] | None,
) -> tuple[list[Point], list[float]]:
    """Hold-shaped raised areas: their centres and the share of each in the colour mask."""
    height, width = score.shape
    raised = ((score > threshold) & inside).astype(np.uint8)
    raised = cv2.morphologyEx(raised, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, centres = cv2.connectedComponentsWithStats(raised, connectivity=8)
    total = width * height
    keep = []
    for index in range(1, count):
        area = stats[index, cv2.CC_STAT_AREA]
        w, h = stats[index, cv2.CC_STAT_WIDTH], stats[index, cv2.CC_STAT_HEIGHT]
        if not MIN_AREA * total <= area <= MAX_AREA * total:
            continue
        if max(w, h) / max(1, min(w, h)) > MAX_ELONGATION or area / (w * h) < MIN_FILL:
            continue
        keep.append(index)
    points = [(centres[i][0] / width, centres[i][1] / height) for i in keep]
    if colour_mask is None or not keep:
        return points, [1.0] * len(points)
    shares = ndimage.mean(colour_mask, labels, index=keep)
    return points, [float(v) for v in np.atleast_1d(shares)]


def _chance(count: int, inside: NDArray[np.bool_], holds: list[Point], draws: int = 20) -> float:
    """Recall of `count` random points in the same area, averaged over draws."""
    ys, xs = np.nonzero(inside)
    if count == 0 or len(xs) == 0:
        return 0.0
    height, width = inside.shape
    rng = np.random.default_rng(1)
    total = 0
    for _ in range(draws):
        pick = rng.integers(0, len(xs), count)
        points = [(xs[i] / width, ys[i] / height) for i in pick]
        total += len(_matched(points, holds))
    return total / (draws * len(holds))


def _matched(found: list[Point], holds: list[Point]) -> set[int]:
    """Indices of holds matched one-to-one by a found point, as in hold_detection."""
    unused = list(found)
    hits = set()
    for index, hold in enumerate(holds):
        nearest = min(unused, key=lambda p: math.dist(p, hold), default=None)
        if nearest is not None and math.dist(nearest, hold) <= MATCH_DISTANCE:
            unused.remove(nearest)
            hits.add(index)
    return hits


def _section_mask(label: WallPhotoLabel, width: int, height: int) -> NDArray[np.bool_]:
    if not label.sections:
        return np.ones((height, width), dtype=bool)
    mask = np.zeros((height, width), dtype=np.uint8)
    for corners in label.sections:
        ordered = order_corners(corners, width, height)
        polygon = np.array([[x * width, y * height] for x, y in ordered], dtype=np.int32)
        cv2.fillPoly(mask, [polygon], 1)
    return mask.astype(bool)


@dataclass
class PhotoReport:
    label: str
    colour: str
    holds: int
    auc: float
    blobs: int
    depth_recall: float
    chance_recall: float
    depth_colour_found: int
    depth_colour_recall: float
    colour_found: int
    colour_recall: float
    either_recall: float


def photo_experiment(
    model: DepthModel, label_path: Path, data: Path, out: Path, threshold: float
) -> PhotoReport:
    label = load_wall_label(label_path)
    image = cv2.imread(str(data / label.photo_file), cv2.IMREAD_COLOR)
    if image is None:
        raise SystemExit(f"Can't read {label.photo_file}")
    height, width = image.shape[:2]
    depth = model(image)
    score = relief(depth)
    inside = _section_mask(label, width, height)
    holds = [(h.x, h.y) for h in label.holds]

    # Separation: relief at labelled holds against random wall points away from them
    on_holds = [_max_near(score, x, y, HOLD_RADIUS) for x, y in holds]
    rng = np.random.default_rng(0)
    off_holds: list[float] = []
    for _ in range(4000):
        x, y = rng.random(), rng.random()
        far = all(math.dist((x, y), h) > MATCH_DISTANCE for h in holds)
        if far and inside[min(height - 1, int(y * height)), min(width - 1, int(x * width))]:
            off_holds.append(_max_near(score, x, y, HOLD_RADIUS))
        if len(off_holds) >= 1000:
            break

    colour = None if label.colour == "any" else HoldColour(label.colour)
    detector = PhotoHoldDetector()
    mask = None
    if colour is not None:
        ranges = detector._table.get(colour, [])  # noqa: SLF001 - spike reuses the app's mask
        mask = (detector._mask(image, ranges) > 0).astype(np.float32)  # noqa: SLF001
    peaks, shares = _blobs(score, inside, threshold, mask)
    depth_hits = _matched(peaks, holds)
    coloured = [p for p, share in zip(peaks, shares, strict=True) if share >= COLOUR_SHARE]
    depth_colour_hits = _matched(coloured, holds)

    sections = [order_corners(c, width, height) for c in label.sections]
    colour_found = [(c.x, c.y) for c in detector.detect_in_image(image, colour, sections)]
    colour_hits = _matched(colour_found, holds)

    _save_photo_figure(
        out / f"{label_path.stem}.png", image, depth, score, holds, peaks, depth_hits, colour_hits
    )
    n = len(holds)
    return PhotoReport(
        label=label_path.stem,
        colour=label.colour,
        holds=n,
        auc=_auc(on_holds, off_holds),
        blobs=len(peaks),
        depth_recall=len(depth_hits) / n,
        chance_recall=_chance(len(peaks), inside, holds),
        depth_colour_found=len(coloured),
        depth_colour_recall=len(depth_colour_hits) / n,
        colour_found=len(colour_found),
        colour_recall=len(colour_hits) / n,
        either_recall=len(colour_hits | depth_colour_hits) / n,
    )


def _save_photo_figure(
    path: Path,
    image: NDArray[Any],
    depth: NDArray[np.float32],
    score: NDArray[np.float32],
    holds: list[Point],
    peaks: list[Point],
    depth_hits: set[int],
    colour_hits: set[int],
) -> None:
    height, width = image.shape[:2]
    figure, axes = plt.subplots(1, 3, figsize=(18, 6 * height / width + 1))
    axes[0].imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    axes[0].set_title("photo: label holds (green found by depth, red missed)")
    axes[1].imshow(depth, cmap="magma")
    axes[1].set_title("depth (brighter = nearer)")
    axes[2].imshow(np.clip(score, -2, 8), cmap="viridis")
    axes[2].set_title("relief: nearer than the wall around it (x = depth blob)")
    for index, (x, y) in enumerate(holds):
        edge = "lime" if index in depth_hits else "red"
        for axis in (axes[0], axes[2]):
            axis.add_patch(
                Ellipse(
                    (x * width, y * height),
                    2 * MATCH_DISTANCE * width,
                    2 * MATCH_DISTANCE * height,
                    fill=False,
                    color=edge,
                    linewidth=1.5,
                )
            )
        if index in colour_hits:
            axes[0].plot(x * width, y * height, "w+", markersize=8)
    if peaks:
        xs, ys = zip(*peaks, strict=True)
        axes[2].plot([x * width for x in xs], [y * height for y in ys], "rx", markersize=4)
    for axis in axes:
        axis.axis("off")
    figure.tight_layout()
    figure.savefig(path, dpi=110)
    plt.close(figure)


def run_photos(model: DepthModel, data: Path, out: Path, threshold: float) -> str:
    labels = sorted(p for p in LABELS_DIR.glob("*.json") if not p.name.startswith("_"))
    reports = [photo_experiment(model, path, data, out, threshold) for path in labels]
    lines = [
        f"Model {MODEL}, input {model.size} px, on {model.device}, threshold {threshold}.",
        "",
        "| Label | Holds | Separation (AUC) | Depth blobs | Recall: depth | Chance "
        "| Depth + colour found | Recall: depth + colour | Colour found | Recall: colour "
        "| Recall: either |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in reports:
        lines.append(
            f"| {r.label} | {r.holds} | {r.auc:.2f} | {r.blobs} | {r.depth_recall:.0%} "
            f"| {r.chance_recall:.0%} "
            f"| {r.depth_colour_found} | {r.depth_colour_recall:.0%} | {r.colour_found} "
            f"| {r.colour_recall:.0%} | {r.either_recall:.0%} |"
        )
    return "\n".join(lines)


def run_video(model: DepthModel, data: Path, video_file: str, out: Path, frames: int) -> str:
    path = data / video_file
    background = quality.background_frame(video.sample_frames(path, 30))
    wall_depth = model(background)
    soft_background = cv2.GaussianBlur(background, (7, 7), 0).astype(np.int16)
    rows: list[dict[str, float]] = []
    stem = Path(video_file).stem
    capture = cv2.VideoCapture(str(path))
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    capture.release()
    rng = np.random.default_rng(0)
    for index, frame in enumerate(video.sample_frames(path, frames)):
        climber = _climber_mask(frame, soft_background)
        if climber is None:
            continue
        depth = model(frame)
        wall = ~ndimage.binary_dilation(climber, iterations=15)
        ys, xs = np.nonzero(wall)
        pick = rng.integers(0, len(xs), min(len(xs), 50_000))
        a, b = np.polyfit(depth[ys[pick], xs[pick]], wall_depth[ys[pick], xs[pick]], 1)
        offset = a * depth + b - wall_depth
        # Compare with the wall just around the climber, so smooth errors across the frame cancel
        ring = ndimage.binary_dilation(climber, iterations=40) & wall
        around = float(np.median(offset[ring]))
        noise = 1.4826 * float(np.median(np.abs(offset[ring] - around))) or 1e-6
        rows_y = np.nonzero(climber.any(axis=1))[0]
        top, bottom = rows_y.min(), rows_y.max()
        middle = np.zeros_like(climber)
        middle[int(top + 0.4 * (bottom - top)) : int(top + 0.6 * (bottom - top)) + 1] = True
        hips = climber & middle
        rows.append(
            {
                "frame": index,
                "time_s": round(index / max(1, frames - 1) * _duration(path), 2),
                "climber_share": float(climber.mean()),
                "noise": noise,
                "climber_vs_noise": (float(np.median(offset[climber])) - around) / noise,
                "middle_vs_noise": (float(np.median(offset[hips])) - around) / noise
                if hips.any()
                else float("nan"),
            }
        )
        if index % max(1, frames // 6) == 0:
            _save_video_figure(out / f"{stem}-frame-{index:03d}.png", frame, offset, climber, noise)
    with (out / f"{stem}.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    ratios = np.array([r["climber_vs_noise"] for r in rows])
    middles = np.array([r["middle_vs_noise"] for r in rows])
    figure, axis = plt.subplots(figsize=(10, 4))
    axis.plot([r["time_s"] for r in rows], ratios, label="whole climber")
    axis.plot([r["time_s"] for r in rows], middles, label="middle band (rough hips)")
    axis.axhline(1, color="grey", linestyle="--", label="wall noise around the climber")
    axis.set_xlabel("time (s)")
    axis.set_ylabel("nearer than the wall / wall noise")
    axis.legend()
    figure.tight_layout()
    figure.savefig(out / f"{stem}-timeline.png", dpi=110)
    plt.close(figure)
    steadiness = float(np.median(np.abs(np.diff(ratios)))) if len(ratios) > 1 else float("nan")
    return (
        f"{video_file} ({fps:.0f} fps): {len(rows)} of {frames} sampled frames had a climber. "
        f"Climber nearer than the wall by a median {np.median(ratios):.1f} x wall noise "
        f"(range {ratios.min():.1f} to {ratios.max():.1f}); middle band "
        f"{np.nanmedian(middles):.1f} x. Median change between samples {steadiness:.1f} x."
    )


def _climber_mask(frame: NDArray[Any], soft_background: NDArray[np.int16]) -> Any:
    """The largest region that differs from the background in any colour channel, holes filled;
    None if it's too small to be a person."""
    soft = cv2.GaussianBlur(frame, (7, 7), 0).astype(np.int16)
    moved = np.abs(soft - soft_background).max(axis=2) > 25
    moved = ndimage.binary_closing(moved, iterations=6)
    moved = ndimage.binary_opening(moved, iterations=2)
    labels, count = ndimage.label(moved)
    if count == 0:
        return None
    sizes = ndimage.sum(moved, labels, range(1, count + 1))
    climber = ndimage.binary_fill_holes(labels == (int(np.argmax(sizes)) + 1))
    return climber if climber.mean() >= 0.005 else None


def _duration(path: Path) -> float:
    capture = cv2.VideoCapture(str(path))
    try:
        count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    finally:
        capture.release()
    return float(count / fps)


def _save_video_figure(
    path: Path,
    frame: NDArray[Any],
    offset: NDArray[np.float32],
    climber: NDArray[np.bool_],
    noise: float,
) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 6))
    axes[0].imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    axes[0].contour(climber, levels=[0.5], colors="lime", linewidths=1)
    axes[0].set_title("frame, climber outline")
    shown = axes[1].imshow(offset / noise, cmap="coolwarm", vmin=-10, vmax=10)
    axes[1].set_title("nearer than the wall / wall noise")
    figure.colorbar(shown, ax=axes[1], fraction=0.04)
    for axis in axes:
        axis.axis("off")
    figure.tight_layout()
    figure.savefig(path, dpi=100)
    plt.close(figure)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="depth_spike", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    photos = commands.add_parser("photos", help="hold relief on every wall-photo label")
    photos.add_argument("--size", type=int, default=518, help="model input size (multiple of 14)")
    photos.add_argument("--threshold", type=float, default=THRESHOLD)
    clip = commands.add_parser("video", help="climber's distance from the wall through a video")
    clip.add_argument("video_file", help="path inside EVAL_DATA_DIR")
    clip.add_argument("--frames", type=int, default=40)
    clip.add_argument("--size", type=int, default=518)
    args = parser.parse_args(argv)

    data = get_settings().eval_data_dir
    if data is None:
        print("Set EVAL_DATA_DIR in .env.", file=sys.stderr)
        return 1
    out = data / "experiments" / "depth"
    out.mkdir(parents=True, exist_ok=True)
    model = DepthModel(size=args.size)
    if args.command == "photos":
        text = run_photos(model, data, out, args.threshold)
        name = f"photos-{args.size}-t{args.threshold:g}.md"
    else:
        text = run_video(model, data, args.video_file, out, args.frames)
        name = f"video-{Path(args.video_file).stem}.md"
    (out / name).write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\nImages and report in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
