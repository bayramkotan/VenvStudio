"""Qt's own locale: the standard buttons and the layout direction.

Two things on screen never came from our dictionary, so switching the
interface to Turkish left them in English (B268) or laid out the wrong way
round (B264):

* **The standard buttons.** ``QMessageBox.question`` builds its own Yes and
  No, ``QDialogButtonBox`` its own OK and Cancel. Qt asks its installed
  translators for those words, and VenvStudio installed none, so they stayed
  English next to a Turkish sentence. Shipping Qt's ``qtbase_<lang>.qm``
  would fix it for the languages Qt knows, but the frozen builds would have
  to carry those files and a language Qt does not know (Kurdish, say) would
  still come out English. Answering the lookups ourselves keeps every word
  on screen in one dictionary.

* **The layout direction.** Arabic text rendered correctly while the panels,
  buttons and tables stayed left-to-right, which is not how an Arabic window
  looks. ``QApplication.setLayoutDirection`` flips the whole tree in one
  call; Qt then mirrors layouts, alignment and scroll bars itself.

Both are applied in the same place, because both follow the language, and
both have to run again when the language changes mid-session.
"""

from src.utils.i18n import get_language, is_rtl, tr

# Qt asks for these in the "QPlatformTheme" context. The ampersand marks the
# keyboard mnemonic and is not part of the word, so it is stripped before the
# lookup; the spelling Qt uses differs between versions ("Close" and
# "&Close" both occur), which is the other reason to normalise rather than
# match the source text exactly.
_BUTTON_KEYS = {
    "ok": "qt.ok",
    "cancel": "qt.cancel",
    "yes": "qt.yes",
    "no": "qt.no",
    "close": "qt.close",
    "apply": "qt.apply",
    "reset": "qt.reset",
    "help": "qt.help",
    "save": "qt.save",
    "save all": "qt.save_all",
    "discard": "qt.discard",
    "don't save": "qt.discard",
    "open": "qt.open",
    "retry": "qt.retry",
    "ignore": "qt.ignore",
    "abort": "qt.abort",
    "yes to all": "qt.yes_to_all",
    "no to all": "qt.no_to_all",
    "restore defaults": "qt.restore_defaults",
}


def button_key(source_text: str) -> str:
    """The dictionary key for one of Qt's standard buttons, or "".

    Kept separate from the translator class so that it can be tested
    without a QApplication, which the test suite runs without.
    """
    cleaned = (source_text or "").replace("&", "").strip()
    return _BUTTON_KEYS.get(cleaned.lower(), "")


def _make_translator():
    """Build the translator. Imported lazily: this module is read by tests
    that run without PySide6 installed."""
    from PySide6.QtCore import QTranslator

    class _ButtonTranslator(QTranslator):
        def translate(self, context, source_text, disambiguation=None, n=-1):
            if context == "QPlatformTheme":
                key = button_key(source_text)
                if key:
                    text = tr(key)
                    # tr() hands the key back when it is missing; returning
                    # that would put "qt.ok" on the button.
                    if text and text != key:
                        return text
            # None, not "". An empty string is an answer -- "the translation
            # is nothing" -- and Qt drew it: from v1.6.128 the right-click
            # menus and every label of the file dialog were blank, in all
            # languages, English included.
            return None

    return _ButtonTranslator()


_installed = []


def apply_qt_locale(app=None, lang=None):
    """Point Qt's own strings and layout at the current language.

    Safe to call again: the previous translator is removed first, so a
    language change mid-session replaces it rather than stacking.
    """
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    app = app or QApplication.instance()
    if app is None:
        return False

    while _installed:
        try:
            app.removeTranslator(_installed.pop())
        except Exception:
            pass

    # Qt's own words -- Copy, Paste, "Look in:" -- come translated with
    # PySide6. Ours is installed after, so it is asked first.
    from PySide6.QtCore import QLibraryInfo, QTranslator
    code = lang or get_language()
    own = QTranslator()
    for name in {"pt": ("pt_PT", "pt_BR"), "zh": ("zh_CN",)}.get(code, (code,)):
        if code != "en" and own.load(
                "qtbase_" + name,
                QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(own)
            _installed.append(own)
            break

    translator = _make_translator()
    app.installTranslator(translator)
    _installed.append(translator)

    app.setLayoutDirection(
        Qt.RightToLeft if is_rtl(lang or get_language()) else Qt.LeftToRight
    )
    return True
