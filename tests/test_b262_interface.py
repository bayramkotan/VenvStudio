"""B262: the interface, checked rather than looked at.

Every rule here is something that was on screen and wrong: dots where combo
boxes should have arrows, a green highlight that was meant to be faint blue,
"Statistics _Math", a window that could not be made narrower than 1,570
pixels in Turkish, and pale yellow headings on a white page.
"""

import ast
import os
import re
import struct
import zlib
from pathlib import Path

import pytest

from src.gui import style_icons, styles

_ROOT = Path(__file__).resolve().parent.parent
_GUI = sorted((_ROOT / "src" / "gui").glob("*.py"))
_NAMES = sorted(styles._PALETTES)


class TestPalettes:

    @pytest.mark.parametrize("name", _NAMES)
    def test_muted_text_can_be_read_everywhere(self, name):
        c = styles.get_colors(name)
        # A palette whose OWN text is under 4.5 (both Solarizeds) can only
        # be asked for as much as its text colour gives.
        for surface in ("bg", "card", "sidebar"):
            limit = min(4.5, styles.contrast(c["fg"], c[surface]))
            assert styles.contrast(c["fg_muted"], c[surface]) >= limit - 0.01

    @pytest.mark.parametrize("name", _NAMES)
    def test_button_text_can_be_read(self, name):
        c = styles.get_colors(name)
        for role in ("accent", "success", "danger"):
            assert styles.contrast(c[role], c[role + "_fg"]) >= 2.95

    def test_the_shared_tables_are_not_written_to(self):
        before = dict(styles._DARK_TOKYO_NIGHT)
        styles.get_colors("dark-tokyo-night")
        styles.get_theme("dark-tokyo-night")
        assert styles._DARK_TOKYO_NIGHT == before


class TestThemed:

    @pytest.fixture(autouse=True)
    def _restore(self, monkeypatch):
        monkeypatch.setattr(styles, "_ACTIVE_THEME", None)

    def _in(self, monkeypatch, name, css):
        monkeypatch.setattr(styles, "_ACTIVE_THEME", name)
        return styles.themed(css)

    def test_the_original_theme_is_unchanged(self, monkeypatch):
        css = "color: #a6e3a1; border: 1px solid #313244;"
        assert self._in(monkeypatch, "dark", css) == css

    def test_a_light_theme_gets_its_own_role(self, monkeypatch):
        out = self._in(monkeypatch, "light-github", "border-color: #313244;")
        assert out == "border-color: %s;" % styles._LIGHT_GITHUB["border"]

    @pytest.mark.parametrize("name", _NAMES)
    def test_status_colours_can_be_read(self, monkeypatch, name):
        c = styles.get_colors(name)
        for hexa in ("#a6e3a1", "#f38ba8", "#89b4fa", "#f9e2af"):
            out = self._in(monkeypatch, name, hexa)
            limit = min(4.0, styles.contrast(c["fg"], c["bg"]))
            assert styles.contrast(out, c["bg"]) >= limit - 0.01

    def test_rgba_follows_too(self, monkeypatch):
        out = self._in(monkeypatch, "light-github",
                       "background: rgba(137, 180, 250, 0.1);")
        assert out == "background: rgba(9, 105, 218, 0.1);"

    def test_other_colours_are_left_alone(self, monkeypatch):
        assert self._in(monkeypatch, "light-nord", "#123456") == "#123456"


class TestSource:
    """The old spellings do not come back."""

    def test_no_mocha_colour_reaches_a_stylesheet_directly(self):
        bad = []
        for path in _GUI:
            if path.name in ("styles.py", "theme_editor.py"):
                continue
            for node in ast.walk(ast.parse(path.read_bytes())):
                if not (isinstance(node, ast.Call) and node.args
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "setStyleSheet"):
                    continue
                text = ast.unparse(node.args[0])
                if (any(h in text for h in styles._MOCHA_ROLES)
                        and "themed(" not in text):
                    bad.append("%s:%d" % (path.name, node.lineno))
        assert not bad, bad

    def test_no_web_style_alpha_suffix(self):
        pattern = re.compile(r"\{[^{}]*\['\w+'\]\}[0-9a-fA-F]{2}[;\"' ]")
        bad = ["%s:%d" % (p.name, i) for p in _GUI
               for i, line in enumerate(
                   p.read_text(encoding="utf-8").splitlines(), 1)
               if pattern.search(line)]
        assert not bad, bad

    def test_the_environment_table_keeps_its_language(self):
        src = (_ROOT / "src/gui/env_list.py").read_text(encoding="utf-8")
        assert '"Runtime", "Packages", "Size"' not in src


