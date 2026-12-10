"""Tests for B238-B245 (v1.6.120) — `vs update` and the entry point.

The defect these start from, in his own terminal:

    OK -- restart VenvStudio to use v1.6.119.
    PS> vs --version
    VenvStudio v1.6.118

twice in a row. pip had exited 0 while printing "Requirement already
satisfied: venvstudio ... (1.6.118)" -- it upgraded nothing and said so --
and `vs update` announced the new version on the exit code alone.
"""
import ast
import json
import pathlib
import sys

import pytest

from src import cli
from src.core.venv_manager_cache import apply_env_cache_policy

_SRC = pathlib.Path(cli.__file__).resolve().parent


class _Args:
    def __init__(self, check=False, yes=False):
        self.check = check
        self.yes = yes


# ══════════════════════════════════════════════════════════════════════
# B239 — the command pip is given has to be able to see the new release
# ══════════════════════════════════════════════════════════════════════

def _pip_method(monkeypatch, tmp_path):
    import importlib.metadata as _md
    _root = tmp_path / "site-packages"
    _mod = _root / "src" / "cli.py"
    _mod.parent.mkdir(parents=True)
    _mod.write_text("", encoding="utf-8")
    monkeypatch.setattr(cli, "__file__", str(_mod))

    class _D:
        def locate_file(self, _p):
            return _root
    monkeypatch.setattr(_md, "distribution", lambda _n: _D())
    return cli._install_method()


class TestTheUpgradeCommand:

    def test_it_passes_no_cache_dir(self, monkeypatch, tmp_path):
        """pip keeps its own HTTP cache of the index and will otherwise
        resolve against a file list older than the one just read from
        PyPI -- which is why "Requirement already satisfied" came back for
        a version that had just been published."""
        _m, _where, _cmd = _pip_method(monkeypatch, tmp_path)
        assert "--no-cache-dir" in _cmd

    def test_it_still_upgrades(self, monkeypatch, tmp_path):
        _m, _where, _cmd = _pip_method(monkeypatch, tmp_path)
        assert "--upgrade" in _cmd and _cmd[-1] == "venvstudio"

    @pytest.mark.parametrize("managed", [True, False])
    def test_the_package_name_stays_last(self, monkeypatch, tmp_path, managed):
        """B260. It did not, on an externally managed system.

        --break-system-packages was appended after the package name, so
        on CachyOS the command ended in a flag. pip accepts that, but a
        system-wide install PRINTS this command for the user to run under
        sudo, and the printed line read as though the flag belonged to
        something else. The test above asserted the package name was last
        and so passed on a machine without a PEP 668 marker and failed on
        his -- the flag's placement, not the marker, is what is being
        asked about here, so both cases are run.
        """
        from src.utils import platform_utils as _pu
        monkeypatch.setattr(_pu, "externally_managed", lambda *_a, **_kw: managed)
        _m, _where, _cmd = _pip_method(monkeypatch, tmp_path)
        assert _cmd[-1] == "venvstudio"
        assert ("--break-system-packages" in _cmd) is managed

    def test_pips_own_version_notice_is_kept_out(self, monkeypatch, tmp_path):
        _m, _where, _cmd = _pip_method(monkeypatch, tmp_path)
        assert "--disable-pip-version-check" in _cmd


# ══════════════════════════════════════════════════════════════════════
# B238 — read the version back and say what happened
# ══════════════════════════════════════════════════════════════════════

_CMD = ["/usr/bin/python3", "-m", "pip", "install", "--upgrade", "venvstudio"]


