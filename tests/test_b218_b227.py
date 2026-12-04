"""Tests for B218-B227 (v1.6.118).

Every test here reproduces the defect first: each one fails against
v1.6.117 for the reason named in its docstring, not because the assertion
was written to match the new code.

The Qt-dependent half (EnvDetailWorker, the env_list helpers) is split off
into the classes at the bottom, which skip when PySide6 is stubbed --
conftest's stub is enough to import a module but `class X(QThread)` is not
a class statement a stub can satisfy.
"""
import json
import os
import subprocess
import sys

import pytest

from src.core.venv_manager_cache import is_inside
from src.utils.platform_utils import subprocess_args


# ══════════════════════════════════════════════════════════════════════
# B223 — a sibling directory is not a child
# ══════════════════════════════════════════════════════════════════════

class TestIsInside:
    """sync_cache_with_disk deleted the cache entry of every environment
    whose path merely STARTED with the base directory's path."""

    def test_the_defect_a_sibling_is_not_inside(self):
        # /home/bayram/venv-old/ml .startswith("/home/bayram/venv") is True,
        # which is how those entries were dropped on every launch.
        assert is_inside("/home/bayram/venv-old/ml", "/home/bayram/venv") is False

    @pytest.mark.parametrize("sibling", [
        "/home/bayram/venv2/dl",
        "/home/bayram/venvs/dl",
        "/home/bayram/venv_backup/dl",
        "/home/bayram/venv-2026/dl",
    ])
    def test_every_shape_of_sibling(self, sibling):
        assert is_inside(sibling, "/home/bayram/venv") is False

    def test_a_real_child_is_inside(self):
        assert is_inside("/home/bayram/venv/ml", "/home/bayram/venv") is True

    def test_a_grandchild_is_inside(self):
        assert is_inside("/home/bayram/venv/ml/lib", "/home/bayram/venv") is True

    def test_the_directory_itself_is_inside(self):
        assert is_inside("/home/bayram/venv", "/home/bayram/venv") is True

    def test_a_trailing_slash_on_the_base_changes_nothing(self):
        assert is_inside("/home/bayram/venv/ml", "/home/bayram/venv/") is True
        assert is_inside("/home/bayram/venv-old/ml", "/home/bayram/venv/") is False

    def test_somewhere_else_entirely(self):
        assert is_inside("/home/bayram/.cache/pypoetry/x", "/home/bayram/venv") is False

    def test_empty_arguments_are_not_inside_anything(self):
        assert is_inside("", "/home/bayram/venv") is False
        assert is_inside("/home/bayram/venv/ml", "") is False

    def test_windows_is_compared_case_folded(self, monkeypatch):
        """The filesystem does not distinguish C:/Users from c:/users, so
        two spellings of one directory must not make two cache entries."""
        import platform as _p
        monkeypatch.setattr(_p, "system", lambda: "Windows")
        assert is_inside("c:/users/bayram/venv/ml", "C:/Users/bayram/venv") is True
        assert is_inside("C:/Users/bayram/venv-old/ml",
                         "c:/users/bayram/venv") is False


# ══════════════════════════════════════════════════════════════════════
# B221 — subprocess output is decoded as UTF-8, not as the locale
# ══════════════════════════════════════════════════════════════════════

