"""Builds the fonts in src/gui/fonts from the Lucide icon font.

    npm pack lucide-static && tar xzf lucide-static-*.tgz
    python tools/build_icon_font.py package/font

The interface marks its buttons, tabs, menus and headings with emoji, inside
strings that exist in every language. Every system draws those in its own
style, and none of them follows the theme. These fonts draw the same
characters as one family of icons: a coloured line around a lighter body, one
set of colours for dark windows and one for light. No string and no
translation has to change.

An emoji that is not listed here is drawn by the system, as before.
Needs fontTools. Lucide is ISC licensed; its licence sits next to the font.
"""
import copy
import json
import shutil
import sys
from pathlib import Path

FAMILY = "VenvStudio Icons"
OUT = Path(__file__).resolve().parents[1] / "src" / "gui" / "fonts"

# name: (line, body) on a dark window, then on a light one.
COLOURS = {
    "amber":  ("#fbbf24", "#fbbf24", "#c2700a", "#f59e0b"),
    "blue":   ("#69a8ff", "#60a5fa", "#2563eb", "#60a5fa"),
    "green":  ("#4ade80", "#4ade80", "#15883e", "#4ade80"),
    "red":    ("#fb7b7b", "#f87171", "#d42a2a", "#f87171"),
    "violet": ("#b197fc", "#a78bfa", "#7c3aed", "#a78bfa"),
    "cyan":   ("#38d3ea", "#22d3ee", "#0b7f9b", "#22d3ee"),
    "pink":   ("#f783c0", "#f472b6", "#cf2275", "#f472b6"),
    "orange": ("#fd9a4b", "#fb923c", "#d9550b", "#fb923c"),
    "python": ("#6cabf7", "#ffd43b", "#2f6fae", "#f5c211"),
}
# How much of the body colour shows, dark and light.
BODY = (0.42, 0.45)

