"""Tests for B214, B215 and B216.

B214 — the Settings page asked the same question three times per tool.
MEASURED by counting every subprocess started while the page was built,
VenvStudio v1.6.115:

    SettingsPage(): 2340 ms, 52 subprocess, 2098 ms in them
      pip show rich / textual / prompt_toolkit — 3 calls each, 1951 ms

After: 1035 ms, 36 subprocess, 3 pip show calls.

B215 / B216 — rename and clone guarded pipx, Poetry and conda, and let
hatch, PDM and pixi fall through to the plain-venv path. Those three keep
the project in one place and the real environment in another, so a folder
rename orphans the environment and a folder copy gives two projects one
environment.

No Qt needed.
"""
import pytest

from src.core import cli_tools_manager as ctm


@pytest.fixture(autouse=True)
def forget_versions():
    ctm.invalidate_tool_version_cache()
    yield
    ctm.invalidate_tool_version_cache()


# ── B214: ask once ─────────────────────────────────────────────────────

def test_the_answer_is_remembered(monkeypatch):
    """The defect. _make_pip_card asked twice by itself, and the card is
    built once per section that shows it."""
    _asked = []
    monkeypatch.setattr(ctm, "_get_tool_version_uncached",
                        lambda t: _asked.append(t) or "1.2.3")
    assert ctm.get_tool_version("rich") == "1.2.3"
    for _ in range(10):
        assert ctm.get_tool_version("rich") == "1.2.3"
    assert _asked == ["rich"]


def test_is_tool_installed_costs_nothing_after_the_first_look(monkeypatch):
    _asked = []
    monkeypatch.setattr(ctm, "_get_tool_version_uncached",
                        lambda t: _asked.append(t) or "9.9")
    ctm.get_tool_version("textual")
    assert ctm.is_tool_installed("textual") is True
    assert len(_asked) == 1


def test_a_missing_tool_is_remembered_too(monkeypatch):
    """The expensive case. When a package is absent, importlib.metadata
    raises, find_spec misses, and `pip show` is started to confirm it --
    about 200 ms a go. Re-deriving "no" is what cost the most."""
    _asked = []
    monkeypatch.setattr(ctm, "_get_tool_version_uncached",
                        lambda t: _asked.append(t) or None)
    assert ctm.get_tool_version("prompt-toolkit") is None
    assert ctm.is_tool_installed("prompt-toolkit") is False
    assert ctm.get_tool_version("prompt-toolkit") is None
    assert len(_asked) == 1


def test_each_tool_is_remembered_separately(monkeypatch):
    monkeypatch.setattr(ctm, "_get_tool_version_uncached", lambda t: f"v-{t}")
    assert ctm.get_tool_version("starship") == "v-starship"
    assert ctm.get_tool_version("oh-my-posh") == "v-oh-my-posh"


def test_installing_forgets_that_tool_only(monkeypatch):
    """_cli_done calls this. The other tools' answers are still good."""
    _versions = {"rich": None, "textual": "1.0"}
    monkeypatch.setattr(ctm, "_get_tool_version_uncached", lambda t: _versions[t])
    assert ctm.get_tool_version("rich") is None
    assert ctm.get_tool_version("textual") == "1.0"
    _versions["rich"] = "13.7.0"
    assert ctm.get_tool_version("rich") is None        # still remembered
    ctm.invalidate_tool_version_cache("rich")
    assert ctm.get_tool_version("rich") == "13.7.0"
    assert ctm.get_tool_version("textual") == "1.0"


def test_forgetting_everything_works(monkeypatch):
    _v = ["a"]
    monkeypatch.setattr(ctm, "_get_tool_version_uncached", lambda t: _v[0])
    assert ctm.get_tool_version("rich") == "a"
    _v[0] = "b"
    ctm.invalidate_tool_version_cache()
    assert ctm.get_tool_version("rich") == "b"


def test_forgetting_a_tool_nobody_asked_about_is_harmless():
    ctm.invalidate_tool_version_cache("never-looked-up")


def test_the_lookup_itself_is_still_reachable(monkeypatch):
    """The cache wraps the real thing rather than replacing it, so the
    uncached path stays testable and stays used."""
    assert callable(ctm._get_tool_version_uncached)
    assert ctm._get_tool_version_uncached("not-a-real-tool") is None


# ── B215 / B216: the backends whose environment is somewhere else ──────

TWO_PLACE = ("hatch", "pdm", "pixi")


@pytest.fixture
def manager(tmp_path):
    from pathlib import Path
    from src.core.venv_manager import VenvManager
    return VenvManager(Path(tmp_path))


@pytest.mark.parametrize("env_type", TWO_PLACE)
def test_rename_refuses_for_a_two_place_backend(manager, tmp_path, env_type):
    """The defect.

    With no guard, these reached the folder-rename path below: the project
    folder was renamed, the real environment stayed behind under the old
    name, and the tool -- which derives the name from the project -- built
    a new, empty one on the next command. That is v1.6.57's fourth bug.
    """
    _src = tmp_path / "old"
    _src.mkdir()
    ok, msg = manager.rename_venv("old", "new", str(_src), env_type)
    assert ok is False
    assert env_type in msg.lower()
    assert _src.exists(), "the folder must not have been renamed"
    assert not (tmp_path / "new").exists()


@pytest.mark.parametrize("env_type", TWO_PLACE)
def test_the_refusal_says_what_to_do_instead(manager, tmp_path, env_type):
    """A refusal that does not say where the name comes from just looks
    like a missing feature."""
    (tmp_path / "old").mkdir()
    _ok, msg = manager.rename_venv("old", "new", str(tmp_path / "old"), env_type)
    assert ("pyproject.toml" in msg) or ("pixi.toml" in msg)
    assert "name" in msg


@pytest.mark.parametrize("env_type", TWO_PLACE)
def test_clone_refuses_for_a_two_place_backend(manager, tmp_path, env_type):
    """Copying the project folder copies its marker, so the clone points
    at the SOURCE's environment -- installing into one changes the other."""
    _src = tmp_path / "src"
    _src.mkdir()
    ok, msg = manager.clone_venv("src", "copy", None, str(_src), env_type)
    assert ok is False
    assert env_type in msg.lower()
    assert not (tmp_path / "copy").exists()


@pytest.mark.parametrize("env_type", ("pipx", "poetry", "conda"))
def test_the_backends_that_already_refused_still_refuse(manager, tmp_path, env_type):
    """The new branch must sit beside the existing guards, not in front
    of them."""
    (tmp_path / "old").mkdir()
    ok, _msg = manager.rename_venv("old", "new", str(tmp_path / "old"), env_type)
    assert ok is False


def test_a_plain_venv_is_still_renamed(manager, tmp_path):
    """The guard must not catch the backends it is not about."""
    _src = tmp_path / "old"
    _src.mkdir()
    (_src / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
    ok, _msg = manager.rename_venv("old", "new", str(_src), "venv")
    assert ok is True
    assert (tmp_path / "new").exists()
    assert not _src.exists()
