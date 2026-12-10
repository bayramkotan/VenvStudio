"""Tests for `vs update` — B203 and B217.

B203. Bayram ran `vs update`, was told he was on the latest version, and
five minutes later a plain `pip install -U` found a newer one. MEASURED
against pypi.org:

    /pypi/venvstudio/json   Cache-Control: max-age=900, public
    /simple/venvstudio/     Cache-Control: max-age=600, public

PyPI asks CDNs to hold those for fifteen and ten minutes, so one endpoint
can be a quarter of an hour out of date. Both are asked now and the newer
answer wins; they expire at different times, so one being stale no longer
decides the outcome.

B203 also fixes the command `vs update` prints: on a PEP 668 system the
bare `pip install --upgrade` is refused, and VenvStudio was printing the
bare one while its own user had long since added --break-system-packages
to his shell alias by hand.

B217. For a system-wide install `vs update` printed a sudo command and
stopped, on the reasoning that a program the user did not start as root
should not ask for a password. That reasoning is right in the GUI, where
a sudo prompt has no terminal to ask in -- v1.6.57 spent five numbered
bugs on exactly that. It is wrong in a terminal, where pacman, apt and
npm -g all ask the same way. It offers now, and still takes no for an
answer.

No Qt needed.
"""
import sys

import pytest

from src import cli


# ── B203: two views of PyPI ────────────────────────────────────────────

def test_versions_are_read_off_filenames():
    _files = [
        {"filename": "venvstudio-1.6.116-py3-none-any.whl"},
        {"filename": "venvstudio-1.6.115.tar.gz"},
        {"filename": "venvstudio-1.6.99-py3-none-any.whl"},
    ]
    assert cli._versions_from_simple(_files) == {"1.6.116", "1.6.115", "1.6.99"}


def test_the_newest_filename_is_picked_by_number():
    """The v1.6.97 lesson, in the place it would bite next.

    As text, 1.6.99 sorts above 1.6.116 -- so a plain max() here would
    report an old version as the newest and `vs update` would tell the
    user they were ahead of PyPI.
    """
    _files = [{"filename": f"venvstudio-{_v}-py3-none-any.whl"}
              for _v in ("1.6.99", "1.6.116", "1.6.98")]
    _vers = cli._versions_from_simple(_files)
    assert max(_vers, key=cli._version_key) == "1.6.116"
    assert max(_vers) == "1.6.99"          # what the naive version would say


def test_rubbish_filenames_are_skipped_not_raised_on():
    assert cli._versions_from_simple([{"filename": "nohyphens.whl"}]) == set()
    assert cli._versions_from_simple([]) == set()
    assert cli._versions_from_simple(None) == set()


def _two_sources(monkeypatch, json_answer, simple_answer):
    def _j(_t):
        if json_answer is None:
            raise OSError("json endpoint down")
        return json_answer

    def _s(_t):
        if simple_answer is None:
            raise OSError("simple endpoint down")
        return simple_answer
    monkeypatch.setattr(cli, "_pypi_latest_json", _j)
    monkeypatch.setattr(cli, "_pypi_latest_simple", _s)


def test_a_stale_endpoint_no_longer_decides_the_answer(monkeypatch):
    """The actual bug: one cached view said the old version was newest."""
    _two_sources(monkeypatch, ("1.6.115", 840), ("1.6.116", 0))
    _v, _age, _sources = cli._latest_version()
    assert _v == "1.6.116"
    assert len(_sources) == 2


def test_the_newer_wins_whichever_endpoint_has_it(monkeypatch):
    _two_sources(monkeypatch, ("1.6.116", 0), ("1.6.115", 600))
    assert cli._latest_version()[0] == "1.6.116"


def test_one_endpoint_down_is_still_an_answer(monkeypatch):
    _two_sources(monkeypatch, None, ("1.6.116", 12))
    _v, _age, _sources = cli._latest_version()
    assert _v == "1.6.116"
    assert len(_sources) == 1


def test_both_endpoints_down_is_unknown_not_up_to_date(monkeypatch):
    """None means unknown. Reporting "up to date" from a failed check is
    the one answer that must never be given."""
    _two_sources(monkeypatch, None, None)
    assert cli._latest_version() is None


