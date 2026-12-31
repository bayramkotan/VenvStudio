"""Builds src/gui/fonts/venvstudio-icons.ttf from the Lucide icon font.

    npm pack lucide-static && tar xzf lucide-static-*.tgz
    python tools/build_icon_font.py package/font

The interface marks its buttons, tabs, menus and headings with emoji, inside
strings that exist in every language. Every system draws those in its own
colours and its own style, and none of them follows the theme. This font
draws the same characters as line icons in the colour of the text around
them, so no string and no translation has to change.

An emoji that is not listed here is drawn by the system, as before.
Needs fontTools. Lucide is ISC licensed; its licence sits next to the font.
"""
import json
import shutil
import sys
from pathlib import Path

FAMILY = "VenvStudio Icons"
OUT = Path(__file__).resolve().parents[1] / "src" / "gui" / "fonts"

ICONS = {
    "🌐": "globe",
    "💡": "lightbulb",
    "⚠": "triangle-alert",
    "✅": "circle-check",
    "📖": "book-open",
    "📄": "file-text",
    "📊": "chart-column",
    "📦": "package",
    "🧪": "flask-conical",
    "❌": "circle-x",
    "📈": "trending-up",
    "📉": "trending-down",
    "⚡": "zap",
    "🤖": "bot",
    "🔬": "microscope",
    "🖥": "monitor",
    "📝": "square-pen",
    "🔄": "refresh-cw",
    "🛠": "wrench",
    "📋": "clipboard",
    "🎨": "palette",
    "🚀": "rocket",
    "🎮": "gamepad-2",
    "💰": "coins",
    "🧠": "brain",
    "🐍": "worm",
    "⭐": "star",
    "★": "star",
    "🔒": "lock",
    "🔐": "lock-keyhole",
    "📂": "folder-open",
    "📁": "folder",
    "🗑": "trash-2",
    "ℹ": "info",
    "🗺": "map",
    "🔍": "search",
    "🔎": "search",
    "⚛": "atom",
    "🌍": "languages",
    "☁": "cloud",
    "🗣": "message-square",
    "🧬": "dna",
    "🔌": "plug",
    "🔭": "telescope",
    "🗄": "database",
    "✏": "pencil",
    "📚": "library",
    "📓": "notebook",
    "🧰": "briefcase",
    "⚙": "settings",
    "💬": "message-circle",
    "🖼": "image",
    "🎯": "target",
    "🌈": "rainbow",
    "🔢": "hash",
    "🧮": "calculator",
    "📡": "satellite-dish",
    "🧾": "receipt-text",
    "🔤": "type",
    "🌊": "waves",
    "🐳": "container",
    "🧹": "brush-cleaning",
    "➕": "plus",
    "✖": "x",
    "📤": "upload",
    "📥": "download",
    "🧩": "puzzle",
    "⏳": "hourglass",
    "✨": "sparkles",
    "📐": "ruler",
    "⛔": "ban",
    "🚫": "ban",
    "👤": "user",
    "🕷": "bug",
    "🐛": "bug",
    "🤗": "smile",
    "🕸": "network",
    "👁": "eye",
    "🎬": "clapperboard",
    "🍊": "citrus",
    "🎈": "party-popper",
    "🔲": "square",
    "🦙": "cpu",
    "🦫": "database-zap",
    "🌃": "building-2",
    "🔣": "binary",
    "🏷": "tag",
    "🔡": "case-sensitive",
    "🔹": "dot",
    "💾": "save",
    "📜": "scroll-text",
    "🦎": "app-window",
    "🐙": "git-branch",
    "🔗": "link",
    "🏗": "construction",
    "⌨": "keyboard",
    "📍": "map-pin",
    "🆕": "badge-plus",
    "📌": "pin",
    "🔖": "bookmark",
    "🕐": "clock",
    "🪵": "trees",
    "🎛": "sliders-horizontal",
    "💻": "laptop",
    "🧊": "box",
    "🛒": "shopping-cart",
    "🌙": "moon",
    "☀": "sun",
    "🌞": "sun-medium",
    "🔧": "wrench",
    "🖋": "pen-tool",
    "🗂": "folders",
    "🦜": "bird",
    "🪐": "orbit",
    "🧛": "droplet",
    "🗼": "tower-control",
    "🌹": "flower",
    "💙": "heart",
    "💜": "heart",
    "❄": "snowflake",
    "💥": "circle-alert",
    "🎭": "drama",
    "😀": "smile",
    "🏠": "house",
    "🎩": "graduation-cap",
    "🔥": "flame",
    "📺": "tv",
    "🌌": "star-half",
    "🦀": "shell",
    "🌱": "sprout",
    "🌿": "leaf",
    "♻": "recycle",
    "🔁": "repeat",
    "🔷": "diamond",
    "🔶": "diamond",
    "👻": "ghost",
    "🆚": "git-compare",
    "📘": "book",
    "☠": "skull",
    "🪣": "paint-bucket",
    "💠": "component",
    "🧱": "brick-wall",
    "🐣": "egg",
    "🚪": "door-open",
    "🦆": "bird",
    "💤": "moon-star",
    "☑": "square-check",
    "↩": "undo-2",
    "↺": "rotate-ccw",
    "↻": "rotate-cw",
    "⬆": "arrow-up",
    "⬇": "arrow-down",
    "▶": "play",
    "⏹": "square",
}


