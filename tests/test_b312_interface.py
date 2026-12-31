"""F60 - F66 and B312 - B318: the new look, and what was found under it."""
import ast
import os
import re
import sys
import time
from pathlib import Path

import pytest

from src.utils import i18n
from src.utils.data_files import load_ui_text_translations

ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / "src" / "gui"
OTHERS = [c for c in i18n.TRANSLATIONS if c != "en"]


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
    import PySide6
    if not isinstance(getattr(PySide6, "__file__", None), str):
        pytest.skip("needs the real Qt, not conftest's stand-in")
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def language():
    before = i18n.get_language()
    yield i18n.set_language
    i18n.set_language(before)


def _parsed():
    for path in sorted(GUI.glob("*.py")):
        yield path, ast.parse(path.read_text(encoding="utf-8"))


# ── text ────────────────────────────────────────────────────────────────

def test_every_sentence_is_in_every_language_with_its_values():
    fields = re.compile(r"\{\w+\}")
    for english, table in load_ui_text_translations().items():
        assert sorted(table) == sorted(OTHERS), english
        for code, text in table.items():
            assert text.strip(), (english, code)
            assert sorted(fields.findall(text)) == sorted(fields.findall(english)), (english, code)


def test_every_sentence_the_window_asks_for_is_known():
    """A reworded sentence would quietly go back to English."""
    known, missing = load_ui_text_translations(), []
    notes = {"_nt", "_note", "_ttl", "_title"}
    for path, tree in _parsed():
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "id", "")
            if name == "ui_text":
                wanted = node.args[:1]
            elif name in notes and path.name in (
                    "main_window.py", "env_dialog.py", "env_dialog_ui.py", "env_dialog_create.py"):
                wanted = node.args[:2]
            else:
                continue
            for arg in wanted:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and " " in arg.value and arg.value not in known
                        and arg.value not in ("Python venv", "Conda (micromamba)")):
                    missing.append((path.name, node.lineno, arg.value))
    assert not missing


def test_ui_text_fills_in_and_falls_back(language):
    language("tr")
    assert i18n.ui_text("Clone env '{name}'", name="ml") == "'ml' ortamını kopyala"
    assert i18n.ui_text("No such sentence {n}", n=1) == "No such sentence 1"
    language("en")
    assert i18n.ui_text("Clone env '{name}'", name="ml") == "Clone env 'ml'"


def test_a_placeholder_in_a_command_is_drawn():
    """"<new_path>" went into the page as a tag, and the command that was
    being taught had no target."""
    from src.gui.styles import cmd_html, get_colors
    html = cmd_html(get_colors("dark-venvstudio"))
    line = html["line"](html["cmd"]("cp") + " " + html["arg"]("<new_path>/bin") + html["ph"]("<n>"))
    assert "&lt;new_path>/bin" in line and "&lt;n>" in line
    assert line.count("<span") == 3


# ── Qt's own words (B312) ───────────────────────────────────────────────

@pytest.mark.parametrize("code", ["en", "tr", "de", "zh", "pt", "ar"])
def test_qt_keeps_its_own_words(app, code, language):
    from PySide6.QtCore import QCoreApplication, Qt
    from src.gui.qt_locale import apply_qt_locale
    language(code)
    apply_qt_locale(app, code)
    try:
        copy = QCoreApplication.translate("QWidgetTextControl", "&Copy")
        assert copy, "the right-click menu is blank"
        assert (copy == "&Copy") is (code == "en")
        assert app.layoutDirection() == (Qt.RightToLeft if code == "ar" else Qt.LeftToRight)
    finally:
        apply_qt_locale(app, "en")


# ── right to left ───────────────────────────────────────────────────────

def test_a_row_can_be_selected_right_to_left(app):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QTableWidgetItem
    from src.gui.widgets import RowTable
    table = RowTable(3, 2)
    table.setSelectionBehavior(table.SelectionBehavior.SelectRows)
    for row in range(3):
        table.setItem(row, 0, QTableWidgetItem(str(row)))
    for direction in (Qt.LeftToRight, Qt.RightToLeft):
        table.setLayoutDirection(direction)
        table.clearSelection()
        table.selectRow(2)
        assert [i.row() for i in table.selectionModel().selectedRows()] == [2]


def test_the_bar_starts_at_the_reading_side(app):
    from PySide6.QtCore import Qt
    from src.gui.disk_ribbon import DiskRibbon
    bar = DiskRibbon()
    bar.resize(400, 18)
    bar._items = [("big", 900.0, "venv"), ("small", 100.0, "uv")]
    left = [p[0].left() for p in bar.pieces()]
    bar.setLayoutDirection(Qt.RightToLeft)
    right = [p[0].left() for p in bar.pieces()]
    assert left[0] < left[1] and right[0] > right[1]


# ── the bar and the search ──────────────────────────────────────────────

def test_shares_fill_the_bar_and_keep_the_small_visible():
    from src.gui.disk_ribbon import shares
    widths = shares([1e9, 5e8, 10], 500)
    assert sum(widths) + 2 * 2 == pytest.approx(500, abs=1)
    assert widths[2] >= 5 and widths[0] > widths[1] > widths[2]
    assert shares([], 500) == []


