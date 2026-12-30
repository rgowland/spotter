"""Monocular depth: the estimator, relief and raised blobs (ADR 011).

A DepthEstimator gives relative inverse depth: larger is nearer, in arbitrary units that change
from image to image. "Relief" removes the wall's own slope by subtracting a smoothed copy, so a
point scores high when it's nearer than the wall around it, in robust standard deviations.
Raised, hold-shaped blobs of relief are hold candidates of any colour.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import cv2
import numpy as np
import yaml
from numpy.typing import NDArray
from pydantic import BaseModel, Field
from scipy import ndimage

DEPTH_SETTINGS_PATH = Path(__file__).with_name("depth_finding.yaml")
MODEL_FILE = "depth-anything-v2-small.onnx"  # in Settings.weights_dir; scripts/download_models.py
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)  # ImageNet, as the model was trained
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
PATCH = 14  # the model's input sides must be multiples of its patch size


class DepthSettings(BaseModel):
    """Settings for depth relief and raised blobs (depth_finding.yaml)."""

    input_px: Annotated[int, Field(ge=PATCH * 10, le=PATCH * 200)]
    relief_px: Annotated[int, Field(ge=64, le=2048)]
    background_fraction: Annotated[float, Field(gt=0, le=0.5)]
    min_spread_fraction: Annotated[float, Field(gt=0, lt=1)]
    threshold: Annotated[float, Field(gt=0)]
    min_area_fraction: Annotated[float, Field(gt=0, lt=1)]
    max_area_fraction: Annotated[float, Field(gt=0, lt=1)]
    max_elongation: Annotated[float, Field(ge=1)]
    min_fill: Annotated[float, Field(ge=0, le=1)]
    merge_distance: Annotated[float, Field(ge=0, lt=0.5)]


def load_depth_settings(path: Path = DEPTH_SETTINGS_PATH) -> DepthSettings:
    """Load and validate the depth settings.

    Args:
        path: The YAML file.

    Returns:
        The settings.
    """
    return DepthSettings.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class OnnxDepthEstimator:
    """Depth Anything V2 Small run with ONNX Runtime on the CPU; the model loads on first use."""

    def __init__(self, model_path: Path, input_px: int | None = None) -> None:
        """Create the estimator.

        Args:
            model_path: The ONNX model file (scripts/download_models.py fetches it).
            input_px: The model's input size for the shorter side; from settings if omitted.
        """
        self._path = model_path
        self._input_px = input_px or load_depth_settings().input_px
        self._session: Any = None

    def estimate(self, image: NDArray[Any]) -> NDArray[np.float32]:
        """Estimate relative inverse depth for a BGR image.

        Args:
            image: BGR image.

        Returns:
            Relative inverse depth (larger is nearer) at the image's size.
        """
        if self._session is None:
            import onnxruntime  # imported late: only needed when there's a model

            self._session = onnxruntime.InferenceSession(
                str(self._path), providers=["CPUExecutionProvider"]
            )
        height, width = image.shape[:2]
        tensor = prepare(image, self._input_px)
        name = self._session.get_inputs()[0].name
        [output] = self._session.run(None, {name: tensor})
        return finish(output, width, height)


def prepare(image: NDArray[Any], input_px: int) -> NDArray[np.float32]:
    """Turn a BGR image into the model's input: shorter side about input_px, sides multiples of
    the patch size, RGB scaled to 0-1 and normalised, shape (1, 3, H, W).

    Args:
        image: BGR image.
        input_px: Target size of the shorter side.

    Returns:
        The input tensor.
    """
    height, width = image.shape[:2]
    scale = input_px / min(height, width)
    new_w = max(PATCH, round(width * scale / PATCH) * PATCH)
    new_h = max(PATCH, round(height * scale / PATCH) * PATCH)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
    normalised = (resized.astype(np.float32) / 255.0 - MEAN) / STD
    tensor: NDArray[np.float32] = normalised.transpose(2, 0, 1)[np.newaxis].astype(np.float32)
    return tensor


def finish(output: NDArray[Any], width: int, height: int) -> NDArray[np.float32]:
    """Resize the model's output, shape (1, H, W) or (H, W), back to the image's size.

    Args:
        output: The model's output.
        width: The image's width.
        height: The image's height.

    Returns:
        Relative inverse depth at the image's size.
    """
    depth = np.asarray(output, dtype=np.float32).reshape(output.shape[-2:])
    result: NDArray[np.float32] = cv2.resize(
        depth, (width, height), interpolation=cv2.INTER_LINEAR
    ).astype(np.float32)
    return result


def relief(depth: NDArray[np.float32], settings: DepthSettings) -> NDArray[np.float32]:
    """How much nearer each point is than the wall around it, in robust standard deviations.

    Args:
        depth: Relative inverse depth.
        settings: Depth settings.

    Returns:
        Relief at the depth map's size.
    """
    height, width = depth.shape
    scale = settings.relief_px / max(height, width)
    small = cv2.resize(depth, (max(1, round(width * scale)), max(1, round(height * scale))))
    window = max(3, round(settings.background_fraction * settings.relief_px) | 1)
    wall = cv2.resize(ndimage.median_filter(small, size=window), (width, height))
    raised = depth - wall
    spread = 1.4826 * float(np.median(np.abs(raised - np.median(raised))))
    # A floor, so a very smooth map doesn't turn rounding into relief
    depth_range = float(np.percentile(depth, 99) - np.percentile(depth, 1))
    spread = max(spread, settings.min_spread_fraction * depth_range, 1e-12)
    result: NDArray[np.float32] = (raised / spread).astype(np.float32)
    return result


@dataclass(frozen=True)
class RaisedBlob:
    """A raised, hold-shaped region: centre and outline in 0-1 photo coordinates, and its pixels."""

    x: float
    y: float
    outline: list[tuple[float, float]]
    box: tuple[int, int, int, int]  # left, top, width, height in pixels
    mask: NDArray[np.bool_]  # the blob's pixels within its box
    fill: float  # blob area / box area

    def pixels_of(self, image: NDArray[Any]) -> NDArray[Any]:
        """The blob's pixels in an image of the same size as the relief map."""
        left, top, width, height = self.box
        crop: NDArray[Any] = image[top : top + height, left : left + width][self.mask]
        return crop


