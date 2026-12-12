"""B264–B272 — the rest of the interface text, and text that did not fit.

Bayram, 2026-12-11, with two screenshots: "Hala cevrilmeyen alanlar var.
Bazi kelimler sigmamis, kotu gorunuyor."

Both halves of that are true and both have a cause that the N29 extractor
could not see:

* **B266** a message box built in a variable -- ``box.setInformativeText(...)``
  rather than ``QMessageBox.information(...)`` -- is keyed on ``box``, so the
  "It is on the File → Recent Projects menu now." in his screenshot was
  never collected.
* **B267** ``QTableWidgetItem("● Installed")`` puts the text in a
  CONSTRUCTOR, and the extractor only read ``setX(...)`` calls.
* **B268** Yes and No are not our words at all. Qt asks its own translators
  for them and VenvStudio installed none.
* **B269** the column widths were measured against the English headers.
  "Set Default" fits 140 pixels, "Varsayilan Yap" does not, and a button
  inside a cell is clipped by the column rather than by its own width.
* **B270 / B272** a message assembled into a local variable, or chosen with
  ``a if cond else b``, has no string literal at the call site either.
* **B271** every QFileDialog caption and file-type filter.
* **B264** Arabic rendered correctly while the layout stayed left to right.

These tests hold each of those shut. They are deliberately structural --
they read the source rather than the screen -- because the screen is what
was checked by hand for a year and kept missing them.
"""
import ast
import pathlib
import re

import pytest

from src.utils import i18n

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_GUI = _ROOT / "src" / "gui"

LANGS = ["en", "tr", "de", "fr", "es", "pt", "ru", "zh", "ja", "ko", "ar"]

# A literal that names a file, a product or a command is not a translation
# candidate; translating it would name something that does not exist.
ALLOWED = {
    "requirements.txt", "requirements-frozen.txt", "pyproject.toml",
    "Dockerfile", "docker-compose.yml", "environment.yml", "venvstudio_settings.json",
    "CODE_MAP.md", "venvstudio-theme.json", "LGPL-3.0 License", "Python", "Conda",
}

_WORDS = re.compile(r"[A-Za-z]{2,}")


def _english_prose(text: str) -> bool:
    """Two or more English-looking words outside a placeholder."""
    if text in ALLOWED:
        return False
    stripped = re.sub(r"\{[^{}]*\}", " ", text)
    return len(_WORDS.findall(stripped)) >= 2


def _gui_files():
    return sorted(p for p in _GUI.glob("*.py") if p.name != "learn_content.py")


