"""Contract tests for the real depth model (ADR 011). Skipped unless it has been downloaded:
uv run python -m scripts.download_models"""

from pathlib import Path

import cv2
import numpy as np
import pytest

from app.vision.depth import MODEL_FILE, OnnxDepthEstimator
from tests.images import pale_wall_image

MODEL = Path("data") / "weights" / MODEL_FILE
pytestmark = pytest.mark.skipif(not MODEL.is_file(), reason="depth model not downloaded")


@pytest.fixture(scope="module")
def estimator() -> OnnxDepthEstimator:
    return OnnxDepthEstimator(MODEL)


def _scene() -> np.ndarray:
    """The synthetic pale wall, as BGR."""
    return cv2.cvtColor(np.asarray(pale_wall_image()), cv2.COLOR_RGB2BGR)


def test_depth_has_the_image_size_and_is_finite(estimator: OnnxDepthEstimator) -> None:
    image = _scene()
    depth = estimator.estimate(image)
    assert depth.shape == image.shape[:2] and depth.dtype == np.float32
    assert np.isfinite(depth).all() and float(depth.std()) > 0


def test_depth_is_repeatable(estimator: OnnxDepthEstimator) -> None:
    image = _scene()
    assert np.allclose(estimator.estimate(image), estimator.estimate(image))


def test_portrait_and_odd_sizes_work(estimator: OnnxDepthEstimator) -> None:
    image = cv2.resize(_scene(), (487, 641))
    assert estimator.estimate(image).shape == (641, 487)
