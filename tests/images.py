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


# --- a home wall: wooden planks, holds of many colours, brick and sky around it ----------------

HOME_W, HOME_H = 1200, 900
# The wall section inside the photo (fractions): TL, TR, BR, BL. Brick beside it, sky above.
HOME_SECTION = [(0.15, 0.12), (0.85, 0.12), (0.85, 0.95), (0.15, 0.95)]
HOME_HOLD_COLOURS = [
    (90, 200, 170),  # teal
    (235, 140, 115),  # salmon
    (240, 170, 200),  # pastel pink
    (235, 215, 90),  # yellow
    (165, 125, 210),  # purple
    (120, 205, 110),  # green
    (240, 240, 235),  # white
]
# Hold centres as fractions of the whole photo, all inside HOME_SECTION.
HOME_HOLDS = [
    (0.25, 0.85), (0.40, 0.88), (0.55, 0.80), (0.72, 0.86), (0.30, 0.68),
    (0.48, 0.64), (0.66, 0.66), (0.78, 0.55), (0.22, 0.48), (0.38, 0.45),
    (0.58, 0.42), (0.74, 0.36), (0.28, 0.26), (0.45, 0.22), (0.62, 0.20),
    (0.80, 0.22),
]  # fmt: skip
BRICK = (178, 74, 58)
OCTAGON = [(1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7)]


def home_wall_image(width: int = HOME_W, height: int = HOME_H) -> Image.Image:
    """Draw a wooden home wall with holds of many colours, between brick pillars, under sky."""
    rng = random.Random(11)
    image = Image.new("RGB", (width, height), (120, 170, 225))  # sky
    draw = ImageDraw.Draw(image)
    left, top = HOME_SECTION[0][0] * width, HOME_SECTION[0][1] * height
    right, bottom = HOME_SECTION[2][0] * width, HOME_SECTION[2][1] * height
    # Brick pillars either side, full height.
    for x0, x1 in ((0, left), (right, width)):
        draw.rectangle((x0, 0, x1, height), fill=(200, 190, 175))
        for row, brick_y in enumerate(range(0, height, 24)):
            offset = 0 if row % 2 else 22
            for x in range(int(x0) - 44 + offset, int(x1), 44):
                shade = rng.randrange(-18, 18)
                fill = (BRICK[0] + shade, BRICK[1] + shade // 2, BRICK[2] + shade // 2)
                if max(x, x0) < min(x + 40, x1):
                    draw.rectangle(
                        (max(x, x0), brick_y + 2, min(x + 40, x1), brick_y + 21), fill=fill
                    )
    # Planks: horizontal boards of varied dark brown with grain, screws and bolt holes.
    plank_top = top
    while plank_top < bottom:
        y = plank_top
        board = rng.randrange(36, 52)
        base = rng.randrange(70, 105)
        draw.rectangle((left, y, right, min(y + board, bottom)), fill=_wood(base))
        for _ in range(90):
            gx = rng.uniform(left, right)
            gy = rng.uniform(y + 2, min(y + board, bottom) - 2)
            shade = base + rng.randrange(-25, 20)
            draw.line((gx, gy, gx + rng.uniform(15, 60), gy), fill=_wood(shade))
        draw.line((left, y, right, y), fill=(35, 25, 18), width=2)
        for sx in range(int(left) + 30, int(right), 160):  # plank screws
            draw.ellipse((sx - 3, y + 6, sx + 3, y + 12), fill=(200, 200, 195))
        plank_top += board
    for _ in range(220):  # empty bolt holes
        bx, by = rng.uniform(left + 10, right - 10), rng.uniform(top + 10, bottom - 10)
        draw.ellipse((bx - 3, by - 3, bx + 3, by + 3), fill=(20, 15, 12))
    for index, (fx, fy) in enumerate(HOME_HOLDS):
        cx, cy = fx * width, fy * height
        r = 17 * width / HOME_W
        colour = HOME_HOLD_COLOURS[index % len(HOME_HOLD_COLOURS)]
        points = [
            (cx + r * (1 + 0.25 * rng.random()) * dx, cy + r * (1 + 0.25 * rng.random()) * dy)
            for dx, dy in OCTAGON
        ]
        draw.polygon(points, fill=colour)
        draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(40, 40, 40))  # bolt
    return image


def _wood(shade: int) -> tuple[int, int, int]:
    return shade, int(shade * 0.7), int(shade * 0.45)


def home_wall_photo(*, warped: bool = False) -> bytes:
    """Encode the home wall as JPEG; warped=True photographs it from below and to one side."""
    image = home_wall_image()
    if warped:
        image = warp(image, WARPED_CORNERS)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=92)
    return buffer.getvalue()


# Where the photo's corners land when "photographed at an angle" (fractions of the frame).
WARPED_CORNERS = [(0.08, 0.02), (0.97, 0.12), (0.90, 0.92), (0.02, 0.98)]


def warp(image: Image.Image, corners: list[tuple[float, float]]) -> Image.Image:
    """Map the image's corners to the given fractional corners of a same-sized frame."""
    import cv2
    import numpy as np

    w, h = image.size
    src = np.array([(0, 0), (w, 0), (w, h), (0, h)], dtype=np.float32)
    dst = np.array([(x * w, y * h) for x, y in corners], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(src, dst)
    array = cv2.warpPerspective(np.asarray(image), matrix, (w, h), borderValue=(60, 60, 60))
    return Image.fromarray(array)


def warp_point(
    point: tuple[float, float], corners: list[tuple[float, float]]
) -> tuple[float, float]:
    """Where a fractional point of the original image lands after warp() (fractions)."""
    import cv2
    import numpy as np

    src = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(src, np.array(corners, dtype=np.float32))
    x, y = cv2.perspectiveTransform(np.array([[point]], dtype=np.float32), matrix)[0][0]
    return float(x), float(y)


# --- a pale wall with white holds: colour thresholds can't separate them (ADR 011) -------------

PALE_WALL = (214, 214, 210)
WHITE = (238, 238, 236)
PALE_WHITE_HOLDS = [(0.25, 0.75), (0.40, 0.55), (0.55, 0.40), (0.70, 0.25), (0.30, 0.30)]
PALE_BLUE_HOLDS = [(0.75, 0.70)]


def pale_wall_image(width: int = WIDTH, height: int = HEIGHT) -> Image.Image:
    """An off-white wall with white holds that barely contrast with it, and one blue hold."""
    rng = random.Random(11)
    image = Image.new("RGB", (width, height), PALE_WALL)
    draw = ImageDraw.Draw(image)
    for _ in range(3000):
        x, y = rng.randrange(width), rng.randrange(height)
        shade = rng.randrange(196, 226)
        draw.point((x, y), fill=(shade, shade, shade - 3))
    for colour, holds in ((WHITE, PALE_WHITE_HOLDS), (BLUE, PALE_BLUE_HOLDS)):
        for fx, fy in holds:
            cx, cy, r = fx * width, fy * height, HOLD_RADIUS
            draw.ellipse((cx - r * 1.3, cy - r, cx + r * 1.3, cy + r), fill=colour)
    return image


def pale_wall_photo() -> bytes:
    """The pale wall as a JPEG."""
    buffer = io.BytesIO()
    pale_wall_image().save(buffer, "JPEG", quality=92)
    return buffer.getvalue()
