"""Tests for app/vision/photos.py (F8.8)."""

import io

import pytest
from PIL import Image

from app.exceptions import InvalidPhoto
from app.vision.photos import prepare_photo
from tests.images import wall_photo


def _open(content: bytes) -> Image.Image:
    return Image.open(io.BytesIO(content))


def test_output_is_a_jpeg_without_any_exif() -> None:
    prepared = prepare_photo(wall_photo(gps=True), 2400)
    image = _open(prepared.content)
    assert image.format == "JPEG" and len(image.getexif()) == 0
    assert "icc_profile" not in image.info and "xmp" not in image.info


def test_large_photo_is_shrunk_to_fit() -> None:
    prepared = prepare_photo(wall_photo(), 600)
    assert (prepared.width, prepared.height) == (600, 450)


def test_small_photo_keeps_its_size() -> None:
    prepared = prepare_photo(wall_photo(width=300, height=200), 2400)
    assert (prepared.width, prepared.height) == (300, 200)


def test_png_is_accepted_and_converted() -> None:
    prepared = prepare_photo(wall_photo(image_format="PNG", width=300, height=200), 2400)
    assert _open(prepared.content).format == "JPEG"


def test_unsupported_format_is_refused() -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20)).save(buffer, "BMP")
    with pytest.raises(InvalidPhoto, match="unsupported"):
        prepare_photo(buffer.getvalue(), 2400)


def test_garbage_is_refused() -> None:
    with pytest.raises(InvalidPhoto):
        prepare_photo(b"definitely not an image", 2400)
