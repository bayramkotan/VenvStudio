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
import datetime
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

# A hole can carry a conversion and a format spec -- {total_loc:,},
# {cutoff:%d.%m.%Y}, {text!r} -- and the NAME is what .format() needs. A
# pattern that stopped at the closing brace matched none of those, so the
# format test called .format() without them and raised KeyError.
_HOLE = re.compile(r"\{(\w+)(?:![rsa])?(?::[^{}]*)?\}")
_SPEC = re.compile(r"\{(\w+)(?:![rsa])?(?::([^{}]*))?\}")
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
        for i, a in enumerate(node.args):
            # B273: addItem(LABEL, DATA) -- the second argument never
            # reaches the screen. It is the identifier the code and the
            # config file compare against ("all", "home", "pwsh"), and
            # this test demanding a tr() call on it is what pushed those
            # identifiers through the dictionary in the first place. In
            # Turkish "all" became "tumu", selected == "all" stopped
            # matching, and the catalog came up empty.
            if fname in ("addItem", "setItemData", "setData") and i >= 1:
                continue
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
        """Every value survives .format with its own placeholders.

        The argument has to suit the format spec the value asks for: a
        string cannot take ',' and a number cannot take '%d.%m.%Y', and
        either mismatch is a crash on screen rather than a typo."""
        for k, v in i18n.TRANSLATIONS[lang].items():
            args = {}
            for name, spec in _SPEC.findall(v):
                if "%" in spec:
                    args[name] = datetime.datetime(2026, 12, 11)
                elif spec and re.search(r"[,bcdeEfFgGnoxX%]", spec):
                    args[name] = 1234
                else:
                    args[name] = "x"
            v.format(**args)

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


# ══════════════════════════════════════════════════════════════════════
# N29 phase 2 — "Bunlar sadece baktiklarim. Bakmadigim cok yer var"
#
# Phase 1 did the chrome: the menus, the sidebar, the tab strip. The
# screenshots that came back showed the rest -- the env table's own
# headers, the whole Projects page, most of Settings, the preset cards,
# "89 packages installed", "Environment:". 1,376 call sites across 39
# files, plus the three data tables in constants.py, which are prose on
# screen and were as English as the widgets were.
# ══════════════════════════════════════════════════════════════════════

_DATA_PREFIXES = ("tip.", "preset.", "launch.")


class TestPhaseTwoReachedEveryFile:

    def test_every_gui_file_that_shows_text_asks_the_dictionary(self):
        """A file with Qt text calls and no tr() is a file phase 2
        missed, and its screen stays English in all eleven languages."""
        silent = []
        for p in sorted(_GUI.glob("*.py")):
            src = p.read_text(encoding="utf-8")
            if not re.search(r"\b(setText|setToolTip|setWindowTitle|"
                             r"QLabel|QPushButton|QCheckBox)\s*\(", src):
                continue
            if "tr(" not in src:
                silent.append(p.name)
        assert not silent, f"tr() hic kullanilmayan dosyalar: {silent}"

    def test_the_dictionaries_carry_both_phases(self):
        """Phase 1 added 115 keys on top of 126; phase 2 adds 991 more."""
        en = i18n.TRANSLATIONS["en"]
        assert len(en) >= 1232, len(en)
        for lang in i18n.TRANSLATIONS:
            assert set(i18n.TRANSLATIONS[lang]) == set(en), lang

    def test_no_value_is_blank(self):
        for lang, d in i18n.TRANSLATIONS.items():
            blank = sorted(k for k, v in d.items()
                           if not isinstance(v, str) or not v.strip())
            assert not blank, f"{lang}: {blank[:5]}"