def test_the_age_of_the_chosen_answer_is_reported(monkeypatch):
    _two_sources(monkeypatch, ("1.6.116", 480), ("1.6.115", 0))
    _v, _age, _ = cli._latest_version()
    assert (_v, _age) == ("1.6.116", 480)


# ── B203: a command that actually runs ─────────────────────────────────

def _method_for(monkeypatch, tmp_path, externally_managed):
    """_install_method as if this file were an installed copy."""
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
    import src.utils.platform_utils as _pu
    monkeypatch.setattr(_pu, "externally_managed",
                        lambda: externally_managed, raising=False)
    return cli._install_method()


def test_pep668_system_gets_break_system_packages(monkeypatch, tmp_path):
    """His own alias carries this flag because the bare command fails on
    CachyOS. VenvStudio was printing the bare one."""
    _m, _where, _cmd = _method_for(monkeypatch, tmp_path, True)
    assert "--break-system-packages" in _cmd


def test_an_ordinary_system_does_not_get_the_flag(monkeypatch, tmp_path):
    _m, _where, _cmd = _method_for(monkeypatch, tmp_path, False)
    assert "--break-system-packages" not in _cmd


def test_the_command_upgrades_venvstudio_with_this_interpreter(monkeypatch, tmp_path):
    _m, _where, _cmd = _method_for(monkeypatch, tmp_path, False)
    assert _cmd[:4] == [sys.executable, "-m", "pip", "install"]
    assert "venvstudio" in _cmd


# ── B217: how to become root, and when not to try ──────────────────────

def test_windows_is_not_offered_sudo(monkeypatch):
    """Windows has no sudo by default, and re-launching through runas
    opens a separate console whose output nobody sees."""
    import platform as _plat
    monkeypatch.setattr(_plat, "system", lambda: "Windows")
    assert cli._elevation_cmd() is None


def test_sudo_is_used_where_it_exists(monkeypatch):
    import platform as _plat
    import shutil as _sh
    monkeypatch.setattr(_plat, "system", lambda: "Linux")
    monkeypatch.setattr(_sh, "which", lambda c: "/usr/bin/sudo" if c == "sudo" else None)
    assert cli._elevation_cmd() == ["/usr/bin/sudo"]


def test_doas_is_accepted_too(monkeypatch):
    import platform as _plat
    import shutil as _sh
    monkeypatch.setattr(_plat, "system", lambda: "OpenBSD")
    monkeypatch.setattr(_sh, "which", lambda c: "/usr/bin/doas" if c == "doas" else None)
    assert cli._elevation_cmd() == ["/usr/bin/doas"]


def test_no_elevation_available_is_not_an_error(monkeypatch):
    import platform as _plat
    import shutil as _sh
    monkeypatch.setattr(_plat, "system", lambda: "Linux")
    monkeypatch.setattr(_sh, "which", lambda _c: None)
    assert cli._elevation_cmd() is None


# ── B217: what `vs update` does about it ───────────────────────────────

class _Args:
    def __init__(self, check=False, yes=False):
        self.check = check
        self.yes = yes


@pytest.fixture
def root_install(monkeypatch):
    """A system-wide install with a newer version waiting."""
    _cmd = ["/usr/bin/python", "-m", "pip", "install", "--upgrade", "venvstudio"]
    monkeypatch.setattr(cli, "_install_method",
                        lambda: ("pip-root", "/usr/lib/python3.14/site-packages/src/cli.py", _cmd))
    monkeypatch.setattr(cli, "_latest_version",
                        lambda *_a, **_kw: ("9.9.9", 0, [("the JSON API", "9.9.9", 0)]))
    monkeypatch.setattr(cli, "_elevation_cmd", lambda: ["/usr/bin/sudo"])
    _ran = []
    monkeypatch.setattr(cli, "_run_upgrade",
                        lambda cmd, elevated=False: _ran.append((list(cmd), elevated)) or 0)
    # B260. The version read back after the upgrade has to be faked too.
    # Without this the fixture stopped at the machine's own package
    # database: B238 made `vs update` verify the upgrade by asking a fresh
    # interpreter what version is installed, and _python_for() hands it
    # the fixture's "/usr/bin/python" -- a real interpreter. On a machine
    # with venvstudio installed system-wide that answered 1.6.x, the
    # function correctly reported "pip upgraded nothing" and returned 1,
    # and these tests failed for a reason that had nothing to do with
    # what they are about. In a container with no venvstudio installed the
    # read failed instead, took the "could not read it back" branch, and
    # returned 0 -- so the suite passed in CI and failed on his laptop.
    # The pip run is faked here, so the result of that run is fixture
    # data like everything else; the real read-back has its own tests
    # below (test_a_failed_upgrade_reports_its_exit_code) and in
    # test_b238_b245.py.
    monkeypatch.setattr(cli, "_installed_version", lambda *_a, **_kw: "9.9.9")
    return _ran


