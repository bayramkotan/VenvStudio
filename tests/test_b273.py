"""B273 — a translated word is not an identifier.

Bayram, 2026-12-12, with a screenshot of an empty catalog: "Tum kategoriler
bos gelirken digerlerini secince birseyler cikiyor."

``QComboBox.addItem(label, data)`` takes two strings and only the first one
reaches the screen. The second is the identifier: it is what
``currentData()`` returns, what ``findData()`` looks for, and what goes into
the config file. N29's extractor could not tell the two apart, wrapped the
data argument in ``tr()`` as well, and test_n29 then held that in place by
demanding no English literal anywhere in the call.

In English nothing broke, because ``tr("filter_all")`` returns "all" and
``selected == "all"`` still matched. In Turkish it returns "tümü", the
comparison stopped matching, and the catalog came up empty — which is
exactly the screen he photographed. The same mistake sat in eight other
places: the console-log mode, the Jupyter working directory, the terminal
choice on all three platforms, the project layout flags, and the custom
terminal entries. Every one of them silently failed to persist in any
language but English.

These tests hold the distinction open: the label is translated, the data is
not.
"""
import ast
import pathlib
import re

import pytest

from src.utils import i18n

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"

LANGS = ["en", "tr", "de", "fr", "es", "pt", "ru", "zh", "ja", "ko", "ar"]

# addItem(label, data) / setItemData(index, value) / setData(role, value)
DATA_ARG = {"addItem": 1, "setItemData": 1, "setData": 1}


def _data_args_through_tr():
    """Every combo/item DATA argument that is built from tr()."""
    found = []
    for path in sorted(_SRC.rglob("*.py")):
        try:
            tree = ast.parse(path.read_bytes())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)):
                continue
            idx = DATA_ARG.get(node.func.attr)
            if idx is None or len(node.args) <= idx:
                continue
            source = ast.unparse(node.args[idx])
            if "tr(" in source and "str(" not in source:
                found.append(f"{path.name}:{node.lineno} {source[:60]}")
    return found


class TestIdentifiersAreNotTranslated:

    def test_no_combo_data_comes_from_the_dictionary(self):
        found = _data_args_through_tr()
        assert found == [], found

    def test_the_catalog_filter_is_the_literal_all(self):
        text = (_SRC / "gui" / "tab_builders.py").read_text(encoding="utf-8")
        assert 'addItem(tr("all_categories"), "all")' in text
        ops = (_SRC / "gui" / "package_ops.py").read_text(encoding="utf-8")
        # the reader side, unchanged, is what the writer side has to match
        assert 'selected == "all"' in ops

    @pytest.mark.parametrize("needle", [
        'addItem(tr("automatic_on_when_started_from_a"), "auto")',
        'addItem(tr("always_on"), "on")',
        'addItem(tr("always_off"), "off")',
    ])
    def test_the_console_log_modes_are_literals(self, needle):
        # The call is wrapped across two lines in the source, so compare
        # with the whitespace squeezed out rather than character for
        # character.
        text = (_SRC / "gui" / "settings_page.py").read_text(encoding="utf-8")
        flat = re.sub(r"\s+", "", text)
        assert re.sub(r"\s+", "", needle) in flat

    @pytest.mark.parametrize("needle", ['"home")', '"env")', '"custom")'])
    def test_the_jupyter_working_directory_is_a_literal(self, needle):
        text = (_SRC / "gui" / "settings_toolchain.py").read_text(encoding="utf-8")
        assert "jupyter_workdir_combo.addItem" in text
        block = text.split("jupyter_workdir_combo.addItem")
        assert any(needle in part[:120] for part in block[1:]), needle

    @pytest.mark.parametrize("needle", ['"powershell")', '"pwsh")', '"cmd")',
                                        '"git-bash")', '"terminal")',
                                        '"iterm2")', '"default")'])
    def test_the_terminal_ids_are_literals(self, needle):
        text = (_SRC / "gui" / "settings_toolchain.py").read_text(encoding="utf-8")
        assert needle in text, needle

    def test_the_terminal_ids_are_what_the_launcher_compares(self):
        # platform_utils is the reader; if these drift apart the terminal
        # silently falls back to the default one.
        text = (_ROOT / "src" / "utils" / "platform_utils.py").read_text(encoding="utf-8")
        for ident in ('"cmd"', '"pwsh"', '"git-bash"', '"iterm2"'):
            assert ident in text, ident

    @pytest.mark.parametrize("needle", ['"app")', '"lib")', '"src")',
                                        '"flat")', '"cli")', '"pyproject")',
                                        '"pdm-backend")', '"hatchling")',
                                        '"setuptools")', '"flit-core")'])
    def test_the_project_flags_are_literals(self, needle):
        # These go straight onto a command line: uv --app, poetry --src.
        text = (_SRC / "gui" / "project_dialog.py").read_text(encoding="utf-8")
        assert needle in text, needle

    def test_a_custom_terminal_is_keyed_by_its_own_name(self):
        text = (_SRC / "gui" / "settings_appearance.py").read_text(encoding="utf-8")
        assert '"custom:" + name' in text
        assert 'findData(f"custom:{name}")' in text


