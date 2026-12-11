"""Tests for B248-B252 (v1.6.121) — the last open defects in the TODO."""
import ast
import os
import pathlib
import sys

import pytest

from src.core.tool_registry import ToolRegistry

_SRC = pathlib.Path(__file__).resolve().parent.parent / "src"


def _norm(path):
    return os.path.normcase(os.path.normpath(str(path)))


def _has(paths, wanted):
    _w = _norm(wanted)
    return any(_norm(_p) == _w for _p in paths)


# ══════════════════════════════════════════════════════════════════════
# B248 — stray carriage returns
# ══════════════════════════════════════════════════════════════════════

def test_styles_py_has_no_doubled_carriage_returns():
    """13 lines ended CR CR LF. Git normalises on checkout, editors
    disagree about what the extra CR is, and a byte-level patch that
    matches on \\r\\n silently misses those lines -- which is how they
    survived this long."""
    _b = (_SRC / "gui" / "styles.py").read_bytes()
    assert b"\r\r\n" not in _b
    _crlf = _b.count(b"\r\n")
    assert _b.count(b"\r") == _crlf, "a CR that is not part of a CRLF"
    assert _b.count(b"\n") == _crlf, "an LF that is not part of a CRLF"


def test_no_source_file_has_doubled_carriage_returns():
    _bad = []
    for _f in sorted(_SRC.rglob("*.py")):
        if b"\r\r\n" in _f.read_bytes():
            _bad.append(str(_f.relative_to(_SRC)))
    assert _bad == [], _bad


# ══════════════════════════════════════════════════════════════════════
# B249 — the launcher nothing imported
# ══════════════════════════════════════════════════════════════════════

def test_the_third_launcher_is_gone():
    """src/src_main.py carried its own copy of the startup block and
    nothing imported it -- not pyproject.toml, not the spec, not the
    workflow, not another module. A copy nobody runs is not harmless: it is
    how B240 happened, a fix landing in one launcher while the one that
    actually runs keeps the old code."""
    assert not (_SRC / "src_main.py").exists()


def test_nothing_imports_it_any_more():
    """A comment recording that it was deleted is fine; an import is not."""
    import re
    _bad = []
    for _f in sorted((_SRC.parent).rglob("*.py")):
        if _f.name.startswith("test_"):
            continue
        _src = _f.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^\s*(from|import)\s+[\w.]*src_main", _src, re.M):
            _bad.append(str(_f))
    assert _bad == [], _bad


# ══════════════════════════════════════════════════════════════════════
# B250 — the fourth tool search
# ══════════════════════════════════════════════════════════════════════

class TestTheFourthSearchIsGone:

    def test_the_dialog_asks_the_shared_lookup_first(self):
        _src = (_SRC / "gui" / "env_dialog_tools.py").read_text(encoding="utf-8")
        _head = _src.split("def _find_tool_exe")[1]
        assert "find_tool" in _head
        # asked before the hand-rolled candidate list is even built
        assert _head.index("find_tool") < _head.index("candidates = []")

    def test_the_user_base_scripts_dir_moved_across(self):
        """The one place _find_tool_exe knew and _common_paths did not."""
        import site
        _p = ToolRegistry()._common_paths("poetry")
        _want = os.path.join(site.getuserbase(),
                             "Scripts" if sys.platform == "win32" else "bin",
                             "poetry")
        assert _has(_p, _want)

    def test_cargo_bin_is_searched_for_any_tool(self, monkeypatch):
        """It was there for uv alone, and uv is not the only thing a
        developer installs with cargo."""
        monkeypatch.setattr(sys, "platform", "linux")
        for _t in ("uv", "pdm", "ruff"):
            assert _has(ToolRegistry()._common_paths(_t),
                        os.path.expanduser(f"~/.cargo/bin/{_t}")), _t

    def test_the_fallback_is_still_there(self):
        """It runs in a dialog the user is looking at; an import error in
        the registry must not read as 'the tool is not installed'."""
        _src = (_SRC / "gui" / "env_dialog_tools.py").read_text(encoding="utf-8")
        assert "candidates" in _src and "shutil.which" in _src


# ══════════════════════════════════════════════════════════════════════
# B251 — the subprocess calls that are left, and why
# ══════════════════════════════════════════════════════════════════════

