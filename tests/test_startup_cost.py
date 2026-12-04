"""Tests for the two things every launch paid for — B212 and B213.

B212: get_pipx_home started pipx, a Python program, to be told a directory
path. MEASURED with cProfile on a folder of eight environments, v1.6.115:

    list_venvs_fast   1305 ms
      get_pipx_home   1264 ms   <- one call
      get_venv_size     26 ms   <- all eight
      package counts     6 ms   <- all eight

After B205 made the per-environment work nearly free, that single call was
the whole startup scan. The reason it had to ask pipx is in the test below:
the candidate list predated pipx 1.5 and therefore missed on the machines
it was written for.

B213: env_cache.json was deleted whenever APP_VERSION changed, so the first
launch after every release rescanned everything. From Bayram's log,
v1.6.113: 2547 ms with the cache dropped against 386 ms with it intact.

Neither test needs Qt, a network or a real pipx.
"""
import os

import pytest

from src.core.venv_manager_cache import env_cache_wipe_reason, version_key
from src.utils import platform_utils as pu


@pytest.fixture(autouse=True)
def forget_pipx_home():
    """Every test starts with nothing remembered."""
    pu.invalidate_pipx_home_cache()
    yield
    pu.invalidate_pipx_home_cache()


@pytest.fixture
def no_subprocess(monkeypatch):
    """Make any attempt to start pipx a test failure.

    The whole point of B212 is that an ordinary machine answers from the
    disk. A test that merely checks the returned path would still pass if
    the subprocess came back — so forbid it instead.
    """
    def _boom(*_a, **_kw):
        raise AssertionError("a subprocess was started; the disk should have answered")
    monkeypatch.setattr(pu, "get_pipx_executable", _boom)
    return _boom


def set_home(monkeypatch, path):
    """Point "~" at a temporary directory on every platform.

    These tests set HOME and then expect os.path.expanduser("~") to follow.
    It does on POSIX; on Windows ntpath.expanduser reads USERPROFILE, so
    HOME alone left expanduser pointing at the real user directory, the
    candidate list was built from it, and the test either found the real
    machine's pipx or fell through to the subprocess it had forbidden.

    LOCALAPPDATA and APPDATA go with it: _pipx_home_candidates offers
    %LOCALAPPDATA%\\pipx before ~/.local/pipx, so a developer who has pipx
    installed for real would have had their own directory answer the test.
    """
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.setenv("USERPROFILE", str(path))
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("APPDATA", raising=False)


def make_pipx_home(root, name, with_venvs=True):
    _p = root / name
    (_p / "venvs").mkdir(parents=True) if with_venvs else _p.mkdir(parents=True)
    return _p


# ── B212: where pipx actually keeps its venvs ──────────────────────────

def test_the_modern_default_is_found(tmp_path, monkeypatch, no_subprocess):
    """The bug itself.

    pipx >= 1.5 puts its venvs in $XDG_DATA_HOME/pipx — ~/.local/share/pipx.
    The old candidate list had ~/pipx and ~/.local/pipx only, so on a
    current machine it found nothing and fell through to the subprocess.
    MEASURED on Bayram's own machine: his pipx home is
    /home/bayram/.local/share/pipx.
    """
    _home = tmp_path / "home"
    _want = make_pipx_home(_home / ".local" / "share", "pipx")
    monkeypatch.setenv("HOME", str(_home))
    monkeypatch.setenv("USERPROFILE", str(_home))
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    assert pu.get_pipx_home() == str(_want)


def test_xdg_data_home_is_respected(tmp_path, monkeypatch, no_subprocess):
    _home = tmp_path / "home"
    _home.mkdir()
    _xdg = tmp_path / "elsewhere"
    _want = make_pipx_home(_xdg, "pipx")
    monkeypatch.setenv("HOME", str(_home))
    monkeypatch.setenv("XDG_DATA_HOME", str(_xdg))
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    assert pu.get_pipx_home() == str(_want)


def test_the_old_layout_still_works(tmp_path, monkeypatch, no_subprocess):
    """Someone on pipx < 1.5 must not be broken by the new order."""
    _home = tmp_path / "home"
    _want = make_pipx_home(_home / ".local", "pipx")
    set_home(monkeypatch, _home)
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    assert pu.get_pipx_home() == str(_want)


def test_the_modern_default_wins_when_both_exist(tmp_path, monkeypatch, no_subprocess):
    """An upgraded machine can have both. pipx uses the new one, so do we."""
    _home = tmp_path / "home"
    _old = make_pipx_home(_home / ".local", "pipx")
    _new = make_pipx_home(_home / ".local" / "share", "pipx")
    set_home(monkeypatch, _home)
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    assert pu.get_pipx_home() == str(_new)


def test_the_env_var_beats_everything(tmp_path, monkeypatch, no_subprocess):
    _home = tmp_path / "home"
    make_pipx_home(_home / ".local" / "share", "pipx")
    _explicit = tmp_path / "explicit"
    _explicit.mkdir()
    monkeypatch.setenv("HOME", str(_home))
    monkeypatch.setenv("PIPX_HOME", str(_explicit))
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    assert pu.get_pipx_home() == str(_explicit)


def test_the_settings_override_beats_the_env_var(tmp_path, monkeypatch, no_subprocess):
    monkeypatch.setenv("PIPX_HOME", str(tmp_path))
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: "/from/settings")
    assert pu.get_pipx_home() == "/from/settings"


# ── B212: asking once ──────────────────────────────────────────────────