def test_a_system_install_is_offered_and_run(monkeypatch, root_install, capsys):
    """The defect. It printed the command and stopped."""
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    assert cli._cmd_update(_Args(yes=True)) == 0
    assert len(root_install) == 1
    _cmd, _elevated = root_install[0]
    assert _elevated is True
    assert "venvstudio" in _cmd


def test_saying_no_runs_nothing(monkeypatch, root_install):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr("builtins.input", lambda _p="": "n")
    assert cli._cmd_update(_Args()) == 1
    assert root_install == []


def test_saying_yes_runs_it(monkeypatch, root_install):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr("builtins.input", lambda _p="": "y")
    assert cli._cmd_update(_Args()) == 0
    assert len(root_install) == 1


def test_check_only_never_runs_anything(monkeypatch, root_install):
    """`vs update -c` asks a question; it does not change the machine."""
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    assert cli._cmd_update(_Args(check=True)) == 0
    assert root_install == []


def test_a_pipe_is_never_asked_for_a_password(monkeypatch, root_install, capsys):
    """Scheduled or piped, nobody is there to type one, and sudo would
    hang or fail confusingly."""
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    assert cli._cmd_update(_Args(yes=True)) == 0
    assert root_install == []
    assert "not an interactive terminal" in capsys.readouterr().out


def test_without_sudo_it_still_prints_the_command(monkeypatch, root_install, capsys):
    monkeypatch.setattr(cli, "_elevation_cmd", lambda: None)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    assert cli._cmd_update(_Args(yes=True)) == 0
    assert root_install == []
    _out = capsys.readouterr().out
    assert "venvstudio" in _out
    assert "elevated terminal" in _out


def test_a_failed_upgrade_reports_its_exit_code(monkeypatch, root_install):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(cli, "_run_upgrade", lambda cmd, elevated=False: 7)
    assert cli._cmd_update(_Args(yes=True)) == 7


def test_already_current_does_not_offer_anything(monkeypatch, root_install):
    from src.utils.constants import APP_VERSION
    monkeypatch.setattr(cli, "_latest_version",
                        lambda *_a, **_kw: (APP_VERSION, 0, [("the JSON API", APP_VERSION, 0)]))
    assert cli._cmd_update(_Args(yes=True)) == 0
    assert root_install == []


def test_an_unreachable_pypi_is_not_an_upgrade(monkeypatch, root_install):
    monkeypatch.setattr(cli, "_latest_version", lambda *_a, **_kw: None)
    assert cli._cmd_update(_Args(yes=True)) == 1
    assert root_install == []


def test_the_cache_age_is_shown(monkeypatch, root_install, capsys):
    """"Already up to date" can mean "nothing newer existed a quarter of
    an hour ago", which is what sent him looking for a cache to clear."""
    monkeypatch.setattr(cli, "_latest_version",
                        lambda *_a, **_kw: ("9.9.9", 480, [("the JSON API", "9.9.9", 480)]))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    cli._cmd_update(_Args())
    _out = capsys.readouterr().out
    # B244 prints the age per endpoint: "the JSON API v9.9.9   cached 8m 0s"
    assert "cached 8m 0s" in _out


def test_disagreeing_endpoints_are_called_out(monkeypatch, root_install, capsys):
    monkeypatch.setattr(cli, "_latest_version",
                        lambda *_a, **_kw: ("9.9.9", 0, [("the JSON API", "9.9.8", 700),
                                                         ("the simple index", "9.9.9", 0)]))
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    cli._cmd_update(_Args())
    assert "one is stale" in capsys.readouterr().out