ICONS = {
    "📟": ("square-terminal", "green"),
    "🌐": ("globe", "blue"),
    "💡": ("lightbulb", "amber"),
    "⚠": ("triangle-alert", "amber"),
    "✅": ("circle-check", "green"),
    "📖": ("book-open", "blue"),
    "📄": ("file-text", "blue"),
    "📊": ("chart-column", "green"),
    "📦": ("package", "orange"),
    "🧪": ("flask-conical", "green"),
    "❌": ("circle-x", "red"),
    "📈": ("trending-up", "green"),
    "📉": ("trending-down", "red"),
    "⚡": ("zap", "amber"),
    "🤖": ("bot", "cyan"),
    "🔬": ("microscope", "violet"),
    "🖥": ("monitor", "blue"),
    "📝": ("square-pen", "amber"),
    "🔄": ("refresh-cw", "blue"),
    "🛠": ("wrench", "orange"),
    "📋": ("clipboard", "cyan"),
    "🎨": ("palette", "violet"),
    "🚀": ("rocket", "orange"),
    "🎮": ("gamepad-2", "pink"),
    "💰": ("coins", "amber"),
    "🧠": ("brain", "pink"),
    "🐍": ("worm", "python"),
    "⭐": ("star", "amber"),
    "★": ("star", "amber"),
    "🔒": ("lock", "amber"),
    "🔐": ("lock-keyhole", "amber"),
    "📂": ("folder-open", "amber"),
    "📁": ("folder", "amber"),
    "🗑": ("trash-2", "red"),
    "ℹ": ("info", "blue"),
    "🗺": ("map", "cyan"),
    "🔍": ("search", "cyan"),
    "🔎": ("search", "cyan"),
    "⚛": ("atom", "violet"),
    "🌍": ("languages", "blue"),
    "☁": ("cloud", "blue"),
    "🗣": ("message-square", "blue"),
    "🧬": ("dna", "violet"),
    "🔌": ("plug", "violet"),
    "🔭": ("telescope", "cyan"),
    "🗄": ("database", "blue"),
    "✏": ("pencil", "amber"),
    "📚": ("library", "blue"),
    "📓": ("notebook", "pink"),
    "🧰": ("briefcase", "orange"),
    "⚙": ("settings", "violet"),
    "💬": ("message-circle", "blue"),
    "🖼": ("image", "cyan"),
    "🎯": ("target", "red"),
    "🌈": ("rainbow", "pink"),
    "🔢": ("hash", "cyan"),
    "🧮": ("calculator", "cyan"),
    "📡": ("satellite-dish", "cyan"),
    "🧾": ("receipt-text", "cyan"),
    "🔤": ("type", "violet"),
    "🌊": ("waves", "blue"),
    "🐳": ("container", "blue"),
    "🧹": ("brush-cleaning", "green"),
    "➕": ("plus", "green"),
    "✖": ("x", "red"),
    "📤": ("upload", "orange"),
    "📥": ("download", "blue"),
    "🧩": ("puzzle", "violet"),
    "⏳": ("hourglass", "cyan"),
    "✨": ("sparkles", "amber"),
    "📐": ("ruler", "pink"),
    "⛔": ("ban", "red"),
    "🚫": ("ban", "red"),
    "👤": ("user", "violet"),
    "🕷": ("bug", "red"),
    "🐛": ("bug", "red"),
    "🤗": ("smile", "amber"),
    "🕸": ("network", "cyan"),
    "👁": ("eye", "cyan"),
    "🎬": ("clapperboard", "violet"),
    "🍊": ("citrus", "orange"),
    "🎈": ("party-popper", "amber"),
    "🔲": ("square", "blue"),
    "🦙": ("cpu", "violet"),
    "🦫": ("database-zap", "orange"),
    "🌃": ("building-2", "green"),
    "🔣": ("binary", "violet"),
    "🏷": ("tag", "amber"),
    "🔡": ("case-sensitive", "violet"),
    "🔹": ("dot", "cyan"),
    "💾": ("save", "blue"),
    "📜": ("scroll-text", "violet"),
    "🦎": ("app-window", "green"),
    "🐙": ("git-branch", "cyan"),
    "🔗": ("link", "cyan"),
    "🏗": ("construction", "orange"),
    "⌨": ("keyboard", "blue"),
    "📍": ("map-pin", "red"),
    "🆕": ("badge-plus", "green"),
    "📌": ("pin", "amber"),
    "🔖": ("bookmark", "pink"),
    "🕐": ("clock", "cyan"),
    "🪵": ("trees", "orange"),
    "🎛": ("sliders-horizontal", "violet"),
    "💻": ("laptop", "blue"),
    "🧊": ("box", "blue"),
    "🛒": ("shopping-cart", "orange"),
    "🌙": ("moon", "violet"),
    "☀": ("sun", "amber"),
    "🌞": ("sun-medium", "amber"),
    "🔧": ("wrench", "orange"),
    "🖋": ("pen-tool", "amber"),
    "🗂": ("folders", "amber"),
    "🦜": ("bird", "pink"),
    "🪐": ("orbit", "violet"),
    "🧛": ("droplet", "red"),
    "🗼": ("tower-control", "orange"),
    "🌹": ("flower", "red"),
    "💙": ("heart", "blue"),
    "💜": ("heart", "violet"),
    "❄": ("snowflake", "cyan"),
    "💥": ("circle-alert", "red"),
    "🎭": ("drama", "violet"),
    "😀": ("smile", "amber"),
    "🏠": ("house", "orange"),
    "🎩": ("graduation-cap", "violet"),
    "🔥": ("flame", "orange"),
    "📺": ("tv", "cyan"),
    "🌌": ("star-half", "violet"),
    "🦀": ("shell", "orange"),
    "🌱": ("sprout", "green"),
    "🌿": ("leaf", "green"),
    "♻": ("recycle", "green"),
    "🔁": ("repeat", "blue"),
    "🔷": ("diamond", "blue"),
    "🔶": ("diamond", "orange"),
    "👻": ("ghost", "violet"),
    "🆚": ("git-compare", "cyan"),
    "📘": ("book", "blue"),
    "☠": ("skull", "red"),
    "🪣": ("paint-bucket", "pink"),
    "💠": ("component", "violet"),
    "🧱": ("brick-wall", "orange"),
    "🐣": ("egg", "amber"),
    "🚪": ("door-open", "orange"),
    "🦆": ("bird", "orange"),
    "💤": ("moon-star", "violet"),
    "☑": ("square-check", "green"),
    "↩": ("undo-2", "blue"),
    "↺": ("rotate-ccw", "blue"),
    "↻": ("rotate-cw", "blue"),
    "⬆": ("arrow-up", "orange"),
    "⬇": ("arrow-down", "blue"),
    "▶": ("play", "green"),
    "⏹": ("square", "red"),
}


def outer_contours(glyph, table):
    """The silhouette of a line drawing: its contours without the holes.

    None when it has none, as an arrow: there is no body to fill.
    """
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    pen = DecomposingRecordingPen(table)
    glyph.draw(pen, table)
    contours, now = [], []
    for step in pen.value:
        now.append(step)
        if step[0] in ("closePath", "endPath"):
            contours.append(now)
            now = []

    def area(contour):
        measure = AreaPen()
        for name, args in contour:
            getattr(measure, name)(*args)
        return measure.value
    outside = [c for c in contours if area(c) < 0]
    if len(outside) == len(contours):
        return None
    out = TTGlyphPen(None)
    for contour in outside:
        for name, args in contour:
            getattr(out, name)(*args)
    return out.glyph()