def test_the_answer_is_remembered(tmp_path, monkeypatch):
    """Six call sites were each paying for this, and it cannot change
    while the program runs."""
    _home = tmp_path / "home"
    make_pipx_home(_home / ".local" / "share", "pipx")
    monkeypatch.setenv("HOME", str(_home))
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    _calls = []
    monkeypatch.setattr(pu, "_get_config_path_override",
                        lambda *_a: _calls.append(1) or None)
    first = pu.get_pipx_home()
    for _ in range(10):
        assert pu.get_pipx_home() == first
    assert len(_calls) == 1


def test_a_missing_pipx_is_remembered_too(tmp_path, monkeypatch):
    """None is an answer. Re-deriving it would start pipx again, every
    time, on a machine that has no pipx at all."""
    _home = tmp_path / "home"
    _home.mkdir()
    set_home(monkeypatch, _home)
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    _tries = []
    monkeypatch.setattr(pu, "get_pipx_executable",
                        lambda: _tries.append(1) or None)
    assert pu.get_pipx_home() is None
    assert pu.get_pipx_home() is None
    assert len(_tries) == 1


def test_changing_the_setting_forgets_the_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: "/first")
    assert pu.get_pipx_home() == "/first"
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: "/second")
    assert pu.get_pipx_home() == "/first"        # still remembered
    pu.invalidate_pipx_home_cache()
    assert pu.get_pipx_home() == "/second"


def test_pipx_is_still_asked_when_the_disk_cannot_answer(tmp_path, monkeypatch):
    """The case the subprocess was always for: a home none of the usual
    places knows about."""
    _home = tmp_path / "home"
    _home.mkdir()
    _odd = tmp_path / "somewhere" / "odd"
    _odd.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(_home))
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(pu, "_get_config_path_override", lambda *_a: None)
    monkeypatch.setattr(pu, "get_pipx_executable", lambda: "/usr/bin/pipx")

    class _R:
        returncode = 0
        stdout = str(_odd) + "\n"
    monkeypatch.setattr(pu.subprocess if hasattr(pu, "subprocess") else os,
                        "name", os.name, raising=False)
    import subprocess as _sp
    monkeypatch.setattr(_sp, "run", lambda *_a, **_kw: _R())
    assert pu.get_pipx_home() == str(_odd)


def test_candidate_order_is_what_pipx_would_pick(tmp_path, monkeypatch):
    set_home(monkeypatch, "/h")
    monkeypatch.setenv("XDG_DATA_HOME", "/xdg")
    _c = pu._pipx_home_candidates()
    assert _c[0] == os.path.join("/xdg", "pipx")
    assert os.path.join("/h", ".local", "pipx") in _c
    assert os.path.join("/h", "pipx") in _c
    assert all(_p for _p in _c), "empty candidates must be dropped, not kept"


# ── B213: when the environment cache should be thrown away ─────────────

def test_a_plain_version_change_keeps_the_cache(tmp_path):
    """The defect. Every release used to cost a full rescan."""
    assert env_cache_wipe_reason("1.6.115", 2, 2, "1.4.96") == ""
    assert env_cache_wipe_reason("1.6.114", 2, 2, "1.4.96") == ""
    assert env_cache_wipe_reason("2.0.0", 2, 2, "1.4.96") == ""


def test_a_schema_change_drops_the_cache():
    """What the wipe is actually for: a cached field changing meaning.

    B247 renamed this in the message: the user reads the log, and "cache
    schema None -> 2" next to a version number on every other line reads
    as a version. It says "cache layout" now and says outright that it is
    not one.
    """
    assert "layout" in env_cache_wipe_reason("1.6.115", 2, 3, "1.4.96")


def test_a_marker_from_before_this_change_drops_the_cache_once():
    """Pre-B213 markers were plain text and recorded no schema. One last
    wipe, then version changes stop costing anything."""
    assert env_cache_wipe_reason("1.6.115", None, 2, "1.4.96") != ""


def test_a_cache_older_than_the_floor_still_goes():
    """v1.4.96 is where the pip-list race was fixed — the original reason
    the wipe existed."""
    assert env_cache_wipe_reason("1.4.95", 2, 2, "1.4.96") != ""
    assert env_cache_wipe_reason("1.3.0", 2, 2, "1.4.96") != ""
    assert env_cache_wipe_reason("1.4.96", 2, 2, "1.4.96") == ""


def test_an_unreadable_version_drops_the_cache():
    """Unknown provenance sorts oldest, which is the safe direction."""
    assert env_cache_wipe_reason("", 2, 2, "1.4.96") != ""
    assert env_cache_wipe_reason("not-a-version", 2, 2, "1.4.96") != ""
    assert env_cache_wipe_reason(None, 2, 2, "1.4.96") != ""


def test_the_reason_says_which_it_was():
    """It is logged, and "why did my cache disappear" must be answerable."""
    _why = env_cache_wipe_reason("1.6.115", 1, 2, "1.4.96")
    assert "layout" in _why
    assert "not a version number" in _why
    assert "older than" in env_cache_wipe_reason("1.2.0", 2, 2, "1.4.96")


# ── B213: the comparison itself ────────────────────────────────────────

def test_versions_compare_as_numbers_not_as_text():
    """1.6.113 is newer than 1.6.99. As strings it is the other way round,
    which is how a release once believed itself current."""
    assert version_key("1.6.113") > version_key("1.6.99")
    assert version_key("1.6.100") > version_key("1.6.97")
    assert version_key("2.0.0") > version_key("1.9.9")


def test_an_unreadable_version_sorts_oldest():
    assert version_key("") == (0, 0, 0)
    assert version_key("rubbish") == (0, 0, 0)
    assert version_key(None) == (0, 0, 0)
    assert version_key("1.4.96") > version_key("")
