"""A fake DepthEstimator for tests: the wall recedes gently and holds stand out from it."""

from typing import Any

import numpy as np
from numpy.typing import NDArray

from tests.images import HOLD_RADIUS, WIDTH


class BumpDepth:
    """Returns relative inverse depth (larger is nearer), raised over each hold's shape.

    Args:
        holds: Hold centres as 0-1 photo coordinates.
        radius: Bump radius as a fraction of the photo width (defaults to the drawn holds').
    """

    def __init__(self, holds: list[tuple[float, float]], radius: float = HOLD_RADIUS / WIDTH):
        self.holds = holds
        self.radius = radius
        self.calls = 0

    def estimate(self, image: NDArray[Any]) -> NDArray[np.float32]:
        self.calls += 1
        height, width = image.shape[:2]
        ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
        depth = 5.0 + 2.0 * ys / height  # the floor end of the wall is nearer
        r = self.radius * width
        for fx, fy in self.holds:
            # The drawn holds are ellipses 1.3 times wider than tall, with sharp edges
            d = np.sqrt(((xs - fx * width) / (1.3 * r)) ** 2 + ((ys - fy * height) / r) ** 2)
            depth += 1.5 * np.clip((1.0 - d) * r / 3.0, 0.0, 1.0)  # edge ~3 px wide
        result: NDArray[np.float32] = depth.astype(np.float32)
        return result