class TestTheDataTablesGoThroughTrd:
    """UI_TOOLTIPS, PRESET_DESCRIPTIONS and LAUNCHER_TOOLTIPS are keyed by
    name rather than written at a call site, so they could not be swapped
    for tr(...) -- they go through trd(), with the English table as the
    fallback so a name added to constants.py without a translation still
    shows its English text rather than a blank."""

    def test_trd_exists_and_falls_back_to_the_table(self):
        assert hasattr(i18n, "trd")
        table = {"only_in_the_table": "Table text"}
        assert i18n.trd(table, "tip", "only_in_the_table") == "Table text"
        assert i18n.trd({}, "tip", "nothing_anywhere", "fb") == "fb"

    def test_trd_prefers_the_dictionary(self):
        before = i18n.get_language()
        try:
            i18n.set_language("tr")
            key = "sidebar_settings"
            out = i18n.trd({key: "English"}, "tip", key)
            assert out != "English"
            assert out == i18n.TRANSLATIONS["tr"]["tip." + key]
        finally:
            i18n.set_language(before)

    def test_the_three_tables_are_no_longer_read_directly(self):
        """A surviving UI_TOOLTIPS.get( is a tooltip that stayed English."""
        for p in sorted(_GUI.glob("*.py")):
            src = p.read_text(encoding="utf-8")
            for table in ("UI_TOOLTIPS", "PRESET_DESCRIPTIONS",
                          "LAUNCHER_TOOLTIPS"):
                assert f"{table}.get(" not in src, f"{p.name}: {table}"

    @pytest.mark.parametrize("prefix,count", [("tip.", 20), ("preset.", 47),
                                              ("launch.", 26)])
    def test_every_table_entry_has_a_key(self, prefix, count):
        en = i18n.TRANSLATIONS["en"]
        keys = [k for k in en if k.startswith(prefix)]
        assert len(keys) == count, len(keys)

    def test_the_table_keys_cover_constants(self):
        """A name in constants.py with no key would fall back to English
        for ever, silently."""
        from src.utils import constants as C
        en = i18n.TRANSLATIONS["en"]
        for prefix, table in (("tip", C.UI_TOOLTIPS),
                              ("preset", C.PRESET_DESCRIPTIONS),
                              ("launch", C.LAUNCHER_TOOLTIPS)):
            missing = [n for n in table if f"{prefix}.{n}" not in en]
            assert not missing, f"{prefix}: {missing[:5]}"


class TestTheNewTextIsTranslatedNotCopied:

    @pytest.fixture(autouse=True)
    def _restore(self):
        before = i18n.get_language()
        yield
        i18n.set_language(before)

    @pytest.mark.parametrize("lang", sorted(set(i18n.TRANSLATIONS) - {"en"}))
    @pytest.mark.parametrize("key", [
        # Words that are spelled the same in French or German -- Type,
        # Source, Version, Description, Diagnostics -- are left out on
        # purpose: they are correct translations, not missed ones.
        "path", "size", "created", "default",                 # env table
        "project", "tool", "required",                        # Projects
        "packages_installed", "environment_2",                # the counters
        "themes", "open_log_folder", "export_settings",       # Settings
        "tip.sidebar_settings", "preset.🧪 Testing Suite",    # the tables
        "launch.jupyterlab",
    ])
    def test_it_differs_from_english(self, lang, key):
        i18n.set_language("en")
        en = i18n.tr(key)
        i18n.set_language(lang)
        assert i18n.tr(key) != en, f"{lang}: {key}"

    @pytest.mark.parametrize("lang", sorted(set(i18n.TRANSLATIONS) - {"en"}))
    def test_almost_nothing_is_left_in_english(self, lang):
        """Some values are the same in both languages on purpose -- 'URL:',
        'Filter:', a format string like '{en}  [env]  {pyx}'. A hundred of
        them would mean a chunk of the file was copied instead."""
        en = i18n.TRANSLATIONS["en"]
        same = [k for k, v in i18n.TRANSLATIONS[lang].items()
                if v == en[k] and len(en[k]) > 12]
        assert len(same) < 40, f"{lang}: {len(same)} -> {same[:10]}"


# ══════════════════════════════════════════════════════════════════════
# N29 phase 2b/2c — what a headless render still showed in English
#
# extract.py keys a string by the Qt call it is handed to, so three
# families slipped past it: strings given to a helper that builds the
# widget later (_make_group_title_row, _make_row), QFormLayout's
# addRow("Type:", ...), which has no widget call at all, and two more
# data tables -- the 45 launch-card descriptions and the terminal / CLI
# tool descriptions.
# ══════════════════════════════════════════════════════════════════════