class TestHelpers:

    def test_alpha_is_written_the_way_qt_reads_it(self):
        assert styles.alpha("#1e66f5", 34) == "rgba(30, 102, 245, 34)"

    @pytest.mark.parametrize("given,shown", [
        ("Statistics & Math", "Statistics && Math"),
        ("already && doubled", "already && doubled"),
        ("plain", "plain"),
    ])
    def test_ampersands(self, given, shown):
        assert styles.plain(given) == shown


class TestIcons:

    @pytest.mark.parametrize("shape", sorted(style_icons._SHAPES))
    def test_a_valid_png_in_the_asked_colour(self, shape):
        raw = style_icons._png(shape, "#1e66f5", 2)
        assert raw.startswith(b"\x89PNG\r\n\x1a\n")
        assert struct.unpack(">II", raw[16:24]) == (24, 24)
        size = struct.unpack(">I", raw[33:37])[0]
        rows = zlib.decompress(raw[41:41 + size])
        assert len(rows) == 24 * (1 + 24 * 4)
        pixels = [rows[y * 97 + 1 + x * 4:y * 97 + 5 + x * 4]
                  for y in range(24) for x in range(24)]
        assert {p[:3] for p in pixels} == {b"\x1e\x66\xf5"}
        assert any(p[3] == 255 for p in pixels)
        assert any(p[3] == 0 for p in pixels)

    def test_both_scales_are_written(self, tmp_path, monkeypatch):
        monkeypatch.setattr(style_icons, "_cache_dir", lambda: str(tmp_path))
        url = style_icons.icon_url("down", "#ABCDEF")
        assert "\\" not in url and os.path.exists(url)
        assert os.path.exists(url[:-4] + "@2x.png")

    def test_nowhere_to_write_is_not_an_error(self, monkeypatch):
        monkeypatch.setattr(style_icons, "_cache_dir", lambda: "/dev/null/x")
        monkeypatch.setattr(style_icons.tempfile, "gettempdir",
                            lambda: "/dev/null/y")
        monkeypatch.setattr(style_icons.os, "makedirs",
                            lambda *a, **k: (_ for _ in ()).throw(OSError()))
        assert style_icons.icon_url("down", "#abcdef") == ""

    def test_a_colour_that_is_not_one(self):
        assert style_icons.icon_url("down", "red") == ""


@pytest.fixture(scope="module")
def qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    import PySide6
    if not isinstance(getattr(PySide6, "__file__", None), str):
        pytest.skip("PySide6 is a stand-in here")
    app = widgets.QApplication.instance() or widgets.QApplication([])
    yield widgets
    del app


class TestLayouts:

    def test_a_long_row_wraps(self, qt):
        from src.gui.flow_layout import FlowLayout
        box = qt.QWidget()
        flow = FlowLayout(box)
        for i in range(8):
            flow.addWidget(qt.QPushButton("A button with words %d" % i))
        one = flow.itemAt(0).sizeHint()
        assert box.minimumSizeHint().width() < 2 * one.width()
        assert flow.heightForWidth(4000) == one.height()
        assert flow.heightForWidth(one.width() + 1) > 7 * one.height()

    def test_right_to_left_starts_on_the_right(self, qt):
        from PySide6.QtCore import QRect, Qt
        from src.gui.flow_layout import FlowLayout
        box = qt.QWidget()
        box.setLayoutDirection(Qt.RightToLeft)
        flow = FlowLayout(box)
        first, second = qt.QPushButton("one"), qt.QPushButton("two")
        flow.addWidget(first)
        flow.addWidget(second)
        flow.setGeometry(QRect(0, 0, 900, 60))
        assert first.x() > second.x()
        assert first.geometry().right() == 899

    def test_cards_are_equal_and_follow_the_width(self, qt):
        from src.gui.flow_layout import CardGrid
        grid = CardGrid()
        cards = []
        for i in range(7):
            card = qt.QFrame()
            card.setMinimumWidth(200 + 40 * (i % 3))
            cards.append(card)
        grid.set_cards(cards)
        for width, columns in ((300, 1), (620, 2), (900, 3), (2000, 4)):
            grid.resize(width, 600)
            grid.show()
            qt.QApplication.processEvents()
            assert grid.columns() == columns
            assert len({c.width() // 3 for c in cards[:columns]}) <= 2

    def test_dropped_cards_are_hidden(self, qt):
        from src.gui.flow_layout import CardGrid
        grid = CardGrid()
        cards = [qt.QFrame() for _ in range(4)]
        grid.set_cards(cards)
        grid.set_cards(cards[:2])
        assert cards[3].isHidden() and not cards[0].isHidden()


def test_the_catalog_is_not_written_to_by_the_catalog_tab():
    """B286: custom packages were appended to the shared table on every
    refresh, so each one appeared once more after every install."""
    src = (_ROOT / "src/gui/package_ops.py").read_text(encoding="utf-8")
    assert "categories = PACKAGE_CATALOG if" not in src
    assert '"packages": list(PACKAGE_CATALOG[n]["packages"])' in src
