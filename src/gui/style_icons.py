"""Small arrows and ticks for the stylesheet, in the theme's own colours (B262).

Qt style sheets take a combo box arrow as an image file. The stylesheet used
the CSS border trick instead -- a zero-size box with one thick border -- and
Qt does not draw that as a triangle: every combo box in the application showed
a 3-pixel dot where its arrow should be, and the spin boxes showed a broken
cross.

An SVG would need Qt's SVG plugin to be present in every frozen build, and a
fixed PNG cannot follow fourteen palettes. So the shapes are drawn here, once
per colour, into the user's cache directory. No Qt and no Pillow: a PNG is a
header, a zlib stream and a checksum.
"""

import os
import struct
import sys
import tempfile
import zlib

_SHAPES = {
    # Polylines in a 12 x 12 box, with the stroke width.
    "down":  (((2.5, 4.5), (6.0, 8.0), (9.5, 4.5)), 1.6),
    "up":    (((2.5, 7.5), (6.0, 4.0), (9.5, 7.5)), 1.6),
    "check": (((2.6, 6.3), (5.0, 8.7), (9.6, 3.6)), 2.0),
}
_BOX = 12


def _distance(px, py, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5


def _png(shape: str, colour: str, scale: int) -> bytes:
    points, stroke = _SHAPES[shape]
    size = _BOX * scale
    rgb = bytes(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            px, py = (x + 0.5) / scale, (y + 0.5) / scale
            d = min(_distance(px, py, a, b)
                    for a, b in zip(points, points[1:]))
            # Coverage from the distance to the stroke's edge: antialiased.
            cover = max(0.0, min(1.0, (stroke / 2 - d) * scale + 0.5))
            rows += rgb + bytes((round(cover * 255),))

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body)))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9))
            + chunk(b"IEND", b""))


def _cache_dir() -> str:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Caches")
    else:
        base = (os.environ.get("XDG_CACHE_HOME")
                or os.path.expanduser("~/.cache"))
    return os.path.join(base, "venvstudio", "style")


def icon_url(shape: str, colour: str) -> str:
    """A path usable inside url(...), or '' when nothing can be written.

    '' leaves the control without an arrow, which is what a read-only home
    directory has always meant here; it must not stop the window opening.
    """
    colour = (colour or "").strip().lower()
    if len(colour) != 7 or not colour.startswith("#"):
        return ""
    for folder in (_cache_dir(),
                   os.path.join(tempfile.gettempdir(), "venvstudio-style")):
        path = os.path.join(folder, f"{shape}-{colour[1:]}.png")
        try:
            for scale, name in ((1, path), (2, path[:-4] + "@2x.png")):
                if not os.path.exists(name):
                    os.makedirs(folder, exist_ok=True)
                    data = _png(shape, colour, scale)
                    # Written aside and renamed: two windows may start at once.
                    tmp = f"{name}.{os.getpid()}"
                    with open(tmp, "wb") as fh:
                        fh.write(data)
                    os.replace(tmp, name)
            return path.replace("\\", "/")
        except (OSError, ValueError):
            continue
    return ""
