"""B19: `vs learn`, `vs tools install/remove`, `vs project`; B288-B291."""

import os
import sys

import pytest

from src.commands import learn
from src.core import projects, tool_install

posix_only = pytest.mark.skipif(sys.platform == "win32",
                                reason="symlink layout of pipx on POSIX")


# ── projects ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize("text,expected", [
    ('dependencies = ["uvicorn[standard]", "httpx"]\n',
     ["uvicorn[standard]", "httpx"]),
    ("dependencies = [\n  'a', # \"not this\" ]\n  'b',\n]\n", ["a", "b"]),
    ("dependencies = []\n", []),
    ('description = "manages dependencies [fast]"\n', None),
    ('[tool.poetry.dependencies]\npython = "^3.11"\nrequests = "*"\n'
     'rich = {version="*"}\n\n[tool.poetry.group.dev]\nx = "1"\n',
     ["requests", "rich"]),
    ('[dependencies]\npython = "3.12.*"\nnumpy = "*"\n', ["numpy"]),
])
def test_b289_declared_dependencies(text, expected):
    assert projects.declared_dependencies(text) == expected


def test_projects_module_needs_no_qt():
    with open(projects.__file__, encoding="utf-8") as fh:
        assert "import PySide6" not in fh.read().replace("from PySide6", "import PySide6")


# ── tools ─────────────────────────────────────────────────────────────────
def _find(**have):
    return lambda name: have.get(name)


def test_pipx_comes_before_pip():
    plans = tool_install.install_plan(
        "poetry", find=_find(pipx="/b/pipx"), python="py", platform="linux")
    assert plans[0] == ["/b/pipx", "install", "poetry"]
    assert plans[-1][:4] == ["py", "-m", "pip", "install"]


def test_pixi_is_never_asked_of_pip():
    for platform in ("linux", "darwin", "win32"):
        (plan,) = tool_install.install_plan(
            "pixi", find=_find(pipx="/b/pipx"), platform=platform)
        assert "pixi.sh/install" in plan[-1]


@posix_only
def test_b288_a_link_into_pipx_belongs_to_pipx(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    real = tmp_path / ".local/share/pipx/venvs/uv/bin/uv"
    real.parent.mkdir(parents=True)
    real.write_text("")
    link = tmp_path / ".local/bin/uv"
    link.parent.mkdir(parents=True)
    link.symlink_to(real)
    assert tool_install.owner_of("uv", str(link)) == "pipx"
    assert tool_install.remove_plan(
        "uv", str(link), find=_find(pipx="/b/pipx")
    ) == ("run", ["/b/pipx", "uninstall", "uv"])


@posix_only
def test_a_file_from_its_own_installer_is_deleted(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    exe = tmp_path / ".local/bin/uv"
    exe.parent.mkdir(parents=True)
    exe.write_text("")
    assert tool_install.remove_plan("uv", str(exe), find=_find()) == (
        "delete", str(exe))


@posix_only
def test_system_tools_are_not_touched():
    kind, why = tool_install.remove_plan("uv", "/usr/bin/uv", find=_find())
    assert kind == "refuse" and "package manager" in why


# ── learn ─────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("lang", ["en", "tr", "de", "ar", "ja"])
def test_every_learn_page_renders(lang):
    count = 0
    for cat, topic, _english in learn._tree(lang):
        assert topic["title"] in learn.render(cat, topic)
        count += 1
    assert count > 50


def test_learn_finds_turkish_words_typed_either_way():
    assert learn.find_topics("sanal ortam", "tr")
    assert len(learn.find_topics("degisken", "tr")) == len(
        learn.find_topics("değişken", "tr"))


# ── wiring ────────────────────────────────────────────────────────────────
def test_b291_the_list_is_told_when_a_tool_changes():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "src/gui/settings_toolchain.py"),
              encoding="utf-8") as fh:
        text = fh.read()
    assert text.count("self._tc_env_tools_changed(") >= 4
    assert "_make_pm_" not in text