class TestReportUpgrade:

    def test_the_interpreter_is_taken_from_the_command(self):
        assert cli._python_for(_CMD) == "/usr/bin/python3"

    def test_a_pipx_command_names_no_interpreter(self):
        assert cli._python_for(["pipx", "upgrade", "venvstudio"]) == ""

    def test_an_empty_command_is_not_an_interpreter(self):
        assert cli._python_for([]) == ""

    def test_a_real_upgrade_is_reported_as_one(self, monkeypatch, capsys):
        monkeypatch.setattr(cli, "_installed_version", lambda _p: "1.6.119")
        assert cli._report_upgrade("1.6.119", "1.6.118", _CMD) == 0
        _out = capsys.readouterr().out
        assert "v1.6.119" in _out and "was v1.6.118" in _out
        assert "Upgraded" in _out

    def test_a_newer_version_than_asked_for_is_still_an_upgrade(
            self, monkeypatch, capsys):
        monkeypatch.setattr(cli, "_installed_version", lambda _p: "1.7.0")
        assert cli._report_upgrade("1.6.119", "1.6.118", _CMD) == 0
        assert "Upgraded" in capsys.readouterr().out

    def test_the_defect_pip_exits_zero_and_nothing_changed(
            self, monkeypatch, capsys):
        """This is what happened to him. It must not say OK."""
        monkeypatch.setattr(cli, "_installed_version", lambda _p: "1.6.118")
        _rc = cli._report_upgrade("1.6.119", "1.6.118", _CMD)
        _out = capsys.readouterr().out
        assert _rc == 1
        assert "unchanged" in _out
        assert "Upgraded" not in _out
        assert "OK" not in _out

    def test_the_unchanged_report_explains_itself(self, monkeypatch, capsys):
        monkeypatch.setattr(cli, "_installed_version", lambda _p: "1.6.118")
        cli._report_upgrade("1.6.119", "1.6.118", _CMD)
        _out = capsys.readouterr().out
        assert "--no-cache-dir" in _out          # the first cause
        assert "pip show" in _out                # how to look
        assert "still installed and" in _out     # nothing is broken

    def test_an_unreadable_version_is_not_called_a_failure(
            self, monkeypatch, capsys):
        """A machine that cannot be asked is not a machine that failed.
        The existing update tests run against interpreters that do not
        exist, and they must keep passing."""
        monkeypatch.setattr(cli, "_installed_version", lambda _p: None)
        assert cli._report_upgrade("1.6.119", "1.6.118", _CMD) == 0
        assert "Could not read" in capsys.readouterr().out

    def test_it_asks_a_child_process_not_this_one(self, monkeypatch):
        """This process has venvstudio imported already, so its own
        APP_VERSION cannot change no matter what pip just did."""
        _calls = []
        import subprocess as _sp

        class _R:
            returncode = 0
            stdout = "1.6.119\n"
        monkeypatch.setattr(_sp, "run",
                            lambda *a, **k: _calls.append(a[0]) or _R())
        assert cli._installed_version("/usr/bin/python3") == "1.6.119"
        assert _calls and _calls[0][0] == "/usr/bin/python3"
        assert "importlib.metadata" in " ".join(_calls[0])

    def test_a_failing_child_is_no_version(self, monkeypatch):
        import subprocess as _sp

        class _R:
            returncode = 1
            stdout = ""
        monkeypatch.setattr(_sp, "run", lambda *a, **k: _R())
        assert cli._installed_version("/usr/bin/python3") is None

    def test_no_interpreter_is_no_version(self):
        assert cli._installed_version("") is None


# ══════════════════════════════════════════════════════════════════════
# B244 / B245 — what the command says about the copy it is acting on
# ══════════════════════════════════════════════════════════════════════

