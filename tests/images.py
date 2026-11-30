"""Synthetic wall photos for tests: grey wall, coloured holds at known positions."""

import io
import random

from PIL import ExifTags, Image, ImageDraw

WIDTH, HEIGHT = 1200, 900
HOLD_RADIUS = 28
RED = (205, 35, 35)
BLUE = (35, 70, 205)
# Normalised hold centres (x, y as fractions of width and height)
RED_HOLDS = [(0.20, 0.80), (0.35, 0.62), (0.50, 0.45), (0.62, 0.30), (0.75, 0.15)]
BLUE_HOLDS = [(0.15, 0.30), (0.85, 0.70), (0.45, 0.85)]


def wall_image(width: int = WIDTH, height: int = HEIGHT) -> Image.Image:
    """Draw a speckled grey wall with red and blue holds at the known positions."""
    rng = random.Random(7)
    image = Image.new("RGB", (width, height), (150, 150, 145))
    draw = ImageDraw.Draw(image)
    for _ in range(4000):  # wall texture and bolt holes
        x, y = rng.randrange(width), rng.randrange(height)
        shade = rng.randrange(110, 190)
        draw.point((x, y), fill=(shade, shade, shade - 5))
    for colour, holds in ((RED, RED_HOLDS), (BLUE, BLUE_HOLDS)):
        for fx, fy in holds:
            cx, cy = fx * width, fy * height
            r = HOLD_RADIUS * width / WIDTH
            draw.ellipse((cx - r * 1.3, cy - r, cx + r * 1.3, cy + r), fill=colour)
    return image


def wall_photo(
    *,
    gps: bool = False,
    orientation: int | None = None,
    image_format: str = "JPEG",
    width: int = WIDTH,
    height: int = HEIGHT,
) -> bytes:
    """Encode the synthetic wall, optionally with GPS and orientation EXIF tags."""
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "TestPhone"
    exif[ExifTags.Base.BodySerialNumber] = "SN-12345"
    if orientation is not None:
        exif[ExifTags.Base.Orientation] = orientation
    if gps:
        gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
        gps_ifd[ExifTags.GPS.GPSLatitudeRef] = "N"
        gps_ifd[ExifTags.GPS.GPSLatitude] = (51.0, 30.0, 12.0)
        gps_ifd[ExifTags.GPS.GPSLongitudeRef] = "W"
        gps_ifd[ExifTags.GPS.GPSLongitude] = (0.0, 7.0, 39.0)
    buffer = io.BytesIO()
    wall_image(width, height).save(buffer, image_format, exif=exif.tobytes())
    return buffer.getvalue()