def raised_blobs(
    score: NDArray[np.float32],
    settings: DepthSettings,
    inside: NDArray[np.bool_] | None = None,
) -> list[RaisedBlob]:
    """Find hold-shaped regions where relief is above the threshold.

    Long thin regions (volume and wall edges) and ones that fill little of their box (diagonal
    edges) are dropped, as are regions too small or too big to be holds.

    Args:
        score: Relief.
        settings: Depth settings.
        inside: Where to look (e.g. the wall sections); everywhere if omitted.

    Returns:
        The blobs.
    """
    height, width = score.shape
    above = score > settings.threshold
    if inside is not None:
        above &= inside
    raised = cv2.morphologyEx(above.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, centres = cv2.connectedComponentsWithStats(raised, connectivity=8)
    total = width * height
    blobs: list[RaisedBlob] = []
    for index in range(1, count):
        area = int(stats[index, cv2.CC_STAT_AREA])
        box_w, box_h = int(stats[index, cv2.CC_STAT_WIDTH]), int(stats[index, cv2.CC_STAT_HEIGHT])
        if not settings.min_area_fraction * total <= area <= settings.max_area_fraction * total:
            continue
        if max(box_w, box_h) / max(1, min(box_w, box_h)) > settings.max_elongation:
            continue
        if area / (box_w * box_h) < settings.min_fill:
            continue
        left, top = int(stats[index, cv2.CC_STAT_LEFT]), int(stats[index, cv2.CC_STAT_TOP])
        mask = labels[top : top + box_h, left : left + box_w] == index
        contours, _ = cv2.findContours(
            mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        contour = max(contours, key=cv2.contourArea)
        approx = cv2.approxPolyDP(contour, 0.01 * cv2.arcLength(contour, True), True)
        outline = [
            (round((left + float(px)) / width, 4), round((top + float(py)) / height, 4))
            for [[px, py]] in approx
        ]
        cx, cy = centres[index]
        blobs.append(
            RaisedBlob(
                x=round(float(cx) / width, 4),
                y=round(float(cy) / height, 4),
                outline=outline,
                box=(left, top, box_w, box_h),
                mask=mask,
                fill=area / (box_w * box_h),
            )
        )
    return blobs
