"""Tests for B228-B237 (v1.6.119).

Four of these read the source rather than call the code: the defects they
cover are a name that was never imported, a dictionary key written twice,
and a keyword argument left off a call. None of those can be reached from a
unit test without a Qt dialog and a Windows machine, and all of them are
exactly the kind of thing that comes back. Reading the tree is how they stay
fixed.
"""
import ast
import os
import pathlib
import sys

import pytest

from src.core.tool_registry import ToolRegistry, find_tool

_SRC = pathlib.Path(__file__).resolve().parent.parent / "src"


def _tree(rel):
    _p = _SRC / rel
    return _p, ast.parse(_p.read_text(encoding="utf-8"))


def _norm(path):
    """One spelling of a path, so a separator is not what a test fails on.

    These tests patch sys.platform to exercise the POSIX and the Windows
    branches of _common_paths. os.path does NOT follow: on Windows it stays
    ntpath whatever sys.platform says, so expanduser("~/.pixi/bin/pixi")
    returns C:\\Users\\bayram/.pixi/bin/pixi while os.path.join builds
    C:\\Users\\bayram\\.pixi\\bin\\pixi. Same directory, two spellings, and
    the first version of these tests compared them as strings and failed on
    his Windows machine while passing on Linux and in CI.
    """
    return os.path.normcase(os.path.normpath(str(path)))


def _has(paths, wanted):
    _w = _norm(wanted)
    return any(_norm(_p) == _w for _p in paths)


# ══════════════════════════════════════════════════════════════════════
# B228 / B229 — where the managers install themselves
# ══════════════════════════════════════════════════════════════════════