@pytest.mark.parametrize("text", ["0 B", "512 B", "1.5 KB", "82.4 MB", "3.2 GB"])
def test_sizes_go_there_and_back(text):
    from src.gui.disk_ribbon import size_bytes, size_text
    assert size_bytes(size_text(size_bytes(text))) == pytest.approx(size_bytes(text), rel=0.01)


def test_search_puts_the_start_of_a_word_first():
    from src.gui.palette import rank, score
    entries = [("Dark: Dracula", "Theme", None), ("Hydra cluster", "Packages", None),
               ("İçe aktar", "Eylem", None)]
    assert rank("drac", entries)[0][0] == "Dark: Dracula"
    assert rank("ice", entries)[0][0] == "İçe aktar"
    assert score("zzz", "Dracula") is None


# ── icons ───────────────────────────────────────────────────────────────

@pytest.fixture
def fonts():
    tools = pytest.importorskip("fontTools.ttLib")
    from src.gui.icon_font import DARK, FILES, FOLDER, LIGHT, LINE
    return [tools.TTFont(str(FOLDER / FILES[f])) for f in (DARK, LIGHT, LINE)]


def test_every_icon_in_the_interface_is_in_the_fonts(fonts):
    text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "src" / "utils" / "i18n_data").glob("*.py"))
    used = {ord(c) for c in text if 0x1F300 <= ord(c) <= 0x1FAFF}
    for font in fonts:
        assert not {f"{chr(c)} {c:x}" for c in used - set(font.getBestCmap())}


def test_every_icon_has_a_colour_that_can_be_seen(fonts):
    """Bayram, 2026-12-31: without colours the icons looked very bad."""
    dark, light, line = fonts
    assert "COLR" not in line
    for font, paper in ((dark, "#11131a"), (light, "#ffffff")):
        layers = font["COLR"].ColorLayers
        inks = font["CPAL"].palettes[0]
        for code, name in font.getBestCmap().items():
            if code in (0xFE0E, 0xFE0F):
                continue
            ink = inks[layers[name][-1].colorID]
            assert ink.alpha == 255
            rgb = (ink.red, ink.green, ink.blue)
            assert max(rgb) - min(rgb) > 60, f"{chr(code)} is grey"
            a, b = sorted((_light("#%02x%02x%02x" % rgb), _light(paper)), reverse=True)
            assert (a + .05) / (b + .05) >= 3, chr(code)


def test_a_filled_button_gets_the_plain_icon():
    from src.gui.icon_font import plain
    assert plain("\u2795 New") == "\u2795\ufe0e New"
    assert plain("\u25b6\ufe0f \u00c7al\u0131\u015ft\u0131r") == "\u25b6\ufe0e \u00c7al\u0131\u015ft\u0131r"
    assert plain("no icon") == "no icon"


def test_the_font_ships_with_its_licence():
    assert (GUI / "fonts" / "LUCIDE_LICENSE.txt").is_file()
    assert '"src.gui" = ["*.json", "fonts/*"]' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


# ── cards ───────────────────────────────────────────────────────────────

def test_one_place_fills_the_launcher_grid():
    """The choice of cards and their order were made apart, and each undid
    the other: conda's cards came back in a venv."""
    found = [(p.name, n.lineno) for p, tree in _parsed() for n in ast.walk(tree)
             if isinstance(n, ast.Call) and ast.unparse(n.func).endswith("launcher_grid.set_cards")]
    assert [f for f, _ in found] == ["launcher_ui.py"] * 2      # built, then ordered


def test_installed_cards_first_and_only_those_of_this_kind(app):
    from types import SimpleNamespace as NS
    from src.gui import launcher_ui
    mixin = next(v for k, v in vars(launcher_ui).items() if hasattr(v, "_order_cards"))
    a, b, c = NS(n="a", _is_there=False), NS(n="b", _is_there=True), NS(n="c", _is_there=True)
    shown = []
    grid = NS(cards=lambda: shown, set_cards=lambda cards: shown.__setitem__(slice(None), cards))
    mixin._order_cards(NS(launcher_grid=grid, _cards_here=[a, b], launcher_cards={"a": a, "b": b, "c": c}))
    assert [x.n for x in shown] == ["b", "a"]


# ── colours ─────────────────────────────────────────────────────────────

def _light(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in parts]
    return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]


@pytest.mark.parametrize("theme", ["dark-venvstudio", "light-venvstudio"])
def test_the_new_themes_can_be_read(theme):
    from src.gui.styles import get_colors
    c = get_colors(theme)
    for ink in ("fg", "fg_muted", "accent", "danger", "success"):
        a, b = sorted((_light(c[ink]), _light(c["bg"])), reverse=True)
        assert (a + .05) / (b + .05) >= 4.5, (theme, ink)


# ── the release ─────────────────────────────────────────────────────────

def test_macos_never_holds_a_release_up():
    text = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    assert "macos-14" not in text
    job = text.split("\n  build-macos:")[1].split("\n  release")[0]
    assert "continue-on-error: true" in job
    assert "SKIP_MACOS" in job
    core = text.split("\n  rust-core-macos:")[1].split("\n  build-windows:")[0]
    assert "\n    continue-on-error: true" in core.split("steps:")[0]


