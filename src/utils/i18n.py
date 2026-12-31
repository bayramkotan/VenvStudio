"""
VenvStudio - Internationalization (i18n) System
Supports: en, tr, de, fr, es, pt, ru, zh, ja, ko, ar

Translation data lives in src/utils/i18n_data/<lang>.py (one dict per
language). This module keeps the public API (tr / set_language /
get_language) and assembles the combined TRANSLATIONS dict from them.
"""

from src.utils.i18n_data.en import TRANSLATIONS as _EN
from src.utils.i18n_data.tr import TRANSLATIONS as _TR
from src.utils.i18n_data.de import TRANSLATIONS as _DE
from src.utils.i18n_data.fr import TRANSLATIONS as _FR
from src.utils.i18n_data.es import TRANSLATIONS as _ES
from src.utils.i18n_data.pt import TRANSLATIONS as _PT
from src.utils.i18n_data.ru import TRANSLATIONS as _RU
from src.utils.i18n_data.zh import TRANSLATIONS as _ZH
from src.utils.i18n_data.ja import TRANSLATIONS as _JA
from src.utils.i18n_data.ko import TRANSLATIONS as _KO
from src.utils.i18n_data.ar import TRANSLATIONS as _AR

_current_lang = "en"


def set_language(lang_code: str):
    global _current_lang
    _current_lang = lang_code


def get_language() -> str:
    return _current_lang


# Languages whose interface is laid out right to left (B264). Arabic is the
# one VenvStudio ships today; the others are here so that adding them is a
# dictionary file and a line in LANGUAGES, with nothing to remember about
# the direction. Kurmanji Kurdish (ku) is written in the Latin alphabet and
# is deliberately NOT on this list -- only Sorani (ckb) is right to left.
RTL_LANGS = frozenset({"ar", "fa", "he", "ur", "ckb", "ps", "sd", "yi"})


def is_rtl(lang_code: str = "") -> bool:
    """True when the interface should be laid out right to left.

    Qt mirrors layouts, alignment and scroll bars itself once the
    application's layout direction is set; see src/gui/qt_locale.py. This
    lives here, next to the language, so that code without Qt -- the tests,
    the CLI -- can ask the same question.
    """
    return (lang_code or _current_lang) in RTL_LANGS


TRANSLATIONS = {
    "en": _EN,
    "tr": _TR,
    "de": _DE,
    "fr": _FR,
    "es": _ES,
    "pt": _PT,
    "ru": _RU,
    "zh": _ZH,
    "ja": _JA,
    "ko": _KO,
    "ar": _AR,
}


def tr(key: str) -> str:
    """Translate a key to the current language. Falls back to English."""
    lang_dict = TRANSLATIONS.get(_current_lang, TRANSLATIONS["en"])
    return lang_dict.get(key, TRANSLATIONS["en"].get(key, key))


def apply_saved_language(config, log=None) -> str:
    """Set the runtime language from the saved setting. Returns the code used.

    B261 (Bayram, 2026-12-11: "Hicbir sekilde dil degismedi"). Picking
    Turkish, saving, and restarting left every screen in English -- Learn
    included, with all 629 of its fields translated and sitting on disk.

    The reason was the one this file has now seen four times: src/main.py is
    a partial copy of the repository's main.py, and pyproject.toml points
    `vs` and `venvstudio` at src.main:main. main.py read config["language"]
    and called set_language; src/main.py never did. So _current_lang stayed
    "en" for the whole life of every pip-installed copy, tr() answered in
    English, and get_learn_categories(get_language()) asked for the English
    tree. Nothing was broken in the picker, in the config or in the
    translations -- the saved answer was simply never read.

    Which is why this is a function rather than two lines copied into the
    second launcher, exactly as B240 did for the cache policy: one place
    decides, every launcher calls it, and a test asserts that both of them
    do.

    An unknown code falls back to English instead of being handed on. tr()
    already tolerates one, but get_learn_categories would try to import
    src.utils.i18n_data.learn_<code>, and a config edited by hand should not
    be able to reach that.
    """
    try:
        lang = config.get("language", "en") or "en"
    except Exception:
        lang = "en"
    if lang not in TRANSLATIONS:
        if log is not None:
            try:
                log.warning(f"Unknown language {lang!r} in settings -- using en")
            except Exception:
                pass
        lang = "en"
    set_language(lang)
    if log is not None:
        try:
            log.info(f"Language: {lang}")
        except Exception:
            pass
    return lang


def catalog_text(description: str, lang: str = "") -> str:
    """A package description from the catalogue, in the interface's language.

    Keyed by the English sentence, so one that is reworded shows its new
    English until it is translated again rather than a stale translation.
    The commands do not use this: `vs search --json` is a contract.
    """
    lang = lang or _current_lang
    if lang == "en" or not description:
        return description
    try:
        from src.utils.data_files import load_catalog_translations
        return load_catalog_translations().get(lang, {}).get(
            description, description)
    except Exception:
        return description


def ui_text(text: str, **values) -> str:
    """A sentence written in place, in the interface's language.

    Keyed by the English sentence itself, like catalog_text. The hint panels
    and a few dialogs hold prose next to the commands it explains; giving
    each line an invented key would separate the two. A sentence with no
    translation is shown in English.
    """
    out = text
    if _current_lang != "en" and text:
        try:
            from src.utils.data_files import load_ui_text_translations
            out = load_ui_text_translations().get(text, {}).get(
                _current_lang, text)
        except Exception:
            out = text
    return out.format(**values) if values else out


def trd(table, prefix, key, fallback=""):
    """Translate a value that lives in a data table in constants.py.

    The tables hold prose -- preset descriptions, tooltips -- so they need
    translating like any label, but they are keyed by name rather than
    written at a call site. The dictionary key is "<prefix>.<name>", and
    the English table is the fallback, so a name added to constants.py
    without a translation still shows its English text rather than a blank.
    """
    _k = f"{prefix}.{key}"
    _v = TRANSLATIONS.get(_current_lang, {}).get(_k)
    if _v is None:
        _v = TRANSLATIONS["en"].get(_k)
    if _v is None:
        _v = table.get(key, fallback)
    return _v
