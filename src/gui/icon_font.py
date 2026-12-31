"""The interface's own icons (F60, F67).

Buttons, tabs, menus and headings are marked with emoji inside strings that
exist in every language. The system would draw each in its own style, and
differently on every platform. These fonts draw the same characters as one
family of icons: a coloured line around a lighter body.

There is a set of colours for dark windows and one for light; `use()` picks.
The third font has no colours and draws in the colour of the text. That is
for buttons filled with a colour, where a coloured icon could not be seen:
`plain()` marks the text for it.

Built by tools/build_icon_font.py. An emoji the fonts do not have is drawn
by the system.
"""
from __future__ import annotations

import logging
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "fonts"
DARK, LIGHT, LINE = (f"VenvStudio Icons {n}" for n in ("Dark", "Light", "Line"))
FILES = {DARK: "venvstudio-icons-dark.ttf", LIGHT: "venvstudio-icons-light.ttf",
         LINE: "venvstudio-icons-line.ttf"}

_log = logging.getLogger(__name__)
_installed = False


def draws_emoji() -> bool:
    """Whether emoji are drawn by these fonts rather than by the system's."""
    from PySide6.QtGui import QFontDatabase
    return install() and hasattr(QFontDatabase, "setApplicationEmojiFontFamilies")


def install() -> bool:
    """Make the icons available to the application. Once is enough."""
    global _installed
    if _installed:
        return True
    try:
        from PySide6.QtGui import QFontDatabase
        for file in FILES.values():
            if QFontDatabase.addApplicationFont(str(FOLDER / file)) < 0:
                _log.warning(f"icon font not loaded: {FOLDER / file}")
                return False
        _installed = True
    except Exception as e:
        _log.warning(f"icon font not loaded: {e}")
    return _installed


def use(light: bool) -> None:
    """The colours for a light or a dark window.

    Qt 6.9 and later sends emoji to a font of its own. Before that the family
    list in the stylesheet finds the plain icons.
    """
    if not install():
        return
    from PySide6.QtGui import QFontDatabase
    choose = getattr(QFontDatabase, "setApplicationEmojiFontFamilies", None)
    if choose:
        choose([LIGHT if light else DARK])


def plain(text: str) -> str:
    """The same text with its icons in the text's own colour."""
    out = []
    for char in text.replace("\ufe0f", ""):
        out.append(char)
        if ord(char) >= 0x1F000 or 0x2300 <= ord(char) <= 0x2BFF or char == "\u2139":
            out.append("\ufe0e")
    return "".join(out)
