"""Tests for the rename and clone guards — B215 and B216.

rename_venv and clone_venv guarded pipx, Poetry and conda, and let hatch,
PDM and pixi fall through to the plain-venv path. Those three keep the
PROJECT in one place and the real environment in another: hatch under
~/.local/share/hatch/env/virtual/<name>/, PDM and pixi under the project's
own cache.

MEASURED before the fix, with a folder and env_type='hatch':

    rename -> ok=True, folder moved
    banner: "Renamed 'old' -> 'new' ... Scripts + pyvenv.cfg updated"

which is not true of a venv that is not in that folder. The real
environment stayed behind under the old name, the marker's hatch_env_path
no longer matched it, and hatch - which derives the name from the project -
would build a new, empty environment on the next command. That is
v1.6.57's fourth bug arriving by another door.

Cloning copied the project folder and its marker, so two projects claimed
one environment and installing into either changed both.

No Qt: these import venv_manager only, which works under conftest's stub.
"""
import pytest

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
