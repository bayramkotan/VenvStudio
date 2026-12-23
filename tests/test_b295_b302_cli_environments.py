"""B295-B302: what `vs` said about environments it had not made itself."""

import json
from types import SimpleNamespace

import pytest

from src.core.pip_manager import PipManager
from src.core.venv_manager_common import installed_from_disk, venv_cfg_version
from src.utils import platform_utils as pu


def _venv(path, version="3.12.4", packages=()):
    (path / "bin").mkdir(parents=True)
    (path / "bin" / "python").write_text("")
    (path / "pyvenv.cfg").write_text(
        f"home = /usr/bin\nversion_info = {version}\n")
    site = path / "lib" / "python3.12" / "site-packages"
    site.mkdir(parents=True)
    for name, ver in packages:
        info = site / f"{name}-{ver}.dist-info"
        info.mkdir()
        (info / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {ver}\n\nName: no\n")
    return path


@pytest.fixture
def machine(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "venv").mkdir(parents=True)
    for name in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                 "XDG_CONFIG_HOME"):
        monkeypatch.setenv(name, str(home))
    monkeypatch.delenv("PIPX_HOME", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(pu, "_PIPX_HOME_CACHE", [None])
    monkeypatch.setattr(pu, "get_platform", lambda: "linux")
    from src.core.venv_manager import VenvManager
    monkeypatch.setattr(VenvManager, "_all_cache", None)
    monkeypatch.setattr(VenvManager, "_mem_envs", {})
    monkeypatch.setattr(VenvManager, "_mem_envs_valid", {})
    base = home / "venv"
    monkeypatch.setattr("src.commands.common._managers",
                        lambda: (None, VenvManager(base)))
    monkeypatch.setattr("src.cli._managers",
                        lambda: (None, VenvManager(base)))
    return base


def _list(capsys):
    from src.cli import _cmd_list
    assert _cmd_list(SimpleNamespace(json=True)) == 0
    return {row["name"]: row for row in json.loads(capsys.readouterr().out)}


def test_b295_b296_a_first_listing_is_complete(machine, capsys):
    _venv(machine / "ml", "3.12.4.final.0", [("numpy", "2.1.0"), ("six", "1.17.0")])
    row = _list(capsys)["ml"]
    assert (row["python"], row["packages"]) == ("3.12.4", 2)


def test_b296_the_release_level_is_not_part_of_the_version(tmp_path):
    assert venv_cfg_version(_venv(tmp_path / "e", "3.13.18.final.0")) == "3.13.18"


def test_b297_an_install_is_seen_by_the_next_listing(machine, capsys):
    from src.commands.common import _packages_changed
    from src.core.venv_manager import VenvManager
    env = _venv(machine / "ml", packages=[("numpy", "2.1.0")])
    vm = VenvManager(machine)
    vm.write_cache(env, "3.12.4", 1, "1 MB")
    assert _list(capsys)["ml"]["packages"] == 1
    info = env / "lib/python3.12/site-packages/six-1.17.0.dist-info"
    info.mkdir()
    _packages_changed(vm, SimpleNamespace(path=env))
    assert _list(capsys)["ml"]["packages"] == 2


@pytest.mark.parametrize("kind", ["poetry", "pdm", "pixi", "hatch"])
def test_b298_the_tool_that_owns_it_does_the_install(kind, tmp_path):
    from src.commands.common import _pip_manager_for
    info = SimpleNamespace(path=str(tmp_path), env_type=kind)
    assert _pip_manager_for(info).env_type == kind


def test_b301_pdm_and_pixi_keep_the_environment_inside(tmp_path):
    inner = _venv(tmp_path / "proj" / ".venv")
    assert pu.env_root(tmp_path / "proj") == inner
    pixi = tmp_path / "px" / ".pixi" / "envs" / "default"
    (pixi / "conda-meta").mkdir(parents=True)
    assert pu.env_root(tmp_path / "px") == pixi


def test_b301_an_environment_is_its_own_root(tmp_path):
    env = _venv(tmp_path / "e")
    _venv(env / ".venv")
    assert pu.env_root(env) == env


def test_b302_an_environment_without_pip_is_not_empty(tmp_path):
    env = _venv(tmp_path / "e", packages=[("rich", "14.0.0"), ("Pygments", "2.19.1")])
    assert installed_from_disk(env) == [("Pygments", "2.19.1"), ("rich", "14.0.0")]
    pm = PipManager(env)
    assert [p.name for p in pm.list_packages()] == ["Pygments", "rich"]
    assert "rich==14.0.0" in pm.freeze()