class TestTheCategoryNamesAreTranslated:

    def _catalog(self):
        from src.utils.constants import PACKAGE_CATALOG
        return PACKAGE_CATALOG

    def test_every_category_has_a_key(self):
        english = i18n.TRANSLATIONS["en"]
        missing = [c for c in self._catalog() if f"cat.{c}" not in english]
        assert missing == [], missing

    @pytest.mark.parametrize("code", LANGS)
    def test_every_language_has_all_of_them(self, code):
        table = i18n.TRANSLATIONS[code]
        missing = [c for c in self._catalog() if f"cat.{c}" not in table]
        assert missing == [], (code, missing[:3])

    @pytest.mark.parametrize("code", LANGS)
    def test_the_emoji_survives_translation(self, code):
        # The emoji is taken from the category's own name rather than
        # retyped, because a variation selector is easy to lose by hand.
        table = i18n.TRANSLATIONS[code]
        wrong = []
        for category in self._catalog():
            emoji = category.partition(" ")[0]
            if not table[f"cat.{category}"].startswith(emoji + " "):
                wrong.append(category)
        assert wrong == [], (code, wrong[:3])

    def test_turkish_actually_reads_turkish(self):
        before = i18n.get_language()
        try:
            i18n.set_language("tr")
            name = "\U0001f52c Data Exploration & Transformation"
            assert i18n.trd({}, "cat", name, name) != name
        finally:
            i18n.set_language(before)

    def test_the_label_is_translated_and_the_key_is_not(self):
        text = (_SRC / "gui" / "tab_builders.py").read_text(encoding="utf-8")
        assert 'trd({}, "cat", cat_name, cat_name),' in text
        assert "cat_name)" in text  # the data argument, still the raw key


class TestTheStarshipPresetsAreTranslated:
    """The prompt-preset descriptions are prose in a table in
    cli_tools_manager.py, keyed by the preset id -- the same shape as
    UI_TOOLTIPS, so they go through trd() too. Bayram's Turkish window was
    showing "Works without Nerd Font -- uses plain Unicode"."""

    def _presets(self):
        # Read the table out of the source rather than importing it:
        # cli_tools_manager subclasses QThread, and the suite also runs
        # without PySide6 (the same lesson as the CLI-tools test in N29).
        source = (_SRC / "core" / "cli_tools_manager.py").read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(source)):
            if (isinstance(node, ast.Assign)
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "STARSHIP_PRESETS"):
                return ast.literal_eval(node.value)
        raise AssertionError("STARSHIP_PRESETS bulunamadi")

    def test_every_preset_has_a_key(self):
        english = i18n.TRANSLATIONS["en"]
        missing = [p for p in self._presets()
                   if f"preset_desc.{p}" not in english]
        assert missing == [], missing

    @pytest.mark.parametrize("code", LANGS)
    def test_every_language_has_all_of_them(self, code):
        table = i18n.TRANSLATIONS[code]
        missing = [p for p in self._presets()
                   if f"preset_desc.{p}" not in table]
        assert missing == [], (code, missing)

    def test_the_english_matches_the_table_it_replaces(self):
        # If someone edits the table and not the dictionary, the card would
        # quietly show the old wording in English and the new one nowhere.
        english = i18n.TRANSLATIONS["en"]
        wrong = [p for p, text in self._presets().items()
                 if english[f"preset_desc.{p}"] != text]
        assert wrong == [], wrong

    def test_turkish_actually_reads_turkish(self):
        before = i18n.get_language()
        try:
            i18n.set_language("tr")
            out = i18n.trd({}, "preset_desc", "no-nerd-font", "x")
            assert "Nerd Font" in out and "Works without" not in out
        finally:
            i18n.set_language(before)

    def test_the_card_asks_the_dictionary(self):
        text = (_SRC / "gui" / "settings_appearance.py").read_text(encoding="utf-8")
        assert 'trd({}, "preset_desc", p, preset_descriptions[p])' in text
        assert 'trd({}, "preset_desc", key, _pd[key])' in text