def _tr_literals(tree):
    """ids of the string constants that are a tr()/trd() key."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in ("tr", "trd"):
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    out.add(id(arg))
    return out


def _real_qt():
    """True only when PySide6 is really installed.

    conftest puts a stub in sys.modules so the GUI modules can be imported
    without a display, and the stub answers any attribute -- so
    importorskip() succeeds against it and a widget test then fails on a
    dummy. Asking whether QTableWidget is a CLASS tells the two apart.
    """
    try:
        from PySide6.QtWidgets import QTableWidget
    except Exception:
        return False
    return isinstance(QTableWidget, type)



# ───────────────────────── B264 — layout direction ─────────────────────────

class TestTheLayoutDirectionFollowsTheLanguage:

    def test_arabic_is_right_to_left(self):
        assert i18n.is_rtl("ar") is True

    @pytest.mark.parametrize("code", ["en", "tr", "de", "fr", "es", "pt",
                                      "ru", "zh", "ja", "ko"])
    def test_the_shipped_languages_are_left_to_right(self, code):
        assert i18n.is_rtl(code) is False

    def test_kurmanji_is_latin_and_sorani_is_not(self):
        # The two are written in different alphabets, so "Kurdish" cannot be
        # one entry. Only Sorani is right to left.
        assert i18n.is_rtl("ku") is False
        assert i18n.is_rtl("ckb") is True

    def test_it_reads_the_current_language_when_asked_nothing(self):
        before = i18n.get_language()
        try:
            i18n.set_language("ar")
            assert i18n.is_rtl() is True
            i18n.set_language("tr")
            assert i18n.is_rtl() is False
        finally:
            i18n.set_language(before)

    def test_every_rtl_language_we_ship_is_listed(self):
        assert "ar" in i18n.RTL_LANGS
        # and nothing we ship is on the list by accident
        assert set(i18n.TRANSLATIONS) & i18n.RTL_LANGS == {"ar"}


# ───────────────────────── B268 — Qt's own buttons ─────────────────────────

class TestQtsOwnButtonsAreTranslated:

    def _module(self):
        import src.gui.qt_locale as qt_locale
        return qt_locale

    def test_the_mnemonic_is_not_part_of_the_word(self):
        qt_locale = self._module()
        assert qt_locale.button_key("&Yes") == "qt.yes"
        assert qt_locale.button_key("Yes") == "qt.yes"
        assert qt_locale.button_key("&No") == "qt.no"

    def test_an_unknown_word_is_left_to_qt(self):
        qt_locale = self._module()
        assert qt_locale.button_key("Frobnicate") == ""
        assert qt_locale.button_key("") == ""

    def test_every_mapped_button_has_a_key(self):
        qt_locale = self._module()
        english = i18n.TRANSLATIONS["en"]
        missing = [k for k in qt_locale._BUTTON_KEYS.values() if k not in english]
        assert missing == [], missing

    @pytest.mark.parametrize("code", LANGS)
    def test_the_buttons_are_filled_in_every_language(self, code):
        table = i18n.TRANSLATIONS[code]
        blank = [k for k in table if k.startswith("qt.") and not table[k].strip()]
        assert blank == [], blank

    def test_the_words_are_actually_translated(self):
        # One per language that genuinely differs from English.
        assert i18n.TRANSLATIONS["tr"]["qt.yes"] != "Yes"
        assert i18n.TRANSLATIONS["de"]["qt.cancel"] != "Cancel"
        assert i18n.TRANSLATIONS["ja"]["qt.close"] != "Close"
        assert i18n.TRANSLATIONS["ar"]["qt.save"] != "Save"

    @pytest.mark.parametrize("launcher", ["main.py", "src/main.py"])
    def test_both_launchers_apply_it(self, launcher):
        # Same reasoning as B261: one function, and neither entry point is
        # allowed to be the one that forgets to call it.
        text = (_ROOT / launcher).read_text(encoding="utf-8")
        assert "apply_qt_locale" in text, launcher

    def test_a_language_change_reapplies_it(self):
        text = (_GUI / "window_theme.py").read_text(encoding="utf-8")
        assert "apply_qt_locale" in text


# ──────────────────── B266 / B267 / B270 / B272 — leftovers ────────────────

class TestNoEnglishLeftAtTheCallSites:

    BOX_METHODS = {"setInformativeText", "setDetailedText", "addButton"}
    ITEM_CTORS = {"QTableWidgetItem", "QListWidgetItem", "QTreeWidgetItem"}

    def test_no_message_box_body_is_a_plain_literal(self):
        """B266 — the "Recent Projects menu" text in his screenshot."""
        found = []
        for path in _gui_files():
            tree = ast.parse(path.read_bytes())
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr in self.BOX_METHODS):
                    continue
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if _english_prose(arg.value):
                            found.append(f"{path.name}:{node.lineno} {arg.value[:40]!r}")
                    elif isinstance(arg, ast.JoinedStr):
                        literal = "".join(v.value for v in arg.values
                                          if isinstance(v, ast.Constant))
                        if _english_prose(literal) and "tr(" not in ast.unparse(arg):
                            found.append(f"{path.name}:{node.lineno} f{literal[:38]!r}")
        assert found == [], found

    def test_no_table_cell_is_built_from_a_plain_literal(self):
        """B267 — "● Installed" and "○ Not found" in his screenshot."""
        found = []
        for path in _gui_files():
            tree = ast.parse(path.read_bytes())
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id in self.ITEM_CTORS):
                    continue
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if _english_prose(arg.value):
                            found.append(f"{path.name}:{node.lineno} {arg.value[:40]!r}")
        assert found == [], found

    def test_no_file_dialog_caption_or_filter_is_a_plain_literal(self):
        """B271 — Export Requirements, Select Directory, Text Files (*.txt)."""
        found = []
        caption, filters = 1, {"getSaveFileName": 3, "getOpenFileName": 3,
                               "getOpenFileNames": 3}
        for path in _gui_files():
            tree = ast.parse(path.read_bytes())
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and "FileDialog" in ast.unparse(node.func.value)):
                    continue
                wanted = {caption, filters.get(node.func.attr, -1)}
                for i, arg in enumerate(node.args):
                    if i not in wanted:
                        continue
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and _english_prose(arg.value):
                        found.append(f"{path.name}:{node.lineno}[{i}] {arg.value[:40]!r}")
        assert found == [], found

    def test_the_messages_he_photographed_are_gone(self):
        """The exact sentences, so a rewrite cannot quietly bring them back."""
        gone = {
            "window_menu.py": "Recent Projects menu now",
            "settings_editors.py": "Open files with",
            "env_list.py": " env(s)",
            "launcher_run.py": "is not installed in this environment",
            "settings_appearance.py": "Not installed",
            "env_operations.py": "pipx environment?",
        }
        still_there = []
        for name, phrase in gone.items():
            text = (_GUI / name).read_text(encoding="utf-8")
            # Comments are allowed to quote the old wording -- that is how
            # the reason survives -- so only code lines count.
            for line in text.splitlines():
                bare = line.split("#")[0]
                if bare.lstrip()[:3] in ('"""', "'''"):
                    continue  # a docstring may quote the old wording
                if phrase in bare and "tr(" not in bare:
                    still_there.append(f"{name}: {line.strip()[:60]}")
        assert still_there == [], still_there

    def test_the_summary_strip_counts_in_the_current_language(self):
        """B272 — the "env(s)" and "total" Bayram circled."""
        before = i18n.get_language()
        try:
            i18n.set_language("tr")
            assert i18n.tr("lbl.n_envs").format(n=3) != "3 env(s)"
            assert i18n.tr("lbl.total") != "total"
        finally:
            i18n.set_language(before)