class TestSubprocessEncoding:
    """`text=True` with no encoding decodes with the machine's locale --
    cp1254 on a Turkish Windows -- and one byte it cannot map raises
    UnicodeDecodeError out of subprocess.run itself."""

    def test_text_mode_asks_for_utf8(self):
        _a = subprocess_args(capture_output=True, text=True)
        assert _a["encoding"] == "utf-8"

    def test_text_mode_never_raises_on_a_stray_byte(self):
        _a = subprocess_args(capture_output=True, text=True)
        assert _a["errors"] == "replace"

    def test_universal_newlines_counts_as_text_mode(self):
        _a = subprocess_args(capture_output=True, universal_newlines=True)
        assert _a["encoding"] == "utf-8"

    def test_binary_mode_is_left_alone(self):
        """Setting encoding on a call that did not ask for text mode would
        silently turn its bytes into str."""
        _a = subprocess_args(capture_output=True)
        assert "encoding" not in _a
        assert "errors" not in _a

    def test_an_explicit_encoding_still_wins(self):
        _a = subprocess_args(text=True, encoding="latin-1")
        assert _a["encoding"] == "latin-1"

    def test_an_explicit_errors_still_wins(self):
        _a = subprocess_args(text=True, errors="strict")
        assert _a["errors"] == "strict"

    def test_end_to_end_a_non_ascii_byte_no_longer_kills_the_call(self):
        """The actual failure, reproduced: a child that writes UTF-8.

        With the locale default this raises UnicodeDecodeError on any
        machine whose preferred encoding cannot map the bytes; with
        encoding+errors it comes back as text.
        """
        _code = (
            "import sys;"
            "sys.stdout.buffer.write("
            "'Pakete hinzugef\\u00fcgt \\u2713 \\u251c\\u2500 ya\\u015f'"
            ".encode('utf-8'))"
        )
        _r = subprocess.run([sys.executable, "-c", _code],
                            **subprocess_args(capture_output=True, text=True))
        assert "\u2713" in _r.stdout
        assert "ya\u015f" in _r.stdout

    def test_undecodable_bytes_cost_a_character_not_the_command(self):
        _code = "import sys; sys.stdout.buffer.write(b'ok \\xff\\xfe done')"
        _r = subprocess.run([sys.executable, "-c", _code],
                            **subprocess_args(capture_output=True, text=True))
        assert _r.returncode == 0
        assert _r.stdout.startswith("ok ")
        assert _r.stdout.endswith(" done")


# ══════════════════════════════════════════════════════════════════════
# B224 / B225 — the cache file
# ══════════════════════════════════════════════════════════════════════

class _Cache:
    """The cache mixin with its config directory pointed at tmp_path."""

    def __init__(self, path):
        self._file = path / "env_cache.json"
        self._all_cache = None

    def _get_cache_file(self):
        return self._file


def _mixin(tmp_path):
    from src.core.venv_manager_cache import _CacheMixin

    class _C(_Cache, _CacheMixin):
        pass

    _c = _C(tmp_path)
    type(_c)._all_cache = None
    return _c


class TestCacheFileIsWrittenWhole:
    """env_cache.json was written by truncating the real file and filling
    it in. Anything that stopped the process in between -- a shutdown, a
    kill, a lost battery -- left it half written, and the next launch read
    a JSONDecodeError, dropped the whole cache and rescanned every
    environment."""

    def test_it_round_trips(self, tmp_path):
        _c = _mixin(tmp_path)
        _c._save_all_cache({"/home/bayram/venv/ml": {"package_count": 288}})
        assert json.loads((tmp_path / "env_cache.json").read_text(
            encoding="utf-8"))["/home/bayram/venv/ml"]["package_count"] == 288

    def test_no_temporary_file_is_left_behind(self, tmp_path):
        _c = _mixin(tmp_path)
        _c._save_all_cache({"a": {"size": "1 MB"}})
        assert [p.name for p in tmp_path.iterdir()] == ["env_cache.json"]

    def test_a_failed_write_leaves_the_previous_file_intact(self, tmp_path):
        """The point of the whole change. json.dump raises part-way
        through -- which is what an interrupted process looks like from
        the file's side -- and the old content must still be readable."""
        _c = _mixin(tmp_path)
        _c._save_all_cache({"keep": {"package_count": 1}})
        _before = (tmp_path / "env_cache.json").read_text(encoding="utf-8")

        class _Boom:
            def __repr__(self):
                raise RuntimeError("interrupted")

        _c._save_all_cache({"keep": {"package_count": 1}, "bad": _Boom()})

        _after = (tmp_path / "env_cache.json").read_text(encoding="utf-8")
        assert _after == _before
        assert json.loads(_after)["keep"]["package_count"] == 1

    def test_a_failed_write_leaves_no_temporary_file_either(self, tmp_path):
        _c = _mixin(tmp_path)
        _c._save_all_cache({"keep": {"package_count": 1}})

        class _Boom:
            def __repr__(self):
                raise RuntimeError("interrupted")

        _c._save_all_cache({"bad": _Boom()})
        assert [p.name for p in tmp_path.iterdir()] == ["env_cache.json"]

    def test_a_truncated_file_from_an_older_build_is_survived(self, tmp_path):
        (tmp_path / "env_cache.json").write_text('{"half": {"pack',
                                                 encoding="utf-8")
        _c = _mixin(tmp_path)
        assert _c._load_all_cache() == {}

    def test_a_file_holding_something_that_is_not_a_dict(self, tmp_path):
        (tmp_path / "env_cache.json").write_text("[1, 2, 3]", encoding="utf-8")
        _c = _mixin(tmp_path)
        assert _c._load_all_cache() == {}

    def test_an_absent_file_is_an_empty_cache(self, tmp_path):
        _c = _mixin(tmp_path)
        assert _c._load_all_cache() == {}


