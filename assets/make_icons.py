"""Generate assets/icons/<size>x<size>/icon.png from assets/icon.png (B253).

Run this after changing the logo:

    python assets/make_icons.py

Why the sizes live on disk rather than being resized at install time:
setuptools' data-files copies files, it does not transform them, and the
hicolor layout requires each size to be a separate file under a directory
named for it. So the directory tree here mirrors exactly what pyproject.toml
installs, and find_app_icon_sizes() reads the same shape in a source
checkout as it does from an installed package.

MEASURED, which is why this exists at all: before v1.6.122 the icon was
installed at 512x512 and nowhere else. On CachyOS the file was in
~/.local/share/icons/hicolor/ and MATE drew nothing, because most icon
themes look for 48, 128 or 256 and do not fall back to 512.
"""

import sys
from pathlib import Path

SIZES = (16, 24, 32, 48, 64, 128, 256, 512)

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "icon.png"


def main() -> int:
    try:
        from PIL import Image
    except ImportError:
        print("Pillow is needed to regenerate the icons:\n"
              "    pip install Pillow", file=sys.stderr)
        return 1

    if not SOURCE.is_file():
        print(f"not found: {SOURCE}", file=sys.stderr)
        return 1

    with Image.open(SOURCE) as src:
        if src.size[0] < max(SIZES):
            print(f"warning: {SOURCE.name} is {src.size[0]}px; the largest "
                  f"size would be upscaled", file=sys.stderr)
        for size in SIZES:
            out_dir = HERE / "icons" / f"{size}x{size}"
            out_dir.mkdir(parents=True, exist_ok=True)
            out = out_dir / "icon.png"
            # LANCZOS rather than the default: at 16px a box filter turns
            # the mark into mush, and 16px is the size a window title bar
            # and a taskbar actually ask for.
            img = src if src.size == (size, size) else src.resize(
                (size, size), Image.LANCZOS)
            img.save(out)
            print(f"  {out.relative_to(HERE.parent)}")

    print(f"{len(SIZES)} sizes written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