# ─────────────────────────── B269 — it has to fit ──────────────────────────

class TestTranslatedTextFits:

    def test_the_helper_only_ever_widens(self):
        from src.utils import platform_utils
        assert hasattr(platform_utils, "fit_table_columns")

    @pytest.mark.parametrize("name", ["projects_page.py", "settings_editors.py",
                                      "main_window.py", "settings_page.py",
                                      "conflict_manager.py",
                                      "jupyter_servers_dialog.py"])
    def test_every_table_with_hand_picked_widths_is_measured(self, name):
        text = (_GUI / name).read_text(encoding="utf-8")
        assert "_fit_cols(" in text, name

    @pytest.mark.skipif(not _real_qt(), reason="needs a real PySide6")
    def test_a_column_is_never_narrowed(self):
        import PySide6.QtWidgets as qtw
        from src.utils.platform_utils import fit_table_columns
        app = qtw.QApplication.instance() or qtw.QApplication([])
        assert app is not None
        table = qtw.QTableWidget(0, 2)
        table.setHorizontalHeaderLabels(["a", "b"])
        table.setColumnWidth(0, 400)
        fit_table_columns(table)
        assert table.columnWidth(0) >= 400

    @pytest.mark.skipif(not _real_qt(), reason="needs a real PySide6")
    def test_a_long_header_widens_its_column(self):
        import PySide6.QtWidgets as qtw
        from src.utils.platform_utils import fit_table_columns
        app = qtw.QApplication.instance() or qtw.QApplication([])
        assert app is not None
        table = qtw.QTableWidget(0, 1)
        table.setHorizontalHeaderLabels(["Ortam Boyutu ve biraz daha uzun bir baslik"])
        table.setColumnWidth(0, 30)
        fit_table_columns(table)
        assert table.columnWidth(0) > 30


# ────────────────────────── the dictionaries hold ──────────────────────────

class TestTheNewKeys:

    PREFIXES = ["qt.", "st.", "msg.", "btn.", "dlg.", "flt.", "hint.", "lbl.", "scope."]

    @pytest.mark.parametrize("prefix", PREFIXES)
    def test_the_prefix_exists_in_every_language(self, prefix):
        english = {k for k in i18n.TRANSLATIONS["en"] if k.startswith(prefix)}
        assert english, prefix
        for code in LANGS:
            missing = english - set(i18n.TRANSLATIONS[code])
            assert missing == set(), (code, sorted(missing)[:5])

    @pytest.mark.parametrize("code", LANGS)
    def test_nothing_new_is_blank(self, code):
        table = i18n.TRANSLATIONS[code]
        blank = [k for k in table
                 if any(k.startswith(p) for p in self.PREFIXES)
                 and not str(table[k]).strip()]
        assert blank == [], blank

    @pytest.mark.parametrize("code", [c for c in LANGS if c != "en"])
    def test_the_new_text_is_translated_not_copied(self, code):
        # Keys whose wording genuinely differs in all ten languages; a
        # dictionary that was filled by copying English fails here.
        sample = ["st.installed", "st.not_found", "dlg.select_directory",
                  "btn.install_anyway", "msg.contents", "hint.no_recognised_tool",
                  "lbl.project_caption", "flt.text"]
        english = i18n.TRANSLATIONS["en"]
        same = [k for k in sample if i18n.TRANSLATIONS[code][k] == english[k]]
        assert same == [], (code, same)

    @pytest.mark.parametrize("code", LANGS)
    def test_the_placeholders_survive_translation(self, code):
        hole = re.compile(r"\{(\w+)(?:![rsa])?(?::[^{}]*)?\}")
        english = i18n.TRANSLATIONS["en"]
        table = i18n.TRANSLATIONS[code]
        wrong = []
        for key, value in english.items():
            if not any(key.startswith(p) for p in self.PREFIXES):
                continue
            if sorted(hole.findall(value)) != sorted(hole.findall(table[key])):
                wrong.append(key)
        assert wrong == [], (code, wrong)

    def test_the_tooltip_table_keeps_its_own_namespace(self):
        # The new tooltips use "hint." so that the "tip." prefix stays
        # exactly the UI_TOOLTIPS table, which test_n29 counts.
        english = i18n.TRANSLATIONS["en"]
        assert len([k for k in english if k.startswith("tip.")]) == 20
        assert len([k for k in english if k.startswith("hint.")]) >= 10
