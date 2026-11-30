"""Photo preparation on upload: check, turn upright, shrink, and strip all metadata (F8.8).

ADR 008: the stored file is a fresh JPEG with no EXIF, XMP or ICC data, so GPS position,
time and device details never reach storage. The original upload is never kept.
"""

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
from numpy.typing import NDArray
from PIL import Image, ImageOps, UnidentifiedImageError

from app.exceptions import InvalidPhoto

ACCEPTED_FORMATS = frozenset({"JPEG", "MPO", "PNG", "WEBP"})  # MPO: multi-picture phone JPEGs
JPEG_QUALITY = 90


@dataclass(frozen=True)
class PreparedPhoto:
    """A photo ready to store: JPEG bytes without metadata, and its size in pixels."""

    content: bytes
    width: int
    height: int
    suffix: str = ".jpg"


def prepare_photo(data: bytes, max_px: int) -> PreparedPhoto:
    """Check an uploaded photo and re-encode it without metadata.

    Args:
        data: The uploaded file's bytes.
        max_px: Longest side allowed; larger photos are shrunk to fit.

    Returns:
        The prepared photo.

    Raises:
        InvalidPhoto: If the data isn't a readable JPEG, PNG or WebP image.
    """
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.format not in ACCEPTED_FORMATS:
                raise InvalidPhoto(f"unsupported image format: {source.format}")
            upright = ImageOps.exif_transpose(source)
            # A new image built from the pixels alone carries none of the source's metadata
            clean = Image.frombytes("RGB", upright.size, upright.convert("RGB").tobytes())
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise InvalidPhoto("the file isn't a readable image") from error
    clean.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    clean.save(buffer, "JPEG", quality=JPEG_QUALITY)
    return PreparedPhoto(buffer.getvalue(), clean.width, clean.height)


def read_image(path: Path) -> NDArray[Any]:
    """Read a stored photo for analysis.

    Args:
        path: The image file.

    Returns:
        The image, BGR.

    Raises:
        InvalidPhoto: If it can't be read.
    """
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise InvalidPhoto(f"cannot read image: {path.name}")
    result: NDArray[Any] = image
    return result