class TestInstallFacts:

    def test_it_names_the_interpreter_that_will_change(self):
        _f = cli._install_facts("pip", "/x/src/cli.py", _CMD)
        assert _f["python"] == "/usr/bin/python3"

    def test_a_source_checkout_keeps_its_own_directory(self, monkeypatch):
        """The location line used to be the PARENT of the tree, while the
        advice below it said to cd into the tree."""
        monkeypatch.setattr(cli, "_install_facts", cli._install_facts)
        import importlib.metadata as _md

        def _boom(_n):
            raise _md.PackageNotFoundError(_n)
        monkeypatch.setattr(_md, "distribution", _boom)
        monkeypatch.setattr(_md, "version", _boom)
        _f = cli._install_facts("source", "/home/bayram/Github/VenvStudio", [])
        assert _f["location"] == "/home/bayram/Github/VenvStudio"

    def test_the_output_names_the_copy_the_interpreter_and_pypi(
            self, monkeypatch, capsys):
        monkeypatch.setattr(cli, "_install_method",
                            lambda: ("pip", "/x/src/cli.py", _CMD))
        monkeypatch.setattr(cli, "_latest_version",
                            lambda *_a, **_k: ("9.9.9", 0,
                                               [("the JSON API", "9.9.9", 0)]))
        cli._cmd_update(_Args(check=True))
        _out = capsys.readouterr().out
        assert "This copy" in _out
        assert "installed by" in _out
        assert "interpreter" in _out
        assert "PyPI" in _out
        assert "/usr/bin/python3" in _out

    def test_a_fresh_answer_is_called_fresh(self, monkeypatch, capsys):
        monkeypatch.setattr(cli, "_install_method",
                            lambda: ("pip", "/x/src/cli.py", _CMD))
        monkeypatch.setattr(cli, "_latest_version",
                            lambda *_a, **_k: ("9.9.9", 0,
                                               [("the JSON API", "9.9.9", 0)]))
        cli._cmd_update(_Args(check=True))
        assert "fresh" in capsys.readouterr().out

    def test_check_does_not_run_anything(self, monkeypatch, capsys):
        _ran = []
        monkeypatch.setattr(cli, "_install_method",
                            lambda: ("pip", "/x/src/cli.py", _CMD))
        monkeypatch.setattr(cli, "_latest_version",
                            lambda *_a, **_k: ("9.9.9", 0,
                                               [("the JSON API", "9.9.9", 0)]))
        monkeypatch.setattr(cli, "_run_upgrade",
                            lambda *a, **k: _ran.append(1) or 0)
        assert cli._cmd_update(_Args(check=True)) == 0
        assert _ran == []

    def test_the_no_cache_dir_flag_is_explained_before_it_runs(
            self, monkeypatch, capsys):
        monkeypatch.setattr(cli, "_install_method",
                            lambda: ("pip", "/x/src/cli.py", _CMD))
        monkeypatch.setattr(cli, "_latest_version",
                            lambda *_a, **_k: ("9.9.9", 0,
                                               [("the JSON API", "9.9.9", 0)]))
        cli._cmd_update(_Args(check=True))
        assert "its own cache of the index" in capsys.readouterr().out


# ══════════════════════════════════════════════════════════════════════
# B240 / B241 / B242 — the launcher every pip install actually runs
# ══════════════════════════════════════════════════════════════════════

