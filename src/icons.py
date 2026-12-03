#!/usr/bin/env python3
"""Draw the site icons (favicon.svg, favicon.ico, icon-96/192/512.png, apple-touch-icon.png) from one geometry.

The icon is a full-bleed opaque square: Google Search crops it to a circle and fills every transparent pixel
with a light backdrop, which shows as a pale rim around the logo. The files are committed; run this only when
the mark changes. Usage: python3 src/icons.py   (needs Pillow)
"""
from pathlib import Path

from PIL import Image, ImageDraw

DIST = Path(__file__).resolve().parent.parent / "dist"
ASSETS = DIST / "assets"
BACKGROUND = "#0b0a10"
LIGHT, DARK = (0xC4, 0xB5, 0xFD), (0x8B, 0x5C, 0xF6)
VIEW = 32  # side of the viewBox
# Pointy-top hexagon centred in the square; its vertices stay inside the inscribed circle of a round crop.
HEX = [(16, 5), (25.5, 10.5), (25.5, 21.5), (16, 27), (6.5, 21.5), (6.5, 10.5)]
OVERSAMPLE = 8


def svg() -> str:
    points = " ".join(f"{x:g},{y:g}" for x, y in HEX)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW} {VIEW}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#c4b5fd"/><stop offset="1" stop-color="#8b5cf6"/></linearGradient></defs>'
            f'<rect width="{VIEW}" height="{VIEW}" fill="{BACKGROUND}"/><polygon points="{points}" fill="url(#g)"/></svg>\n')


def raster(size: int) -> Image.Image:
    big = size * OVERSAMPLE
    scale = big / VIEW
    xs, ys = [x for x, _ in HEX], [y for _, y in HEX]
    box = tuple(round(v * scale) for v in (min(xs), min(ys), max(xs), max(ys)))
    w, h = box[2] - box[0], box[3] - box[1]
    # Diagonal 0..255 ramp over the hexagon's bounding box, as the SVG objectBoundingBox gradient does.
    across = Image.linear_gradient("L").rotate(90).resize((w, h))
    down = Image.linear_gradient("L").resize((w, h))
    ramp = Image.blend(across, down, 0.5)
    fill = Image.merge("RGB", [ramp.point(lambda v, a=a, b=b: round(a + (b - a) * v / 255)) for a, b in zip(LIGHT, DARK)])
    gradient = Image.new("RGB", (big, big), BACKGROUND)
    gradient.paste(fill, box[:2])
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).polygon([(x * scale, y * scale) for x, y in HEX], fill=255)
    icon = Image.composite(gradient, Image.new("RGB", (big, big), BACKGROUND), mask)
    return icon.resize((size, size), Image.LANCZOS)


def main() -> None:
    (ASSETS / "favicon.svg").write_text(svg(), encoding="utf-8")
    for size in (96, 192, 512):
        raster(size).save(ASSETS / f"icon-{size}.png", optimize=True)
    raster(180).save(ASSETS / "apple-touch-icon.png", optimize=True)
    sizes = (16, 32, 48)
    raster(48).save(DIST / "favicon.ico", sizes=[(s, s) for s in sizes], append_images=[raster(s) for s in sizes[:-1]])


if __name__ == "__main__":
    main()
