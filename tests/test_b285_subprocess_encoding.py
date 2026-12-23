"""B285: text read from another program is read as UTF-8, everywhere.

subprocess_args() has set the encoding since B221, but only when it can SEE
text=True. 176 calls passed text=True beside it instead of through it --

    subprocess.run(cmd, text=True, **subprocess_args())

-- so the helper was there and did nothing, and on Windows one byte outside
the ANSI code page raised UnicodeDecodeError out of subprocess.run.

The sweep below reads the source, so a new call written the old way fails.
"""

import ast
import sys
from pathlib import Path

import pytest

from src.utils import platform_utils as pu

_ROOT = Path(__file__).resolve().parent.parent
_RUNNERS = {"run", "Popen", "check_output", "check_call", "call",
            "_shown_run"}


def _sources():
    yield _ROOT / "main.py"
    for top in ("src", "tools"):
        yield from sorted((_ROOT / top).rglob("*.py"))


def _undecoded_calls(source, name="probe"):
    """Text-mode runs that name no encoding."""
    bad = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        func = ast.unparse(node.func).split(".")[-1]
        if func not in _RUNNERS:
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg}
        flag = kw.get("text") or kw.get("universal_newlines")
        if (isinstance(flag, ast.Constant) and flag.value is True
                and "encoding" not in kw):
            bad.append("%s:%d" % (name, node.lineno))
    return bad


def _unencoded_opens(source, name="probe"):
    bad = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "open"
                and "encoding" not in {k.arg for k in node.keywords}):
            mode = node.args[1] if len(node.args) > 1 else None
            if not (isinstance(mode, ast.Constant) and "b" in mode.value):
                bad.append("%s:%d" % (name, node.lineno))
    return bad


class TestTheSweep:

    def test_no_text_mode_run_without_an_encoding(self):
        bad = [h for p in _sources()
               for h in _undecoded_calls(p.read_bytes(), p.relative_to(_ROOT))]
        assert not bad, "\n".join(bad)

    def test_no_text_open_without_an_encoding(self):
        bad = [h for p in _sources()
               for h in _unencoded_opens(p.read_bytes(), p.relative_to(_ROOT))]
        assert not bad, "\n".join(bad)

    def test_the_sweep_catches_the_old_shape(self):
        assert _undecoded_calls(
            "subprocess.run(c, text=True, **subprocess_args())")

    def test_the_sweep_accepts_the_new_shape(self):
        assert not _undecoded_calls(
            "subprocess.run(c, **subprocess_args(text=True))")

    def test_no_script_for_powershell_is_written_without_a_mark(self):
        bad = []
        for path in _sources():
            text = path.read_text(encoding="utf-8")
            if "write(ps_script)" in text:
                bad.append(str(path.relative_to(_ROOT)))
        assert not bad


class TestTheHelper:

    def test_text_mode_decodes_utf8(self):
        kw = pu.subprocess_args(text=True)
        assert (kw["encoding"], kw["errors"]) == ("utf-8", "replace")

    def test_byte_mode_is_left_alone(self):
        kw = pu.subprocess_args(capture_output=True)
        assert "encoding" not in kw and "errors" not in kw

    def test_windows_asks_python_children_for_utf8(self, monkeypatch):
        monkeypatch.setattr(pu.sys, "platform", "win32")
        monkeypatch.setattr(pu, "CREATE_NO_WINDOW", 0, raising=False)
        kw = pu.subprocess_args(text=True)
        assert kw["env"]["PYTHONIOENCODING"] == "utf-8"

    def test_a_callers_environment_is_kept(self, monkeypatch):
        monkeypatch.setattr(pu.sys, "platform", "win32")
        mine = {"A": "1", "PYTHONIOENCODING": "latin-1"}
        kw = pu.subprocess_args(text=True, env=mine)
        assert kw["env"] == mine and kw["env"] is not mine

    def test_the_manager_wrapper_passes_text_through(self):
        from src.core.venv_manager_common import _run
        code = "import sys; sys.stdout.buffer.write('Şükrü'.encode()+b'\\xff')"
        result = _run([sys.executable, "-c", code],
                      capture_output=True, text=True)
        assert result.stdout == "Şükrü\ufffd"


class TestWindowsScripts:

    def test_powershell_scripts_carry_a_mark(self, tmp_path):
        out = tmp_path / "x.ps1"
        pu.write_powershell_script(out, "'C:\\Users\\Şükrü'")
        raw = out.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf")
        assert raw[3:].decode("utf-8") == "'C:\\Users\\Şükrü'"

    @pytest.mark.parametrize("value,expected", [
        ("O'Brien", "O''Brien"),
        ("plain", "plain"),
        ("a\u2019b", "a\u2019\u2019b"),
    ])
    def test_quoting(self, value, expected):
        assert pu.powershell_quote(value) == expected

    def test_ascii_batch_is_left_simple(self, tmp_path):
        out = tmp_path / "x.bat"
        pu.write_batch_script(out, "@echo off\nrun\n")
        assert out.read_bytes() == b"@echo off\r\nrun\r\n"

    def test_batch_with_letters_switches_the_code_page_first(self, tmp_path):
        out = tmp_path / "x.bat"
        pu.write_batch_script(out, "@echo off\ncd /d \"C:\\Şükrü\"\n")
        lines = out.read_bytes().split(b"\r\n")
        assert lines[0] == b"@echo off"
        assert lines[1] == b"chcp 65001 >nul"
        assert lines[2] == "cd /d \"C:\\Şükrü\"".encode()


class TestThePathReader:
    """winreg exists only on Windows, so a stand-in answers here."""

    @pytest.fixture
    def registry(self, monkeypatch):
        import types
        store = {}
        mod = types.ModuleType("winreg")
        mod.HKEY_CURRENT_USER, mod.HKEY_LOCAL_MACHINE = "HKCU", "HKLM"

        class _Key:
            def __init__(self, root, key):
                self.id = (root, key)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def _query(handle, name):
            if handle.id not in store:
                raise FileNotFoundError(name)
            return store[handle.id], 2

        mod.OpenKey, mod.QueryValueEx = _Key, _query
        mod.ExpandEnvironmentStrings = lambda s: s.replace(
            "%USERPROFILE%", "C:\\Users\\Şükrü")
        monkeypatch.setitem(sys.modules, "winreg", mod)
        return store

    def test_user_path_keeps_its_letters(self, registry):
        registry[("HKCU", "Environment")] = "%USERPROFILE%\\bin"
        assert pu.read_windows_path("user") == "C:\\Users\\Şükrü\\bin"

    def test_a_missing_value_is_empty(self, registry):
        assert pu.read_windows_path("system") == ""


def test_powershell_one_liners_ask_for_utf8():
    argv = pu.powershell_command("echo $PROFILE")
    assert "OutputEncoding" in argv[-1] and argv[-1].endswith("echo $PROFILE")


def test_the_root_script_does_not_sit_at_a_fixed_shared_path():
    src = (_ROOT / "src/gui/settings_python_download.py").read_text(
        encoding="utf-8")
    assert "_venvstudio_install_py.sh" not in src
    assert "mkdtemp(" in src