# ── nothing freezes the window (B319, B320) ─────────────────────────────

def test_a_packaged_build_does_not_start_itself(monkeypatch):
    """[sys.executable, "-m", "pip", ...] in the .exe is VenvStudio again."""
    import shutil
    from src.utils import platform_utils as pu
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(shutil, "which", lambda n: "/usr/bin/" + n if n == "python3" else None)
    assert pu.host_python() == "/usr/bin/python3"
    monkeypatch.setattr(shutil, "which", lambda n: None)
    assert pu.host_python() != sys.executable


def test_nobody_builds_a_module_call_on_sys_executable():
    bad = []
    for path in [*GUI.glob("*.py"), *(ROOT / "src" / "core").glob("*.py")]:
        if path.name == "learn_content.py":
            continue
        if re.search(r"\[_?sys\.executable,\s*[\"']-m", path.read_text(encoding="utf-8")):
            bad.append(path.name)
    assert not bad


def test_the_window_runs_on_while_a_program_is_asked(app):
    from PySide6.QtCore import QTimer
    from src.gui.off_ui import off_ui
    # What earlier tests left in the queue is not what is measured here.
    until = time.monotonic() + 3
    while time.monotonic() < until:
        start = time.monotonic()
        app.processEvents()
        if time.monotonic() - start < .005:
            break
    beats = []
    timer = QTimer()
    timer.timeout.connect(lambda: beats.append(1))
    timer.start(10)
    assert off_ui(lambda a, b=0: (time.sleep(.3), a + b)[1], 2, b=3) == 5
    timer.stop()
    assert len(beats) > 8
    with pytest.raises(ValueError):
        off_ui(int, "x")
    assert app.overrideCursor() is None


def test_an_environment_is_read_and_not_started(tmp_path, monkeypatch):
    from src.utils import platform_utils as pu
    monkeypatch.setattr(pu.subprocess, "run", lambda *a, **k: pytest.fail("started a program"))
    for line, want in (("version = 3.13.18", "3.13.18"), ("version_info = 3.14.6", "3.14.6"),
                       ("version_info = 3.12.1.final.0", "3.12.1")):
        (tmp_path / "pyvenv.cfg").write_text("home = /usr/bin\n" + line + "\n", encoding="utf-8")
        assert pu.env_python_version(tmp_path) == want
    assert pu.env_python_version(tmp_path / "gone") == ""


def test_only_interpreters_are_asked_for_their_version(tmp_path, monkeypatch):
    from src.utils import platform_utils as pu
    source = Path(pu.__file__).read_text(encoding="utf-8")
    rule = re.compile(re.search(r'fullmatch\(r"(python.*?)", entry', source).group(1))
    assert all(rule.fullmatch(n) for n in ("python", "python3", "python3.13", "python3.13t"))
    assert not any(rule.fullmatch(n) for n in (
        "python3-config", "python-argcomplete-check-easy-install-script", "python3.13-config"))


def test_a_terminal_that_opens_a_window_is_not_asked(monkeypatch):
    from src.core import cli_tools_manager as tools
    monkeypatch.setattr(tools.subprocess, "run", lambda *a, **k: pytest.fail("started a program"))
    import shutil
    monkeypatch.setattr(shutil, "which", lambda n: "/usr/bin/" + n)
    assert tools._terminal_version("hyper") == "installed"


def test_an_answer_of_the_program_itself_is_not_a_python_version(tmp_path, monkeypatch):
    from src.core.venv_manager import VenvManager
    m = VenvManager(tmp_path)
    kept = {}
    monkeypatch.setattr(m, "_load_all_cache", lambda: kept)
    monkeypatch.setattr(m, "_save_all_cache", kept.update)
    m.write_cache(tmp_path, "VenvStudio v1.6.136", 0, "1 MB")
    assert m._read_cache(tmp_path) is None
    m.write_cache(tmp_path, "3.13.18", 2, "1 MB")
    assert m._read_cache(tmp_path)["package_count"] == 2


def test_no_hint_names_a_hatch_command_that_is_not_there():
    source = Path("src/gui/env_dialog_ui.py")
    source = (Path(__file__).resolve().parents[1] / source).read_text(encoding="utf-8")
    assert '_cmd("hatch") + " add ' not in source


def test_the_resolver_does_not_run_on_the_window_thread():
    source = (Path(__file__).resolve().parents[1] / "src/gui/package_ops.py").read_text(encoding="utf-8")
    assert re.search(r"off_ui\(\s*_cr2\.check_dynamic,", source)
    assert "_cr2.check_dynamic(" not in source


def test_every_picture_of_the_readmes_is_there():
    root = Path(__file__).resolve().parents[1]
    for name in ("README.md", "README_PYPI.md"):
        text = (root / name).read_text(encoding="utf-8")
        found = set(re.findall(r"assets/screenshots/[\w-]+\.png", text))
        assert found, name
        for picture in found:
            assert (root / picture).is_file(), picture
