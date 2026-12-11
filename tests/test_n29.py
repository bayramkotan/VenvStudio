"""N29 phase 1 — the interface chrome goes through tr().

Bayram, 2026-12-11: "Turkce cevirdim ama hersey Turkce olmamis mesela
(Learn, Tools,.... gibi kalmis) diger diller de oyledir muhtemelen."

He was right, and the reason was not the translations. Learn and Projects
were built as SidebarButton("Learn", ...) right next to
SidebarButton(tr("environments"), ...), and the Tools menu as
addMenu("Tools") right next to addMenu(tr("view")). The dictionaries were
never asked.

Measured before this change: 68 distinct keys reached tr() from 107 call
sites, against 1,617 user-visible English literals in src/gui. This phase
routes the permanently visible chrome -- menu bar, sidebar, context menus,
tab bars, status line, the Learn page's own buttons, the package dialogs --
and that is what these tests hold in place. The rest (Settings help text,
the big dialogs) is phase 2 and is deliberately NOT asserted here.
"""
import ast
import pathlib
import re

import pytest

from src.utils import i18n

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_GUI = _ROOT / "src" / "gui"

# the files this phase covers
CHROME = ["main_window.py", "window_menu.py", "package_panel.py",
          "tab_builders.py", "env_list.py", "learn_page.py",
          "quicklaunch.py", "env_state.py", "package_misc.py"]

# Qt calls whose first string argument is read by a person
UI_CALLS = {
    "QLabel", "QPushButton", "QCheckBox", "QGroupBox", "QAction",
    "QToolButton", "QRadioButton", "SidebarButton", "setText", "setToolTip",
    "setWindowTitle", "setPlaceholderText", "setTitle", "addItem", "addTab",
    "addMenu", "addAction", "setHeaderLabels", "setHorizontalHeaderLabels",
    "showMessage", "setTabText",
}

# a literal that is a file name, a package name or a bare version is not a
# translation candidate -- translating it would name a file that does not
# exist
ALLOWED_LITERALS = {
    "requirements.txt", "requirements-frozen.txt", "pyproject.toml",
    "Dockerfile", "docker-compose.yml", "JSON", "environment.yml (Conda)",
    "python", "PyPI", "LGPL-3.0 License",
}

_HOLE = re.compile(r"\{(\w+)\}")
_WORD = re.compile(r"[A-Za-z]{3}")
_SPLIT = re.compile(r"^([^\w&(]*)\s*(.*?)\s*$", re.S)


def _visible_literals(name):
    """Plain English literals still handed to a Qt call in this file."""
    src = (_GUI / name).read_text(encoding="utf-8")
    out = []
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        fname = (f.attr if isinstance(f, ast.Attribute)
                 else f.id if isinstance(f, ast.Name) else None)
        if fname not in UI_CALLS:
            continue
        for a in node.args:
            if not (isinstance(a, ast.Constant) and isinstance(a.value, str)):
                continue
            s = a.value
            if "\n" in s or "<" in s:
                continue                      # multi-line and HTML: phase 2
            text = _SPLIT.match(s).group(2)
            if (len(text) < 3 or not _WORD.search(text)
                    or text in ALLOWED_LITERALS
                    or text.startswith(("#", "http"))):
                continue
            out.append((a.lineno, text))
    return out


class TestTheChromeIsTranslatable:

    @pytest.mark.parametrize("name", CHROME)
    def test_no_english_literal_is_left_in_it(self, name):
        left = _visible_literals(name)
        assert not left, (
            f"{name}: {len(left)} metin hala koda gomulu -> "
            f"{left[:5]}")

    def test_the_sidebar_does_not_hard_code_its_labels(self):
        """The exact two he saw: Learn and Projects."""
        src = (_GUI / "main_window.py").read_text(encoding="utf-8")
        assert 'SidebarButton("Learn"' not in src
        assert 'SidebarButton("Projects"' not in src
        assert 'SidebarButton(tr("nav_learn")' in src
        assert 'SidebarButton(tr("projects")' in src

    def test_the_tools_menu_does_not_hard_code_its_name(self):
        src = (_GUI / "window_menu.py").read_text(encoding="utf-8")
        assert 'addMenu("Tools")' not in src
        assert 'addMenu(tr("menu_tools"))' in src


class TestTheDictionaries:

    def test_every_language_has_the_same_keys(self):
        sets = {code: set(d) for code, d in i18n.TRANSLATIONS.items()}
        base = sets["en"]
        for lang, keys in sets.items():
            assert keys == base, (
                f"{lang}: eksik {sorted(base - keys)[:5]} "
                f"fazla {sorted(keys - base)[:5]}")

    def test_there_are_eleven_of_them(self):
        assert set(i18n.TRANSLATIONS) == {
            "en", "tr", "de", "fr", "es", "pt", "ru", "zh", "ja", "ko", "ar"}

    @pytest.mark.parametrize("lang", sorted(set(i18n.TRANSLATIONS) - {"en"}))
    def test_the_placeholders_match_english(self, lang):
        """A dropped brace is a KeyError at runtime, not a typo on screen."""
        en = i18n.TRANSLATIONS["en"]
        other = i18n.TRANSLATIONS[lang]
        for k, v in en.items():
            assert set(_HOLE.findall(v)) == set(_HOLE.findall(other[k])), (
                f"{lang}: {k} -> {other[k]!r}")

    @pytest.mark.parametrize("lang", sorted(set(i18n.TRANSLATIONS) - {"en"}))
    def test_nothing_formats_into_a_crash(self, lang):
        """Every value survives .format with its own placeholders."""
        for k, v in i18n.TRANSLATIONS[lang].items():
            holes = set(_HOLE.findall(v))
            v.format(**{h: "x" for h in holes})

    def test_every_key_used_in_the_gui_exists(self):
        """tr('uninstall') was used by two buttons and existed nowhere, so
        both of them carried the workaround
            tr('uninstall') if tr('uninstall') != 'uninstall' else 'Uninstall'
        and read English in every language."""
        used = set()
        for p in sorted(_GUI.rglob("*.py")):
            used |= set(re.findall(r"tr\(['\"]([a-z0-9_]+)['\"]\)",
                                   p.read_text(encoding="utf-8")))
        missing = sorted(used - set(i18n.TRANSLATIONS["en"]))
        assert not missing, f"sozlukte olmayan anahtarlar: {missing}"

    def test_the_uninstall_workaround_is_gone(self):
        for name in ("tab_builders.py", "launcher_ui.py"):
            src = (_GUI / name).read_text(encoding="utf-8")
            assert "!= 'uninstall'" not in src


class TestItActuallyShowsUp:
    """The dictionaries being right is not the same as the screen being
    right, so this goes through tr() the way a widget does."""

    @pytest.fixture(autouse=True)
    def _restore(self):
        before = i18n.get_language()
        yield
        i18n.set_language(before)

    @pytest.mark.parametrize("lang", sorted(set(i18n.TRANSLATIONS) - {"en"}))
    @pytest.mark.parametrize("key", ["nav_learn", "menu_tools", "projects",
                                     "open_folder", "make_default",
                                     "copy_to_clipboard", "uninstall"])
    def test_a_chrome_key_differs_from_english(self, lang, key):
        i18n.set_language("en")
        en = i18n.tr(key)
        i18n.set_language(lang)
        assert i18n.tr(key) != en
