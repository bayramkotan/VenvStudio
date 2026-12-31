"""The interface's own icons (F60).

Buttons, tabs, menus and headings are marked with emoji inside strings that
exist in every language. The system drew each of them in its own colours: a
red cross next to a yellow folder next to a green dragon, none of them in the
theme, and different on every platform. This font draws the same characters
as line icons in the colour of the text beside them.

Built by tools/build_icon_font.py. An emoji the font does not have is drawn
by the system, as before.
"""
from __future__ import annotations

import logging
from pathlib import Path

FAMILY = "VenvStudio Icons"
FONT_FILE = Path(__file__).resolve().parent / "fonts" / "venvstudio-icons.ttf"

_log = logging.getLogger(__name__)
_installed = False


def draws_emoji() -> bool:
    """Whether emoji are drawn by this font rather than by the system's."""
    from PySide6.QtGui import QFontDatabase
    return install() and hasattr(QFontDatabase, "setApplicationEmojiFontFamilies")


def install() -> bool:
    """Make the icons available to the application. Once is enough."""
    global _installed
    if _installed:
        return True
    try:
        from PySide6.QtGui import QFontDatabase
        if QFontDatabase.addApplicationFont(str(FONT_FILE)) < 0:
            _log.warning(f"icon font not loaded: {FONT_FILE}")
            return False
        # Qt 6.9 and later sends emoji to a font of its own. Before that the
        # family list in the stylesheet is enough.
        choose = getattr(QFontDatabase, "setApplicationEmojiFontFamilies", None)
        if choose:
            choose([FAMILY])
        _installed = True
    except Exception as e:
        _log.warning(f"icon font not loaded: {e}")
    return _installed