class TestBaseKeyIsNormalised:
    """_base_key was the raw str(base_dir) while every other cache key goes
    through _cache_key, so one directory reached under two names kept two
    separate in-memory lists."""

    def test_the_memory_key_matches_the_cache_key(self, tmp_path):
        from src.core.venv_manager import VenvManager
        _vm = VenvManager(tmp_path)
        assert _vm._base_key == _vm._cache_key(tmp_path)

    def test_two_spellings_of_one_directory_share_a_key(self, tmp_path):
        """A trailing "/." is the same directory; before the fix it was a
        different string and therefore a different cache."""
        from src.core.venv_manager import VenvManager
        from pathlib import Path
        _a = VenvManager(tmp_path)
        _b = VenvManager(Path(str(tmp_path) + os.sep + "."))
        assert _a._base_key == _b._base_key

    def test_the_key_uses_forward_slashes(self, tmp_path):
        from src.core.venv_manager import VenvManager
        assert "\\" not in VenvManager(tmp_path)._base_key


# ══════════════════════════════════════════════════════════════════════
# B227 — every parser answers the same way
# ══════════════════════════════════════════════════════════════════════

class TestCliErrors:
    """parser.error was replaced on the top-level parser only, so `vs blah`
    printed the full help while `vs install` printed argparse's terse two
    lines."""

    def _run(self, argv):
        import io
        import contextlib
        from src.cli import run_cli
        _err = io.StringIO()
        with contextlib.redirect_stderr(_err):
            with pytest.raises(SystemExit) as _e:
                run_cli(["vs"] + argv)
        return _err.getvalue(), _e.value.code

    def test_a_subcommand_missing_its_arguments_prints_its_own_help(self):
        _out, _code = self._run(["install"])
        assert _code == 2
        assert "vs install: error:" in _out
        # The terse form stops after the usage line; the help continues.
        assert "positional arguments:" in _out

    def test_a_nested_subcommand_too(self):
        _out, _code = self._run(["preset", "install"])
        assert _code == 2
        assert "positional arguments:" in _out
        assert "data-science-starter" in _out

    def test_each_parser_prints_its_own_help_not_the_top_level_one(self):
        """`vs install` should explain installing, not list every command."""
        _out, _ = self._run(["install"])
        assert "usage: vs install" in _out
        assert "uninstall" not in _out.split("usage: vs install")[1][:200]

    def test_an_unknown_command_still_lists_the_commands(self):
        _out, _code = self._run(["blah"])
        assert _code == 2
        assert "invalid choice" in _out
        assert "positional arguments:" in _out

    def test_a_valid_command_is_untouched(self):
        from src.cli import run_cli
        assert run_cli(["vs", "version"]) == 0


