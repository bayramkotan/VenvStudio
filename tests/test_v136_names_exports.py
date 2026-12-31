"""B306 - B311, v1.6.136: names, PYTHONPATH, clones, exports, --python 3.12."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import pytest

from src.core import env_export_text as text
from src.core.venv_manager import VenvManager
from src.core.venv_manager_common import env_name_problem

ROOT = Path(__file__).resolve().parents[1]
BAD = ["", ".", "..", "../x", "a/b", "a\\b", "C:x", "-x", ".hidden", " a", "a ", "a.", "a*", "a\nb"]


@pytest.mark.parametrize("name", BAD)
def test_b306_a_name_is_one_directory(name, tmp_path):
    base = tmp_path / "envs"
    (base / "ml" / "bin").mkdir(parents=True)
    vm = VenvManager(base)
    assert env_name_problem(name)
    assert not vm.create_venv(name)[0]
    assert not vm.rename_venv("ml", name)[0]
    assert not vm.clone_venv("ml", name)[0]
    assert not vm.rename_full_venv("ml", name)[0]
    assert [p.name for p in tmp_path.iterdir()] == ["envs"]
    assert [p.name for p in base.iterdir()] == ["ml"]


@pytest.mark.parametrize("name", ["ml", "my env", "a.b", "proje-3_12", "şükrü"])
def test_b306_ordinary_names_pass(name):
    assert env_name_problem(name) == ""


def test_b307_pythonpath_is_not_the_environment(monkeypatch, tmp_path):
    from src.core.conflict_resolver import installed_requirements
    from src.core.venv_manager_common import _run
    info = tmp_path / "ghost-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: ghost\nVersion: 1.0\n")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    assert "ghost" not in installed_requirements(sys.executable)
    out = _run([sys.executable, "-c", "import sys; print(sys.path)"],
               capture_output=True, text=True).stdout
    assert str(tmp_path) not in out


def test_b308_a_clone_keeps_the_python(monkeypatch, tmp_path):
    vm = VenvManager(tmp_path)
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(tmp_path / "a")], check=True)
    asked = {}

    def create(name, python_path=None, **_kw):
        asked["python"] = python_path
        return False, "stop here"
    from src.core import venv_manager_clone as clone
    real = clone._run
    monkeypatch.setattr(clone, "_run", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", "")
                        if "freeze" in cmd else real(cmd, **kw))
    monkeypatch.setattr(vm, "create_venv", create)
    vm.clone_venv("a", "b")
    assert asked["python"] and Path(asked["python"]).is_file()
    assert tmp_path not in Path(asked["python"]).parents


def test_b309_a_path_with_a_space_is_one_word():
    from src.commands.common import _shell_path
    assert _shell_path("/v/ml/bin/activate", "bash") == "/v/ml/bin/activate"
    assert _shell_path("/v/my env/activate", "bash") == "'/v/my env/activate'"
    assert _shell_path("C:\\v\\my env\\a.bat", "cmd") == '"C:\\v\\my env\\a.bat"'
    assert _shell_path("C:\\it's me\\a.ps1", "powershell") == "& 'C:\\it''s me\\a.ps1'"


def test_b310_a_version_finds_an_interpreter(monkeypatch):
    from src.commands import common
    from src.utils import platform_utils
    monkeypatch.setattr(platform_utils, "find_system_pythons", lambda: [
        ("3.13.1", "/p/313"), ("3.12.9", "/p/3129"), ("3.1.4", "/p/31")])
    assert common._python_by_version("3.12") == "/p/3129"
    assert common._python_by_version("3.1") == "/p/31"
    assert common._python_by_version("3.99") is None


def test_b311_the_exported_project_can_be_built():
    freeze = '-e git+https://x/y@z#egg=y\nsix==1.17.0\nfoo==1 ; sys_platform == "win32"\n'
    out = text.pyproject(freeze)
    tomllib = pytest.importorskip("tomllib")
    data = tomllib.loads(out)
    assert data["build-system"]["build-backend"] == "setuptools.build_meta"
    assert data["project"]["dependencies"] == ["six==1.17.0", 'foo==1 ; sys_platform == "win32"']


def test_b311_nobody_writes_the_backend_that_does_not_exist():
    for path in (ROOT / "src").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "setuptools.backends" not in source, path
        assert "version: '3.8'" not in source, path


def test_the_release_does_not_wait_for_macos():
    yml = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    release = re.search(r"(?ms)^  release:\n(.*?)^  [\w-]+:\n", yml).group(1)
    assert "build-macos" not in re.search(r"needs: (.*)", release).group(1)
    assert "macos-14" not in yml
    # Every step of the macOS job may fail, and so may the job: without a
    # machine no step runs at all.
    mac = re.search(r"(?ms)^  build-macos:\n(.*?)^  [\w-]+:\n", yml).group(1)
    assert mac.count("continue-on-error: true") == 5
    assert "macos-latest" not in yml