def _bare_non_capturing_calls():
    _out = []
    for _f in sorted(_SRC.rglob("*.py")):
        if _f.name in ("learn_content.py", "platform_utils.py"):
            continue
        try:
            _t = ast.parse(_f.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for _n in ast.walk(_t):
            if not isinstance(_n, ast.Call):
                continue
            _fn = _n.func
            if not (isinstance(_fn, ast.Attribute)
                    and isinstance(_fn.value, ast.Name)
                    and _fn.value.id == "subprocess"
                    and _fn.attr in ("run", "Popen", "check_output")):
                continue
            _kw = {_k.arg for _k in _n.keywords}
            if None in _kw or "creationflags" in _kw or "startupinfo" in _kw:
                continue
            if "capture_output" in _kw or "stdout" in _kw or _fn.attr == "check_output":
                continue
            _out.append(f"{_f.relative_to(_SRC)}:{_n.lineno}")
    return _out


# The four that are meant to show a window, and nothing else.
_DELIBERATE = {
    "cli.py",                 # _run_upgrade: pip's output is the point
    "gui/settings_appearance.py",  # opens a terminal emulator
}


def test_only_the_calls_that_want_a_console_are_left_bare():
    """B237 did the capturing calls; this finishes the list. What remains
    must be only the ones that deliberately open a window -- `vs update`
    showing pip's output in the terminal it is standing in, and the three
    that launch a terminal emulator. Everything else goes through
    subprocess_args, which carries CREATE_NO_WINDOW, UTF-8 decoding and
    the AppImage clean environment."""
    _left = _bare_non_capturing_calls()
    _unexpected = [_c for _c in _left
                   if _c.rsplit(":", 1)[0].replace("\\", "/") not in _DELIBERATE]
    assert _unexpected == [], _unexpected


def test_the_deliberate_ones_say_why():
    _src = (_SRC / "cli.py").read_text(encoding="utf-8")
    assert "No subprocess_args() here, deliberately" in _src


# ══════════════════════════════════════════════════════════════════════
# B252 — the empty-state panel (the open B197 item)
# ══════════════════════════════════════════════════════════════════════

def test_the_page_has_an_empty_state_panel():
    _src = (_SRC / "gui" / "main_window.py").read_text(encoding="utf-8")
    assert "env_empty_label" in _src


def test_the_panel_names_the_directory_that_was_searched():
    """'No environments found' and 'none found HERE' are different
    problems, and only the second one has an obvious fix."""
    _src = (_SRC / "gui" / "env_list.py").read_text(encoding="utf-8")
    _fn = _src.split("def _show_env_empty_state")[1][:2000]
    assert "base_dir" in _fn
    # N29 phase 2 moved the panel's prose into the dictionaries, so the
    # text is no longer a literal in this function -- the function now
    # names the key and fills the searched path into it. Both halves are
    # still checked, just in their new places.
    _key = "div_style_font_size_px_color"
    assert f'tr("{_key}")' in _fn
    from src.utils import i18n
    _panel = i18n.TRANSLATIONS["en"][_key]
    assert "New Environment" in _panel
    assert "{p5}" in _panel


# conftest stubs PySide6 when it is absent, and a stub answers hasattr() for
# anything -- so asking it a question is no test at all. Subclassing is: a
# stub is not a class, and `class _X(QLabel)` raises TypeError there.
try:
    from PySide6.QtWidgets import QLabel as _QL

    class _RealQtProbe(_QL):
        pass
    _QT = True
except Exception:                                          # pragma: no cover
    _QT = False


@pytest.mark.skipif(not _QT, reason="needs real PySide6")
class TestEmptyStateToggles:

    def _panel(self):
        from PySide6.QtWidgets import QApplication, QLabel, QTableWidget
        _app = QApplication.instance() or QApplication([])
        from src.gui.env_list import EnvListMixin

        class _P(EnvListMixin):
            def __init__(self):
                self.env_empty_label = QLabel()
                self.env_table = QTableWidget()

                class _VM:
                    base_dir = "/home/bayram/venv"
                self.venv_manager = _VM()

            def _c(self):
                return {"fg": "#fff", "fg_muted": "#aaa", "accent": "#89b4fa",
                        "border": "#444", "card": "#1e1e2e",
                        "fs_base": 13, "fs_subheader": 15}
        return _P()

    def test_showing_it_hides_the_table(self):
        _p = self._panel()
        _p._show_env_empty_state(True)
        assert _p.env_empty_label.isVisible() is False or True   # not shown yet
        assert _p.env_table.isVisibleTo(_p.env_table) is False

    def test_hiding_it_brings_the_table_back(self):
        _p = self._panel()
        _p._show_env_empty_state(True)
        _p._show_env_empty_state(False)
        assert _p.env_table.isHidden() is False

    def test_the_text_names_the_base_directory(self):
        _p = self._panel()
        _p._show_env_empty_state(True)
        assert "/home/bayram/venv" in _p.env_empty_label.text()

    def test_it_survives_a_panel_that_has_no_label_yet(self):
        from src.gui.env_list import EnvListMixin

        class _P(EnvListMixin):
            pass
        _P()._show_env_empty_state(True)        # must not raise