def build(folder, family, out, theme=None):
    """One font. `theme` 0 is for dark windows, 1 for light ones, None has
    no colours: it draws in the colour of the text, for filled buttons."""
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
    options = subset.Options(notdef_outline=True, layout_features=[], name_IDs=["*"],
                             glyph_names=False)
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=[points[name] for name, _ in ICONS.values()])
    cutter.subset(font)

    # Drawn a little smaller than the letter box and hung below the
    # baseline, so an icon is centred on the capitals next to it.
    scale, drop = 1.02, -165
    glyphs = font["glyf"]
    order = font.getGlyphOrder()
    shapes = font.getGlyphSet()

    def add(name, glyph):
        order.append(name)
        glyphs[name] = glyph
        glyph.recalcBounds(glyphs)
        font["hmtx"][name] = (1140, glyph.xMin if glyph.numberOfContours else 0)

    drawn = {}
    for name in list(order):
        pen = TTGlyphPen(shapes)
        shapes[name].draw(TransformPen(pen, (scale, 0, 0, scale, 60, drop)))
        drawn[name] = pen.glyph()
    for name, glyph in drawn.items():
        glyph.recalcBounds(glyphs)
        glyphs[name] = glyph
        font["hmtx"][name] = (1140, glyph.xMin if glyph.numberOfContours else 0)

    # The variation selectors that ask for the coloured or the plain picture
    # are drawn as nothing at all: they would otherwise show up as a box.
    blank = TTGlyphPen(None).glyph()
    order.append("nothing")
    glyphs["nothing"] = blank
    font["hmtx"]["nothing"] = (0, 0)
    wanted = {0xFE0F: "nothing", 0xFE0E: "nothing"}

    colours, layers, palette, bodies = list(COLOURS), {}, [], {}
    if theme is not None:
        for line, body in (row[theme * 2:theme * 2 + 2] for row in COLOURS.values()):
            for text, alpha in ((line, 1.0), (body, BODY[theme])):
                palette.append(tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (alpha,))
    for char, (icon, colour) in ICONS.items():
        shape = cmap[points[icon]]
        if theme is None:
            wanted[ord(char)] = shape
            continue
        # One glyph for each character: two of them may share a shape and
        # not a colour.
        base = f"u{ord(char):x}"
        add(base, copy.deepcopy(glyphs[shape]))
        wanted[ord(char)] = base
        if shape not in bodies:
            body = outer_contours(glyphs[shape], glyphs)
            bodies[shape] = body and shape + ".body"
            if body:
                add(shape + ".body", body)
        index = colours.index(colour) * 2
        layers[base] = ([(bodies[shape], index + 1)] if bodies[shape] else []) + [(shape, index)]
    font.setGlyphOrder(order)

    table = CmapSubtable.newSubtable(12)
    table.platformID, table.platEncID, table.language = 3, 10, 0
    table.format, table.reserved, table.length, table.nGroups = 12, 0, 0, 0
    table.cmap = wanted
    small = CmapSubtable.newSubtable(4)
    small.platformID, small.platEncID, small.language = 3, 1, 0
    small.cmap = {k: v for k, v in wanted.items() if k < 0x10000}
    font["cmap"].tables = [small, table]
    if theme is not None:
        font["COLR"] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
        font["CPAL"] = buildCPAL([palette])

    for record in font["name"].names:
        if record.nameID in (1, 4, 16):
            record.string = family
        elif record.nameID == 6:
            record.string = family.replace(" ", "")
    # Room below the baseline for what hangs there; the source has none, and
    # a label measured by it cut the feet off its icon.
    top, bottom = 900, -260
    font["hhea"].ascent, font["hhea"].descent, font["hhea"].lineGap = top, bottom, 0
    os2 = font["OS/2"]
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = top, bottom, 0
    os2.usWinAscent, os2.usWinDescent = top, -bottom
    font["post"].formatType = 3.0           # no glyph names: nothing reads them
    font["head"].created = font["head"].modified = 0
    font.recalcTimestamp = False
    font.save(out)
    print(f"{family}: {len(ICONS)} icons, {out.stat().st_size} bytes")


def main(folder: str) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    build(folder, FAMILY + " Dark", OUT / "venvstudio-icons-dark.ttf", 0)
    build(folder, FAMILY + " Light", OUT / "venvstudio-icons-light.ttf", 1)
    build(folder, FAMILY + " Line", OUT / "venvstudio-icons-line.ttf")
    shutil.copyfile(Path(folder).parent / "LICENSE", OUT / "LUCIDE_LICENSE.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