class TestEnvCachePolicy:

    def _cfg(self, monkeypatch, tmp_path):
        import src.utils.platform_utils as _pu
        monkeypatch.setattr(_pu, "get_config_dir", lambda: tmp_path)
        import src.core.venv_manager_cache as _vc
        monkeypatch.setattr(_vc, "Path", pathlib.Path, raising=False)
        return tmp_path

    def test_a_plain_version_change_keeps_the_cache(self, monkeypatch, tmp_path):
        """The whole point of B213, which src/main.py never got."""
        from src.utils.constants import ENV_CACHE_SCHEMA
        _d = self._cfg(monkeypatch, tmp_path)
        (_d / "env_cache.json").write_text("{}", encoding="utf-8")
        (_d / ".venvstudio_last_version").write_text(
            json.dumps({"version": "1.6.118",
                        "cache_schema": ENV_CACHE_SCHEMA}), encoding="utf-8")
        _msg = apply_env_cache_policy()
        assert (_d / "env_cache.json").exists()
        assert "kept" in _msg

    def test_a_schema_change_drops_it(self, monkeypatch, tmp_path):
        _d = self._cfg(monkeypatch, tmp_path)
        (_d / "env_cache.json").write_text("{}", encoding="utf-8")
        (_d / ".venvstudio_last_version").write_text(
            json.dumps({"version": "1.6.118", "cache_schema": 1}),
            encoding="utf-8")
        _msg = apply_env_cache_policy()
        assert not (_d / "env_cache.json").exists()
        # B247: "layout", and it says it is not a version number
        assert "layout" in _msg and "not a version number" in _msg

    def test_a_plain_text_marker_earns_one_last_wipe(self, monkeypatch, tmp_path):
        _d = self._cfg(monkeypatch, tmp_path)
        (_d / "env_cache.json").write_text("{}", encoding="utf-8")
        (_d / ".venvstudio_last_version").write_text("1.6.110",
                                                     encoding="utf-8")
        apply_env_cache_policy()
        assert not (_d / "env_cache.json").exists()
        # and the marker it leaves behind is JSON, so the next launch keeps
        _after = json.loads((_d / ".venvstudio_last_version").read_text(
            encoding="utf-8"))
        assert "cache_schema" in _after

    def test_the_second_launch_keeps_the_cache(self, monkeypatch, tmp_path):
        _d = self._cfg(monkeypatch, tmp_path)
        apply_env_cache_policy()
        (_d / "env_cache.json").write_text("{}", encoding="utf-8")
        apply_env_cache_policy()
        assert (_d / "env_cache.json").exists()

    def test_the_marker_is_never_printed_raw(self, monkeypatch, tmp_path):
        """His log showed the whole JSON document inside the message."""
        _d = self._cfg(monkeypatch, tmp_path)
        (_d / ".venvstudio_last_version").write_text(
            json.dumps({"version": "1.6.117", "cache_schema": 1}),
            encoding="utf-8")
        _msg = apply_env_cache_policy()
        assert "{" not in _msg


def _uses_the_shared_policy(rel):
    _src = (_SRC / rel).read_text(encoding="utf-8")
    return "apply_env_cache_policy" in _src


class TestEveryLauncherUsesIt:
    """pyproject.toml points `vs` and `venvstudio` at src.main:main, so the
    fix in the repository's own main.py never reached a single pip
    install."""

    def test_the_installed_entry_point(self):
        assert _uses_the_shared_policy("main.py")

    def test_the_third_copy_is_gone(self):
        """B249. src/src_main.py was a third launcher that nothing imported
        -- not pyproject.toml, not the spec, not the workflow, not another
        module. It carried its own copy of the startup block, which is how
        B240 happened in the first place: a fix goes into one launcher and
        the one that actually runs keeps the old code. A copy nobody runs
        is not harmless; it is the next version of that bug, waiting."""
        assert not (_SRC / "src_main.py").exists()

    def test_none_of_them_still_compares_versions_by_hand(self):
        """The old block's own variable, so a comment quoting the message
        this replaced does not count as the code coming back."""
        for _rel in ("main.py",):
            _src = (_SRC / _rel).read_text(encoding="utf-8")
            assert "_version_marker" not in _src, _rel

    def test_the_repository_launcher_too(self):
        _root = _SRC.parent / "main.py"
        _src = _root.read_text(encoding="utf-8")
        assert "env_cache_wipe_reason" in _src or \
            "apply_env_cache_policy" in _src


# ══════════════════════════════════════════════════════════════════════
# B243 — one constant, defined once
# ══════════════════════════════════════════════════════════════════════

def test_the_cache_constants_are_defined_once():
    _t = ast.parse((_SRC / "utils" / "constants.py").read_text(encoding="utf-8"))
    _seen = {}
    for _n in _t.body:
        if isinstance(_n, ast.Assign):
            for _tgt in _n.targets:
                if isinstance(_tgt, ast.Name) and _tgt.id in (
                        "ENV_CACHE_SCHEMA", "ENV_CACHE_MIN_VERSION"):
                    _seen[_tgt.id] = _seen.get(_tgt.id, 0) + 1
    assert _seen == {"ENV_CACHE_SCHEMA": 1, "ENV_CACHE_MIN_VERSION": 1}, _seen