def main(folder: str) -> int:
    from fontTools import subset
    from fontTools.colorLib.builder import buildCOLR, buildCPAL
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

    source = Path(folder)
    points = json.loads((source / "codepoints.json").read_text(encoding="utf-8"))
    font = TTFont(source / "lucide.ttf")
    if "GSUB" in font:          # icon names as ligatures; not used here
        del font["GSUB"]
    cmap = font.getBestCmap()
    wanted = {ord(char): cmap[points[name]] for char, name in ICONS.items()}

    options = subset.Options(notdef_outline=True, layout_features=[], name_IDs=["*"],
                             glyph_names=False)
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=[points[name] for name in ICONS.values()])
    cutter.subset(font)

    # Drawn a little smaller than the letter box and hung below the
    # baseline, so an icon is centred on the capitals next to it.
    scale, drop = 1.02, -165
    glyphs = font["glyf"]
    order = font.getGlyphOrder()
    shapes = font.getGlyphSet()
    for name in order:
        pen = TTGlyphPen(shapes)
        shapes[name].draw(TransformPen(pen, (scale, 0, 0, scale, 60, drop)))
        drawn = pen.glyph()
        drawn.recalcBounds(glyphs)
        glyphs[name] = drawn
        font["hmtx"][name] = (1140, drawn.xMin if drawn.numberOfContours else 0)

    # The variation selector that asks for the coloured picture is drawn as
    # nothing at all: it would otherwise show up as a box.
    blank = TTGlyphPen(None).glyph()
    font.setGlyphOrder(order + ["nothing"])
    glyphs["nothing"] = blank
    font["hmtx"]["nothing"] = (0, 0)
    wanted[0xFE0F] = "nothing"

    table = CmapSubtable.newSubtable(12)
    table.platformID, table.platEncID, table.language = 3, 10, 0
    table.format, table.reserved, table.length, table.nGroups = 12, 0, 0, 0
    table.cmap = wanted
    small = CmapSubtable.newSubtable(4)
    small.platformID, small.platEncID, small.language = 3, 1, 0
    small.cmap = {k: v for k, v in wanted.items() if k < 0x10000}
    font["cmap"].tables = [small, table]
    # Qt (6.9 and later) looks for emoji in colour fonts only. This table
    # makes it one without colouring anything: the only glyph it lists is
    # the one nobody asks for, so every icon keeps the colour of its text.
    font["COLR"] = buildCOLR({order[0]: [(order[0], 0xFFFF)]}, version=0)
    font["CPAL"] = buildCPAL([[(0, 0, 0, 1)]])

    for record in font["name"].names:
        if record.nameID in (1, 4, 16):
            record.string = FAMILY
        elif record.nameID == 6:
            record.string = FAMILY.replace(" ", "")
    # Room below the baseline for what hangs there; the source has none, and
    # a label measured by it cut the feet off its icon.
    top, bottom = 900, -260
    font["hhea"].ascent, font["hhea"].descent, font["hhea"].lineGap = top, bottom, 0
    os2 = font["OS/2"]
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = top, bottom, 0
    os2.usWinAscent, os2.usWinDescent = top, -bottom
    font["head"].created = font["head"].modified = 0
    font.recalcTimestamp = False

    OUT.mkdir(parents=True, exist_ok=True)
    font.save(OUT / "venvstudio-icons.ttf")
    shutil.copyfile(source.parent / "LICENSE", OUT / "LUCIDE_LICENSE.txt")
    print(f"{len(ICONS)} icons, {(OUT / 'venvstudio-icons.ttf').stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
