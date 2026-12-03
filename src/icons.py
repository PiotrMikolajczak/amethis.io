#!/usr/bin/env python3
"""Draw the site icons (favicon.svg, favicon.ico, icon-96/192/512.png, apple-touch-icon.png) from one geometry.

The mark stands on a transparent background, so a browser tab and Google's result list show the hexagon alone.
apple-touch-icon.png is the exception: iOS paints transparent pixels black, so it is opaque, on white – Google may
also pick this file, and white disappears in its light circle while a dark square shows as a rim.
The files are committed; run this only when the mark changes. Usage: python3 src/icons.py   (needs Pillow)
"""
from pathlib import Path

from PIL import Image, ImageDraw

DIST = Path(__file__).resolve().parent.parent / "dist"
ASSETS = DIST / "assets"
# One step darker than the header mark: it has to stand out on white tabs as well as on dark ones.
LIGHT, DARK = (0xA7, 0x8B, 0xFA), (0x7C, 0x3A, 0xED)
VIEW = 32  # side of the viewBox
HEX = [(16, 1), (29, 8.5), (29, 23.5), (16, 31), (3, 23.5), (3, 8.5)]  # pointy-top hexagon, full height
TOUCH_SCALE = 0.68  # share of the side the mark takes on the opaque touch icon
OVERSAMPLE = 8


def hex_colour(rgb: tuple) -> str:
    return "#" + "".join(f"{v:02x}" for v in rgb)


def svg() -> str:
    points = " ".join(f"{x:g},{y:g}" for x, y in HEX)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEW} {VIEW}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{hex_colour(LIGHT)}"/><stop offset="1" stop-color="{hex_colour(DARK)}"/></linearGradient></defs>'
            f'<polygon points="{points}" fill="url(#g)"/></svg>\n')


def mark(size: int) -> Image.Image:
    """The hexagon on a transparent square. Colour fills the whole square, so edges blend without a dark fringe."""
    big = size * OVERSAMPLE
    # Diagonal 0..255 ramp, as the SVG gradient has.
    across = Image.linear_gradient("L").rotate(90).resize((big, big))
    down = Image.linear_gradient("L").resize((big, big))
    ramp = Image.blend(across, down, 0.5)
    colour = Image.merge("RGB", [ramp.point(lambda v, a=a, b=b: round(a + (b - a) * v / 255)) for a, b in zip(LIGHT, DARK)])
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).polygon([(x * big / VIEW, y * big / VIEW) for x, y in HEX], fill=255)
    icon = colour.resize((size, size), Image.LANCZOS)
    icon.putalpha(mask.resize((size, size), Image.LANCZOS))
    return icon


def touch(size: int) -> Image.Image:
    inner = mark(round(size * TOUCH_SCALE))
    icon = Image.new("RGB", (size, size), "white")
    offset = (size - inner.width) // 2
    icon.paste(inner, (offset, offset), inner)
    return icon


def main() -> None:
    (ASSETS / "favicon.svg").write_text(svg(), encoding="utf-8")
    for size in (96, 192, 512):
        mark(size).save(ASSETS / f"icon-{size}.png", optimize=True)
    touch(180).save(ASSETS / "apple-touch-icon.png", optimize=True)
    sizes = (16, 32, 48)
    mark(48).save(DIST / "favicon.ico", sizes=[(s, s) for s in sizes], append_images=[mark(s) for s in sizes[:-1]])


if __name__ == "__main__":
    main()
