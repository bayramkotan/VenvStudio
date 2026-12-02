"""Tests for B214, B215 and B216.

B214 — the Settings page asked the same question three times per tool.
MEASURED by counting every subprocess started while the page was built,
VenvStudio v1.6.115:

    SettingsPage(): 2340 ms, 52 subprocess, 2098 ms in them
      pip show rich / textual / prompt_toolkit — 3 calls each, 1951 ms

After: 1035 ms, 36 subprocess, 3 pip show calls.

The guards for rename and clone (B215, B216) live in
tests/test_rename_clone_guards.py, which needs no Qt at all and therefore
runs everywhere.
"""
import pytest

# cli_tools_manager defines `class CliToolWorker(QThread)` at module level.
# conftest stubs PySide6 when it is not installed, and a stub is not a class,
# so the import raises TypeError there rather than ImportError. The lookup
# functions under test are Qt-free; the module they live in is not.
try:
    from src.core import cli_tools_manager as ctm
except Exception as _e:                                   # pragma: no cover
    pytest.skip(f"cli_tools_manager needs real PySide6 ({_e})",
                allow_module_level=True)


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