class TestToolSearchPaths:

    def test_poetrys_own_wrapper_directory_is_searched_on_windows(self, monkeypatch):
        """The defect Bayram hit: "poetry exe bulunamadi".

        python-poetry.org/docs tells Windows users to add
        %APPDATA%\\Python\\Scripts to PATH. The search walked
        %APPDATA%\\Python\\Python3xx\\Scripts -- the per-interpreter
        directories -- and never looked at the unversioned one.
        """
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setenv("APPDATA", r"C:\Users\bayram\AppData\Roaming")
        _p = ToolRegistry()._common_paths("poetry")
        _want = os.path.join(r"C:\Users\bayram\AppData\Roaming",
                             "Python", "Scripts", "poetry.exe")
        assert _has(_p, _want)

    def test_the_same_directory_for_any_tool_not_just_poetry(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setenv("APPDATA", r"C:\x")
        _p = ToolRegistry()._common_paths("pdm")
        assert _has(_p, os.path.join(r"C:\x", "Python", "Scripts", "pdm.exe"))

    def test_poetrys_install_root_is_searched(self, monkeypatch):
        """The venv the official installer creates, as the docs describe it."""
        monkeypatch.setattr(sys, "platform", "linux")
        _p = ToolRegistry()._common_paths("poetry")
        assert _has(_p, os.path.expanduser(
            "~/.local/share/pypoetry/venv/bin/poetry"))

    def test_poetry_home_is_honoured(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("POETRY_HOME", "/opt/poetry")
        _p = ToolRegistry()._common_paths("poetry")
        assert _has(_p, "/opt/poetry/bin/poetry")

    def test_local_bin_is_searched_on_windows_too(self, monkeypatch):
        """B229. pipx >= 1.5 installs its apps into ~/.local/bin on every
        platform, Windows included -- the same release whose home move B212
        had to catch up with."""
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setenv("APPDATA", r"C:\x")
        _p = ToolRegistry()._common_paths("poetry")
        assert _has(_p, os.path.expanduser("~/.local/bin/poetry.exe"))

    def test_local_bin_is_still_searched_on_posix(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")
        _p = ToolRegistry()._common_paths("uv")
        assert _has(_p, os.path.expanduser("~/.local/bin/uv"))

    def test_pixis_own_directory(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")
        assert _has(ToolRegistry()._common_paths("pixi"),
                    os.path.expanduser("~/.pixi/bin/pixi"))

    def test_no_empty_candidates(self, monkeypatch):
        """An unset APPDATA used to produce a bare "pipx" relative path."""
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.delenv("APPDATA", raising=False)
        assert all(_p for _p in ToolRegistry()._common_paths("pipx"))

    def test_user_scope_finds_the_unversioned_scripts_dir(self, monkeypatch, tmp_path):
        """B228 again, on the other half of the search. A per-user copy wins
        over everything (N64), and poetry's own copy lives exactly here."""
        monkeypatch.setattr(sys, "platform", "win32")
        _scripts = tmp_path / "Python" / "Scripts"
        _scripts.mkdir(parents=True)
        _exe = _scripts / "poetry.exe"
        _exe.write_text("", encoding="utf-8")
        monkeypatch.setenv("APPDATA", str(tmp_path))
        assert ToolRegistry()._user_scope_candidate("poetry") == str(_exe)

    def test_user_scope_still_prefers_a_versioned_copy_when_that_is_what_exists(
            self, monkeypatch, tmp_path):
        monkeypatch.setattr(sys, "platform", "win32")
        _scripts = tmp_path / "Python" / "Python314" / "Scripts"
        _scripts.mkdir(parents=True)
        _exe = _scripts / "hatch.exe"
        _exe.write_text("", encoding="utf-8")
        monkeypatch.setenv("APPDATA", str(tmp_path))
        assert ToolRegistry()._user_scope_candidate("hatch") == str(_exe)


class TestFindTool:
    """One lookup the whole program can use -- including the CLI, which
    could not reach the GUI dialog's richer search at all."""

    def test_it_is_importable_without_qt(self):
        assert callable(find_tool)

    def test_an_unknown_tool_is_an_empty_string_not_an_error(self):
        assert find_tool("definitely-not-a-real-tool-1234") == ""

    def test_an_empty_name_is_not_a_lookup(self):
        assert find_tool("") == ""

    def test_it_finds_something_that_is_really_there(self):
        _got = find_tool("python3" if os.name != "nt" else "python")
        assert _got and os.path.isfile(_got)


# ══════════════════════════════════════════════════════════════════════
# B230 / B231 / B232 — the call sites
# ══════════════════════════════════════════════════════════════════════

def _calls_bare_which(path, tool):
    _src = (_SRC / path).read_text(encoding="utf-8")
    return (f'which("{tool}")' in _src) or (f"which('{tool}')" in _src)


class TestCallSitesUseTheSharedLookup:

    def test_the_context_menus_project_step(self):
        """B230 -- the line that printed "poetry is not on PATH"."""
        _src = (_SRC / "gui" / "env_list.py").read_text(encoding="utf-8")
        assert 'find_tool("poetry")' in _src
        assert '_sh.which("poetry")' not in _src

    def test_manage_packages(self):
        """B231 -- "poetry executable not found" on install and uninstall."""
        _src = (_SRC / "gui" / "package_ops.py").read_text(encoding="utf-8")
        assert not _calls_bare_which("gui/package_ops.py", "poetry")
        assert not _calls_bare_which("gui/package_ops.py", "pdm")
        assert _src.count("find_tool") >= 3

    def test_the_install_pipx_button(self):
        """B232 -- a third copy of the search, the shortest of them."""
        _src = (_SRC / "gui" / "main_window.py").read_text(encoding="utf-8")
        assert "find_tool(\"pipx\")" in _src


# ══════════════════════════════════════════════════════════════════════
# B233 / B234 — two names that were never defined
# ══════════════════════════════════════════════════════════════════════

def _undefined_module_names(rel, names):
    """Which of `names` a module READS but never binds anywhere.

    Deliberately conservative: a name bound by an import, an assignment, a
    for target, a with ... as, an except ... as, a parameter, a def or a
    class counts as bound, wherever in the file that happens. The point is
    not to re-implement pyflakes but to catch the one shape that bit twice
    -- a module that reads `sys.platform` or a class name it never brought
    into scope at all.
    """
    _p, _t = _tree(rel)
    _bound = set()
    for _n in ast.walk(_t):
        if isinstance(_n, ast.Import):
            for _a in _n.names:
                _bound.add(_a.asname or _a.name.split(".")[0])
        elif isinstance(_n, ast.ImportFrom):
            for _a in _n.names:
                _bound.add(_a.asname or _a.name)
        elif isinstance(_n, ast.Name) and isinstance(_n.ctx, ast.Store):
            _bound.add(_n.id)
        elif isinstance(_n, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            _bound.add(_n.name)
            _args = getattr(_n, "args", None)
            if _args is not None:
                for _a in (list(_args.args) + list(_args.posonlyargs)
                           + list(_args.kwonlyargs)):
                    _bound.add(_a.arg)
                for _a in (_args.vararg, _args.kwarg):
                    if _a is not None:
                        _bound.add(_a.arg)
        elif isinstance(_n, ast.ExceptHandler) and _n.name:
            _bound.add(_n.name)
        elif isinstance(_n, (ast.Global, ast.Nonlocal)):
            _bound.update(_n.names)
    _used = {_n.id for _n in ast.walk(_t)
             if isinstance(_n, ast.Name) and isinstance(_n.ctx, ast.Load)}
    return {_x for _x in names if _x in _used and _x not in _bound}


class TestNamesThatWereNotThere:

    def test_env_dialog_create_binds_sys(self):
        """B233. The pipx branch reads sys.platform to pick a default home
        when get_pipx_home() comes back empty -- the first pipx environment
        on a machine with no pipx -- and the module never imported sys.
        NameError, from a line about nothing the user had done."""
        assert _undefined_module_names("gui/env_dialog_create.py", {"sys"}) == set()

    def test_env_dialog_tools_does_not_name_the_dialog(self):
        """B234. The module defines the mixin and never imports
        EnvCreateDialog, so confirming where a freshly installed tool landed
        raised NameError -- after the install had already succeeded."""
        _src = (_SRC / "gui" / "env_dialog_tools.py").read_text(encoding="utf-8")
        assert "EnvCreateDialog._find_tool_exe" not in _src
        assert "EnvDialogToolsMixin._find_tool_exe" in _src

    def test_no_module_uses_a_name_it_never_imports(self):
        """The general form of both. Catches the next one."""
        _common = {"sys", "os", "json", "shutil", "subprocess", "re",
                   "time", "datetime", "platform", "tempfile", "glob",
                   "EnvCreateDialog"}
        _bad = {}
        for _f in sorted(_SRC.rglob("*.py")):
            if _f.name == "learn_content.py":
                continue
            _rel = _f.relative_to(_SRC)
            try:
                _miss = _undefined_module_names(str(_rel), _common)
            except SyntaxError:
                continue
            if _miss:
                _bad[str(_rel)] = sorted(_miss)
        assert _bad == {}, _bad


# ══════════════════════════════════════════════════════════════════════
# B235 — a dictionary key written twice
# ══════════════════════════════════════════════════════════════════════

class TestNoDuplicateCatalogKeys:
    """Python keeps the LAST of two identical keys in a dict literal, in
    silence. CONFLICT_RULES had pyqt5 and opencv-python twice, so two rules
    were dead: they never applied, and editing them changed nothing."""

    def _dupes(self, name):
        _p, _t = _tree("utils/constants.py")
        _out = {}
        for _n in ast.walk(_t):
            if not isinstance(_n, ast.Assign):
                continue
            if not any(isinstance(_t2, ast.Name) and _t2.id == name
                       for _t2 in _n.targets):
                continue
            if not isinstance(_n.value, ast.Dict):
                continue
            _seen = set()
            for _k in _n.value.keys:
                if isinstance(_k, ast.Constant) and isinstance(_k.value, str):
                    if _k.value in _seen:
                        _out[_k.value] = _k.lineno
                    _seen.add(_k.value)
        return _out

    def test_conflict_rules_has_no_duplicate_keys(self):
        assert self._dupes("CONFLICT_RULES") == {}

    def test_the_surviving_pyqt5_rule_is_the_one_that_was_running(self):
        from src.utils.constants import CONFLICT_RULES
        assert CONFLICT_RULES["pyqt5"]["min_python"] == "3.8"

    def test_the_surviving_opencv_rule_keeps_the_real_warning(self):
        from src.utils.constants import CONFLICT_RULES
        _r = CONFLICT_RULES["opencv-python"]
        assert _r["category"] == "Computer Vision / Image Processing"
        assert "cv2" in _r["note"]


# ══════════════════════════════════════════════════════════════════════
# B236 — a path built by string replacement
# ══════════════════════════════════════════════════════════════════════

def test_the_pipx_path_is_not_guessed_by_replacing_every_python():
    """str.replace rewrites EVERY occurrence, so an interpreter under
    ~/python-projects/env/bin/python became ~/pipx-projects/env/bin/pipx --
    a path that does not exist."""
    _src = (_SRC / "gui" / "settings_toolchain.py").read_text(encoding="utf-8")
    assert 'replace("python", "pipx")' not in _src


# ══════════════════════════════════════════════════════════════════════
# B237 — subprocess calls that bypassed subprocess_args
# ══════════════════════════════════════════════════════════════════════

def _capturing_calls_without_subprocess_args():
    _bad = []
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
            if None in _kw:                      # ** unpacking present
                continue
            if "creationflags" in _kw or "startupinfo" in _kw or "env" in _kw:
                continue
            if not ("capture_output" in _kw or "stdout" in _kw
                    or _fn.attr == "check_output"):
                continue                          # may want a real console
            _bad.append(f"{_f.relative_to(_SRC)}:{_n.lineno}")
    return _bad


def test_every_capturing_subprocess_call_goes_through_subprocess_args():
    """B237. subprocess_args() carries CREATE_NO_WINDOW (B151 -- without it
    every call flashes a console window on Windows) and, since B221, UTF-8
    decoding. 167 calls never used it. A call that captures its output can
    never want a visible console, so those are required to use it; the ones
    that do NOT capture are deliberately left out, because open_terminal_at
    and the launcher mean to show a window."""
    _bad = _capturing_calls_without_subprocess_args()
    assert _bad == [], f"{len(_bad)} call(s) bypass subprocess_args: {_bad[:10]}"


def test_subprocess_args_is_still_the_only_place_that_decides():
    from src.utils.platform_utils import subprocess_args
    _a = subprocess_args(capture_output=True, text=True)
    assert _a["encoding"] == "utf-8" and _a["errors"] == "replace"
