"""Scale and wall angle (F2.11-F2.13). Stage 2 implements the user-supplied path only."""

import math

from app.schemas.wall import ReferenceLine

REFERENCE_LINE = "reference_line"
USER = "user"


def px_per_metre(line: ReferenceLine, photo_width: int, photo_height: int) -> float:
    """Pixels per metre in the wall plane from a reference line of known length.

    Args:
        line: Two points in 0-1 photo coordinates and the real length between them.
        photo_width: Photo width in pixels.
        photo_height: Photo height in pixels.

    Returns:
        Pixels per metre.
    """
    dx = (line.x2 - line.x1) * photo_width
    dy = (line.y2 - line.y1) * photo_height
    return math.hypot(dx, dy) / line.length_m