class TestTheHelperAndFormStrings:

    def test_the_settings_sections_describe_themselves_from_the_dict(self):
        src = (_GUI / "settings_page.py").read_text(encoding="utf-8")
        for key in ("settings_appearance_desc", "settings_language_desc",
                    "settings_python_desc", "settings_paths_desc",
                    "settings_general_desc", "reset_appearance",
                    "reset_language", "reset_general", "spacing"):
            assert f'tr("{key}")' in src, key
        assert "Control the visual look of VenvStudio" not in src
        assert "Miscellaneous behaviour settings" not in src

    def test_the_theme_row_no_longer_doubles_its_colon(self):
        """`_make_row(f"{tr('theme')}:", ...)` printed "Theme::", because
        the value already ends with one."""
        src = (_GUI / "settings_page.py").read_text(encoding="utf-8")
        assert "f\"{tr('theme')}:\"" not in src
        assert i18n.TRANSLATIONS["en"]["theme"].endswith(":")

    def test_no_addrow_label_is_a_plain_english_literal(self):
        import ast
        bad = []
        for p in sorted(_GUI.glob("*.py")):
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                f = node.func
                name = (f.attr if isinstance(f, ast.Attribute)
                        else getattr(f, "id", ""))
                if name != "addRow":
                    continue
                for a in node.args:
                    if (isinstance(a, ast.Constant)
                            and isinstance(a.value, str)
                            and _WORD.search(a.value)
                            # Python: and Conda: are product names; the
                            # colon is the only translatable part and it
                            # is the same in all eleven languages.
                            and a.value.strip(" :") not in ("Python", "Conda")):
                        bad.append(f"{p.name}:{a.lineno} {a.value!r}")
        assert not bad, bad

    def test_the_font_rows_come_from_the_dictionary(self):
        src = (_GUI / "settings_page.py").read_text(encoding="utf-8")
        for key in ("font_headings", "font_headings_hint", "font_ui",
                    "font_ui_hint", "font_details", "font_details_hint"):
            assert f'tr("{key}")' in src, key


class TestTheLaunchCardsAndToolCards:

    def test_every_launch_card_description_has_a_key(self):
        """The card's own icon_key is the dictionary key, so a new card
        cannot be added without one being noticed."""
        import ast
        src = (_GUI / "launcher_ui.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        found = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Dict):
                keys = [k.value for k in n.keys
                        if isinstance(k, ast.Constant)]
                if "desc" in keys and "icon_key" in keys:
                    d = {k.value: v for k, v in zip(n.keys, n.values)
                         if isinstance(k, ast.Constant)}
                    ik = d["icon_key"]
                    if isinstance(ik, ast.Constant):
                        found[ik.value] = True
        assert len(found) >= 45, len(found)
        en = i18n.TRANSLATIONS["en"]
        missing = sorted(k for k in found if f"app.{k}" not in en)
        assert not missing, missing

    def test_the_card_reads_the_dictionary_not_the_table(self):
        src = (_GUI / "launcher_ui.py").read_text(encoding="utf-8")
        assert 'QLabel(app_def["desc"])' not in src
        assert 'trd({}, "app"' in src

    def test_the_terminal_and_cli_tools_have_keys(self):
        # Read the file rather than import it: the module subclasses
        # QThread, so importing it needs real PySide6 and this test is
        # about the table, not about Qt.
        en = i18n.TRANSLATIONS["en"]
        src = (_GUI.parent / "core" / "cli_tools_manager.py").read_text(
            encoding="utf-8")
        import ast
        ids = []
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Dict):
                d = {k.value: v for k, v in zip(n.keys, n.values)
                     if isinstance(k, ast.Constant)}
                if "desc" in d:
                    for field in ("name", "pip"):
                        v = d.get(field)
                        if isinstance(v, ast.Constant):
                            ids.append(v.value)
                            break
        assert ids, "desc tasiyan arac bulunamadi"
        missing = sorted(i for i in ids if f"tool.{i}" not in en)
        assert not missing, missing

    @pytest.mark.parametrize("lang", sorted(set(i18n.TRANSLATIONS) - {"en"}))
    def test_the_descriptions_are_translated(self, lang):
        en = i18n.TRANSLATIONS["en"]
        other = i18n.TRANSLATIONS[lang]
        for key in ("app.jupyterlab", "app.dash", "app.ollama",
                    "tool.WezTerm", "tool.rich", "tool.starship"):
            assert other[key] != en[key], f"{lang}: {key}"