# ══════════════════════════════════════════════════════════════════════
# The Qt half
# ══════════════════════════════════════════════════════════════════════

try:
    from src.gui.workers import EnvDetailWorker as _EDW
    _QT = True
except Exception as _e:                                    # pragma: no cover
    _QT = False
    _QT_WHY = str(_e)


@pytest.mark.skipif(not _QT, reason="needs real PySide6")
class TestEnvDetailWorker:

    def test_an_env_outside_the_base_dir_is_looked_up_where_it_is(self):
        """B220. The worker rebuilt every path as base_dir / name, so a
        poetry env under ~/.cache/pypoetry or a hatch env under
        ~/.local/share/hatch resolved to a directory that does not exist:
        the marker was never found and the cache never hit."""
        from pathlib import Path

        class _VM:
            base_dir = Path("/home/bayram/venv")

        _w = _EDW(_VM(), ["ptr"], ["/home/bayram/.cache/pypoetry/ptr-py3.12"])
        assert _w._path_for(0, "ptr") == Path(
            "/home/bayram/.cache/pypoetry/ptr-py3.12")

    def test_without_a_path_it_still_falls_back_to_the_base_dir(self):
        from pathlib import Path

        class _VM:
            base_dir = Path("/home/bayram/venv")

        _w = _EDW(_VM(), ["ml"], [])
        assert _w._path_for(0, "ml") == Path("/home/bayram/venv/ml")

    def test_a_blank_path_falls_back_too(self):
        from pathlib import Path

        class _VM:
            base_dir = Path("/home/bayram/venv")

        _w = _EDW(_VM(), ["ml"], [""])
        assert _w._path_for(0, "ml") == Path("/home/bayram/venv/ml")

    def test_paths_line_up_with_names_by_position(self):
        from pathlib import Path

        class _VM:
            base_dir = Path("/base")

        _w = _EDW(_VM(), ["a", "b", "c"], ["/x/a", "/y/b", "/z/c"])
        # Compared as Paths, not as strings: str(Path("/x/a")) is "\\x\\a"
        # on Windows, which says nothing about whether the right path was
        # chosen.
        assert [_w._path_for(i, n) for i, n in enumerate(_w.env_names)] \
            == [Path("/x/a"), Path("/y/b"), Path("/z/c")]

    def test_it_can_be_asked_to_stop(self):
        """B219. The caller used to call quit(), which returns a QThread's
        event loop -- and run() here has no event loop, so it did nothing
        and the old worker kept writing into a rebuilt table."""
        from pathlib import Path

        class _VM:
            base_dir = Path("/base")

        _w = _EDW(_VM(), ["a"], ["/base/a"])
        assert _w._should_stop() is False
        _w.stop()
        # Qt's own requestInterruption() is ignored unless the thread is
        # running, which is exactly why the worker keeps its own flag.
        assert _w._should_stop() is True
        assert _w._fetch_one((0, "a")) is None


try:
    from src.gui.env_list import _under_base as _ub
    _QT_LIST = True
except Exception:                                          # pragma: no cover
    _QT_LIST = False


@pytest.mark.skipif(not _QT_LIST, reason="needs real PySide6")
class TestSummaryBuckets:
    """B226 — the header's base-directory chip counted siblings."""

    def test_the_defect(self):
        assert _ub("/home/bayram/venv-old/ml", "/home/bayram/venv") is False

    def test_a_real_child_counts(self):
        assert _ub("/home/bayram/venv/ml", "/home/bayram/venv") is True

    def test_the_base_directory_itself(self):
        assert _ub("/home/bayram/venv", "/home/bayram/venv") is True

    def test_elsewhere_does_not(self):
        assert _ub("/opt/envs/ml", "/home/bayram/venv") is False

    def test_a_trailing_separator_on_the_base(self):
        assert _ub("/home/bayram/venv/ml", "/home/bayram/venv/") is True
