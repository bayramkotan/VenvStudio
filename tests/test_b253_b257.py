"""Tests for v1.6.122 — B253-B257, F118, F74, F135, F55 and Learn i18n."""
import ast
import json
import os
import pathlib
import re
import sys

import pytest

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"


# conftest puts a stand-in for PySide6 in place when it is absent, and the
# stand-in answers anything -- importorskip is no test at all. The real
# package has a file on disk; the stand-in is a bare module object.
import PySide6 as _pyside  # noqa: E402

_QT = isinstance(getattr(_pyside, "__file__", None), str)


def _read(rel):
    return (_SRC / rel).read_text(encoding="utf-8")


# ══════════════════════════════════════════════════════════════════════
# B253 — the icon installed at one size only (the open half of B186)
# ══════════════════════════════════════════════════════════════════════

class TestIconSizes:

    def test_the_checkout_ships_every_hicolor_size(self):
        """MEASURED on CachyOS: ~/.local/share/icons/hicolor/ held
        512x512/apps/venvstudio.png and nothing else, and MATE drew no icon
        at all -- most themes look for 48, 128 or 256 and do not fall back
        to 512."""
        _want = {16, 24, 32, 48, 64, 128, 256, 512}
        _have = set()
        for _d in (_ROOT / "assets" / "icons").iterdir():
            _w = _d.name.split("x")[0]
            if _d.is_dir() and _w.isdigit() and (_d / "icon.png").is_file():
                _have.add(int(_w))
        assert _want <= _have, sorted(_want - _have)

    def test_each_file_really_is_that_size(self):
        """data-files copies, it does not rename or resize: a 512 image in
        the 48x48 directory would install cleanly and still be wrong."""
        try:
            from PIL import Image
        except ImportError:                                # pragma: no cover
            pytest.skip("needs Pillow")
        for _d in sorted((_ROOT / "assets" / "icons").iterdir()):
            _w = _d.name.split("x")[0]
            if not (_d.is_dir() and _w.isdigit()):
                continue
            with Image.open(_d / "icon.png") as _im:
                assert _im.size == (int(_w), int(_w)), _d.name

    def test_pyproject_installs_all_of_them(self):
        _t = (_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        for _s in (16, 24, 32, 48, 64, 128, 256, 512):
            _line = f'"share/icons/hicolor/{_s}x{_s}/apps"'
            assert _line in _t, _line

    def test_find_app_icon_sizes_returns_sizes_that_exist(self):
        """Whatever it finds must be real files keyed by their real size.

        It deliberately does NOT assert all eight: the function prefers an
        INSTALLED tree over the checkout, and a machine with an older
        VenvStudio installed has only 512x512 there -- which is the right
        answer for the application and was the wrong thing for this test to
        measure. The checkout is covered by the two tests above, and the
        fallback by the one below.
        """
        from src.utils.platform_utils import find_app_icon_sizes
        _s = find_app_icon_sizes()
        assert _s, "no icon found anywhere"
        assert all(isinstance(_k, int) for _k in _s)
        assert all(os.path.isfile(_p) for _p in _s.values())

    def test_the_checkout_is_the_fallback_when_nothing_is_installed(self, monkeypatch):
        """With no installed hicolor tree -- a fresh clone, or CI -- every
        size the repository ships has to be reachable."""
        import src.utils.platform_utils as _pu
        monkeypatch.setattr(_pu, "icon_search_roots", lambda: [])
        _s = _pu.find_app_icon_sizes()
        assert {16, 24, 32, 48, 64, 128, 256, 512} <= set(_s), sorted(_s)
        assert all(os.path.isfile(_p) for _p in _s.values())

    def test_the_xdg_installer_no_longer_hardcodes_512(self):
        """The other half: _install_xdg_icon copied ONE file into
        512x512/apps whatever size it was."""
        _s = _read("gui/window_menu.py")
        _fn = _s.split("def _install_xdg_icon")[1][:2600]
        assert "find_app_icon_sizes" in _fn
        assert "{_size}x{_size}" in _fn


# ══════════════════════════════════════════════════════════════════════
# B254 — Quick Launch had no scroll area (F221)
# ══════════════════════════════════════════════════════════════════════

def test_quick_launch_scrolls():
    """Buttons past the sidebar's height were not clipped, they were gone:
    nothing scrolled and nothing said so."""
    _s = _read("gui/main_window.py")
    _i = _s.index("ql_buttons_widget = QWidget()")
    _seg = _s[_i:_i + 1400]
    assert "QScrollArea()" in _seg
    assert "setWidgetResizable(True)" in _seg
    assert "ScrollBarAlwaysOff" in _seg, "a sideways bar on a sidebar is a bug"
    assert "addWidget(self.quick_launch_frame, 1)" in _s, \
        "without stretch the scroll area collapses to its sizeHint"


# ══════════════════════════════════════════════════════════════════════
# B255 / B256 — commands shown for Python and toolchain installs
# ══════════════════════════════════════════════════════════════════════

def _subprocess_calls_in(rel, scopes):
    """subprocess.run/Popen call sites inside the named function scopes."""
    _out = []

    class _V(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_FunctionDef(self, n):
            self.stack.append(n.name)
            self.generic_visit(n)
            self.stack.pop()

        def visit_Call(self, n):
            _f = n.func
            if (isinstance(_f, ast.Attribute)
                    and isinstance(_f.value, ast.Name)
                    and _f.value.id == "subprocess"
                    and _f.attr in ("run", "Popen", "check_output")
                    and tuple(self.stack[-2:]) in scopes):
                _out.append(n.lineno)
            self.generic_visit(n)

    _V().visit(ast.parse(_read(rel)))
    return _out


class TestCommandsAreShown:

    def test_the_toolchain_page_shows_what_it_runs(self):
        """MEASURED before this release: `grep -c show_command` on this file
        was 0. The one page that installs Starship, Oh My Posh, Nerd Fonts,
        uv, pixi, poetry and pipx ran twenty-one subprocesses without
        showing a single one, while every other page in the app shows the
        command behind each action."""
        _s = _read("gui/settings_toolchain.py")
        assert "def _shown_run" in _s
        assert "banner_command" in _s
        assert _s.count("_shown_run(") >= 10

    def test_no_install_or_remove_path_bypasses_the_banner(self):
        _left = _subprocess_calls_in("gui/settings_toolchain.py", {
            ("_tc_do_install", "_do"),
            ("_tc_do_install", "_do_pixi"),
            ("_tc_do_remove", "_do"),
        })
        assert _left == [], f"unbannered install/remove calls at {_left}"

    def test_probes_are_left_alone(self):
        """Scanning for installed Pythons is not a user action, and a
        banner per probe would bury the ones that matter."""
        _probe = _subprocess_calls_in("gui/settings_toolchain.py",
                                      {("_tc_scan_pythons",),
                                       ("ToolchainMixin", "_tc_scan_pythons")})
        _s = _read("gui/settings_toolchain.py")
        assert "_tc_scan_pythons" in _s
        assert "_shown_run" not in _s.split("def _tc_scan_pythons")[1][:900]

    def test_moving_python_into_the_system_says_what_it_will_run(self):
        """B255. N82 gave the download and the removal a banner; the step
        that asks for the admin password stayed silent."""
        _s = _read("gui/settings_python_download.py")
        _fn = _s.split("def _move_to_system")[1][:3000]
        assert "banner_command" in _fn
        assert "sudo mv" in _fn or "Move-Item" in _fn


# ══════════════════════════════════════════════════════════════════════
# B257 — the env list after a backend is installed or removed (B119)
# ══════════════════════════════════════════════════════════════════════

class TestEnvRefreshAfterToolchain:

    def test_the_helper_exists_and_knows_which_tools_matter(self):
        """Read from the source rather than imported: settings_toolchain
        pulls in settings_common, which subclasses QComboBox at import time
        and cannot be loaded against the conftest stub. The list itself is
        what this test is about, and it is a literal."""
        _s = _read("gui/settings_toolchain.py")
        _line = [_l for _l in _s.splitlines() if "_ENV_TOOLS = (" in _l]
        assert _line, "_ENV_TOOLS is gone"
        _t = ast.literal_eval(
            _s.split("_ENV_TOOLS = ", 1)[1].split(")", 1)[0] + ")")
        assert {"uv", "poetry", "pipx", "pixi"} <= set(_t)
        assert "starship" not in _t, "a prompt theme creates no environments"

    def test_install_and_remove_both_call_it(self):
        _s = _read("gui/settings_toolchain.py")
        # B291: counting calls is not enough. Both of them were inside
        # _pm_install_tool and _pm_uninstall_tool, which nothing had called
        # since the Toolchain table replaced them, so this passed while the
        # list never refreshed. The live handlers are named here.
        for _fn in ("_tc_do_install", "_tc_do_remove", "_tc_download_mamba"):
            _body = _s.split(f"    def {_fn}(")[1].split("\n    def ")[0]
            assert "_tc_env_tools_changed(" in _body, _fn
        assert "def _pm_install_tool" not in _s

    @pytest.mark.skipif(not _QT, reason="needs real PySide6")
    def test_it_refreshes_for_a_backend_and_not_for_a_prompt(self):
        from PySide6.QtWidgets import QApplication, QWidget
        QApplication.instance() or QApplication([])
        from src.gui.settings_toolchain import ToolchainMixin

        _calls = []

        class _P(ToolchainMixin, QWidget):
            def _refresh_env_list(self):
                _calls.append(1)

        _p = _P()
        _p._tc_env_tools_changed("starship")
        assert _calls == []
        _p._tc_env_tools_changed("poetry")
        assert len(_calls) == 1

    @pytest.mark.skipif(not _QT, reason="needs real PySide6")
    def test_it_survives_having_nobody_to_tell(self):
        from PySide6.QtWidgets import QApplication, QWidget
        QApplication.instance() or QApplication([])
        from src.gui.settings_toolchain import ToolchainMixin

        class _P(ToolchainMixin, QWidget):
            pass

        _P()._tc_env_tools_changed("uv")        # must not raise


# ══════════════════════════════════════════════════════════════════════
# F118 — Open Folder on the Packages page
# ══════════════════════════════════════════════════════════════════════

class TestOpenFolderButton:

    def test_the_button_is_on_the_env_bar(self):
        _s = _read("gui/package_panel.py")
        assert "_env_bar_folder_btn" in _s
        assert "_open_env_folder_here" in _s

    def test_it_uses_this_page_s_own_path(self):
        """NOT MainWindow._open_env_folder: that reads the Environments
        TABLE's selection, and this page has an environment selector of its
        own. They disagree the moment the user switches here."""
        _s = _read("gui/package_panel.py")
        _fn = _s.split("def _open_env_folder_here")[1][:1800]
        assert "_current_venv_path" in _fn
        assert "open_folder" in _fn
        assert "_open_env_folder()" not in _fn

    def test_it_lives_and_dies_with_the_terminal_button(self):
        _s = _read("gui/env_state.py")
        assert _s.count("_env_bar_folder_btn.setEnabled") == 3
        assert (_s.count("_env_bar_terminal_btn.setEnabled")
                == _s.count("_env_bar_folder_btn.setEnabled"))


# ══════════════════════════════════════════════════════════════════════
# F74 — the launcher link rows that were half-populated
# ══════════════════════════════════════════════════════════════════════

class TestLauncherLinks:

    @staticmethod
    def _links():
        return json.loads(
            (_SRC / "gui" / "launcher_links.json").read_text(encoding="utf-8"))

    @staticmethod
    def _card_names():
        _s = _read("gui/launcher_ui.py")
        _seen, _out = set(), []
        for _n in re.findall(r'"name":\s*"([^"]+)"', _s):
            if _n not in _seen:
                _seen.add(_n)
                _out.append(_n)
        return _out

    def test_most_cards_have_links_now(self):
        """MEASURED before: 19 of 45 cards had no links at all, so their
        Links toggle never appeared."""
        _l, _c = self._links(), self._card_names()
        _missing = [_n for _n in _c if _n not in _l]
        assert len(_missing) <= 3, _missing

    def test_every_linked_card_has_a_youtube_entry(self):
        """MEASURED before: 9 of 26. The TODO asked for YouTube on every
        card and it was the rarest key in the file."""
        _l = self._links()
        _no_yt = [_n for _n, _d in _l.items() if "youtube" not in _d]
        assert _no_yt == [], _no_yt

    def test_every_url_is_a_url(self):
        for _name, _d in self._links().items():
            for _k, _v in _d.items():
                assert isinstance(_v, str) and _v.startswith("https://"), \
                    f"{_name}.{_k} = {_v!r}"

    def test_the_ui_renders_the_youtube_key(self):
        _s = _read("gui/launcher_ui.py")
        assert '"youtube"' in _s


# ══════════════════════════════════════════════════════════════════════
# F135 — --verbose / --quiet and the console-logging setting
# ══════════════════════════════════════════════════════════════════════

class TestConsoleNoise:

    def test_the_flags_exist(self):
        _s = (_SRC / "commands" / "parser.py").read_text(
            encoding="utf-8")
        assert '"--verbose"' in _s and '"-q", "--quiet"' in _s

    def test_dash_v_is_still_the_version_flag(self):
        """`vs -v` has printed the version since the beginning. Quietly
        turning it into a logging flag breaks somebody's script."""
        from src.cli import _FLAG_ALIASES
        assert _FLAG_ALIASES.get("-v") == "-V"
        _s = (_SRC / "commands" / "parser.py").read_text(
            encoding="utf-8")
        assert '"-v", "--verbose"' not in _s

    def test_they_are_mutually_exclusive(self):
        from src.cli import run_cli
        with pytest.raises(SystemExit) as _e:
            run_cli(["vs", "--verbose", "--quiet", "version"])
        assert _e.value.code == 2

    def test_verbose_and_quiet_set_what_the_logger_reads(self):
        from src.cli import run_cli
        for _flag, _on, _off in (("--verbose", "VENVSTUDIO_DEBUG",
                                  "VENVSTUDIO_QUIET"),
                                 ("--quiet", "VENVSTUDIO_QUIET",
                                  "VENVSTUDIO_DEBUG")):
            os.environ.pop("VENVSTUDIO_DEBUG", None)
            os.environ.pop("VENVSTUDIO_QUIET", None)
            os.environ[_off] = "1"
            run_cli(["vs", _flag, "version"])
            assert os.environ.get(_on) == "1", _flag
            assert _off not in os.environ, f"{_flag} left {_off} set"
        os.environ.pop("VENVSTUDIO_DEBUG", None)
        os.environ.pop("VENVSTUDIO_QUIET", None)

    def test_the_setting_exists_and_defaults_to_auto(self):
        from src.core.config_manager import DEFAULT_SETTINGS
        assert DEFAULT_SETTINGS["console_logging"] == "auto"

    def test_the_logger_reads_it_but_the_env_still_wins(self):
        _s = (_SRC / "utils" / "logger.py").read_text(encoding="utf-8")
        _i = _s.index("console_logging")
        _seg = _s[_i - 900:_i + 900]
        assert "_want_console" in _seg
        assert _seg.index("if _debug_env") < _seg.index('_console_pref == "on"')


# ══════════════════════════════════════════════════════════════════════
# F55 — the custom palette and the density setting
# ══════════════════════════════════════════════════════════════════════

class TestThemeCustomisation:

    def test_density_scales_padding_and_nothing_else(self):
        from src.gui.styles import get_theme, DENSITIES
        assert set(DENSITIES) == {"compact", "normal", "wide"}
        _pads = {}
        for _d in DENSITIES:
            _q = get_theme("dark", density=_d)
            _pads[_d] = sorted(set(int(_x) for _x in
                                   re.findall(r"padding:\s*(\d+)px", _q)))
        assert max(_pads["compact"]) < max(_pads["normal"]) < max(_pads["wide"])

    def test_a_separator_is_not_scaled_away(self):
        """`height: 1px` is a hairline rule and `height: 10px` a scrollbar.
        Those are structure, not breathing room."""
        from src.gui.styles import get_theme
        assert "height: 1px" in get_theme("dark", density="compact")

    def test_nothing_is_scaled_below_one_pixel(self):
        from src.gui.styles import get_theme
        _q = get_theme("dark", density="compact")
        assert not re.search(r":\s*0px", _q.replace("height: 0;", ""))

    def test_the_custom_theme_is_offered_and_falls_back(self):
        from src.gui.styles import THEME_OPTIONS, CUSTOM_THEME_ID, get_colors
        assert CUSTOM_THEME_ID in [_i for _i, _ in THEME_OPTIONS]
        # with nothing saved it renders as its base rather than breaking
        assert get_colors(CUSTOM_THEME_ID)["bg"].startswith("#")

    def test_a_palette_has_every_key_the_stylesheet_asks_for(self):
        from src.gui.styles import PALETTE_KEYS, custom_palette
        assert set(custom_palette("dark")) >= set(PALETTE_KEYS)
        assert "accent" in PALETTE_KEYS and "danger_fg" in PALETTE_KEYS

    @pytest.mark.skipif(not _QT, reason="theme_editor subclasses QDialog")
    def test_import_drops_unknown_keys_and_refuses_non_colours(self):
        from src.gui.theme_editor import validate_theme_file
        _ok, _err = validate_theme_file(
            {"colors": {"accent": "#112233", "not_a_key": "#000"}})
        assert _err == "" and _ok == {"accent": "#112233"}

        _bad, _err = validate_theme_file({"colors": {"accent": "blueish"}})
        assert _bad == {} and "accent" in _err

        _none, _err = validate_theme_file({"name": "x"})
        assert _none == {} and _err

    def test_the_editor_restores_on_cancel(self):
        _s = (_SRC / "gui" / "theme_editor.py").read_text(encoding="utf-8")
        _fn = _s.split("    def reject")[1][:800]
        assert "_restore_custom" in _fn and "_restore_theme" in _fn


# ══════════════════════════════════════════════════════════════════════
# Learn — the multi-language architecture (phases 1, 2 and 6)
# ══════════════════════════════════════════════════════════════════════

class TestLearnTranslation:

    def test_english_is_still_the_source_of_truth(self):
        """LEARN_CATEGORIES is the written curriculum and stays first.

        F226 appends generated categories (the Package Reference) after it,
        so the returned list is longer -- but every written category is
        still there, in order, and unchanged.
        """
        from src.gui.learn_content import LEARN_CATEGORIES, get_learn_categories
        _en = get_learn_categories("en")
        assert len(_en) >= len(LEARN_CATEGORIES)
        for _w, _g in zip(LEARN_CATEGORIES, _en):
            assert _w["title"] == _g["title"]
        assert all(not _c.get("generated")
                   for _c in _en[:len(LEARN_CATEGORIES)])

    def test_turkish_is_complete(self):
        from src.gui.learn_content import learn_translation_coverage
        _done, _total = learn_translation_coverage("tr")
        assert _total > 600
        assert _done == _total, f"{_total - _done} fields still English"

    def test_an_unknown_language_falls_back_without_raising(self):
        from src.gui.learn_content import get_learn_categories
        _x = get_learn_categories("xx")
        assert _x[0]["title"] == "Quick Start"

    def test_code_and_links_are_never_translated(self):
        """Translating an identifier breaks the copy button, which is the
        only reason the snippet is there."""
        from src.gui.learn_content import LEARN_CATEGORIES, get_learn_categories
        _tr = get_learn_categories("tr")
        for _c_en, _c_tr in zip(LEARN_CATEGORIES, _tr):
            for _t_en, _t_tr in zip(_c_en["topics"], _c_tr["topics"]):
                for _f in ("snippet", "links", "packages", "diagram"):
                    assert _t_tr.get(_f) == _t_en.get(_f), \
                        f"{_c_en['id']} / {_f}"

    def test_the_translation_does_not_mutate_the_source(self):
        from src.gui.learn_content import LEARN_CATEGORIES, get_learn_categories
        _before = LEARN_CATEGORIES[0]["topics"][0]["title"]
        _x = get_learn_categories("tr")
        _x[0]["topics"][0]["title"] = "mutated"
        assert LEARN_CATEGORIES[0]["topics"][0]["title"] == _before

    def test_the_turkish_file_leaves_inline_code_alone(self):
        """Backticked text is a command the reader will type."""
        from src.utils.i18n_data.learn_tr import LEARN_TEXT
        _bad = []
        for _k, _v in LEARN_TEXT.items():
            for _code in re.findall(r"`([^`]+)`", _v):
                if re.search(r"[çğıöşüÇĞİÖŞÜ]", _code):
                    _bad.append((_k, _code))
        assert _bad == [], _bad[:5]

    def test_the_learn_page_asks_for_the_current_language(self):
        _s = (_SRC / "gui" / "learn_page.py").read_text(encoding="utf-8")
        assert "def _categories()" in _s
        assert "get_learn_categories(get_language())" in _s
        assert "LEARN_CATEGORIES)" not in _s.split("def _categories")[1], \
            "the raw English list is still being iterated somewhere"

    def test_language_changes_reload_the_page(self):
        """Phase 6. language_changed had been emitted since the language
        picker was added with NOTHING connected to it."""
        _lp = (_SRC / "gui" / "learn_page.py").read_text(encoding="utf-8")
        assert "def reload_language" in _lp
        _mw = (_SRC / "gui" / "main_window.py").read_text(encoding="utf-8")
        assert "language_changed.connect" in _mw
        _wt = (_SRC / "gui" / "window_theme.py").read_text(encoding="utf-8")
        assert "def _on_language_changed" in _wt
        assert "set_language" in _wt, "tr() reads a module-level language"


# ══════════════════════════════════════════════════════════════════════
# Learn — the categories that were too thin
# ══════════════════════════════════════════════════════════════════════

class TestLearnTopicsAdded:

    def test_no_category_is_a_stub_any_more(self):
        """ai_concepts had 6 topics, async_concurrency and web_scraping 3
        each, data_engineering 4 -- against a median of eight. A category a
        reader exhausts in two minutes reads as unfinished."""
        from src.gui.learn_content import LEARN_CATEGORIES
        _thin = {_c["id"]: len(_c["topics"]) for _c in LEARN_CATEGORIES
                 if len(_c["topics"]) < 8}
        assert _thin == {}, _thin

    def test_the_four_grew(self):
        from src.gui.learn_content import LEARN_CATEGORIES
        _n = {_c["id"]: len(_c["topics"]) for _c in LEARN_CATEGORIES}
        assert _n["ai_concepts"] >= 12
        assert _n["async_concurrency"] >= 9
        assert _n["web_scraping"] >= 9
        assert _n["data_engineering"] >= 10

    def test_appending_left_the_old_indices_alone(self):
        """The translation keys are positional: inserting a topic would
        silently re-point every key after it."""
        from src.gui.learn_content import LEARN_CATEGORIES
        _first = {"ai_concepts": "Machine Learning 101",
                  "async_concurrency": "async / await — The Basics",
                  "web_scraping": "BeautifulSoup — Parse HTML",
                  "data_engineering": "Polars — Fast DataFrames"}
        for _c in LEARN_CATEGORIES:
            if _c["id"] in _first:
                assert _c["topics"][0]["title"] == _first[_c["id"]]

    def test_every_new_topic_is_complete(self):
        from src.gui.learn_content import _EXTRA_TOPICS
        assert sum(len(_v) for _v in _EXTRA_TOPICS.values()) >= 24
        for _cat, _topics in _EXTRA_TOPICS.items():
            for _t in _topics:
                assert _t["title"] and _t["body"], _cat
                assert _t.get("tip"), f"{_cat}: {_t['title']} has no tip"
                assert _t.get("links"), f"{_cat}: {_t['title']} has no links"

    def test_the_new_snippets_are_valid_python(self):
        """A snippet exists to be copied and run.

        The rust category is excluded because its snippets are Rust -- that
        is the whole subject of the category, and the existing topics there
        have always shipped Rust.
        """
        from src.gui.learn_content import _EXTRA_TOPICS
        for _cat, _topics in _EXTRA_TOPICS.items():
            if _cat == "rust":
                continue
            for _t in _topics:
                _snip = _t.get("snippet")
                if not _snip:
                    continue
                try:
                    ast.parse(_snip)
                except SyntaxError as _e:          # pragma: no cover
                    raise AssertionError(f"{_cat} / {_t['title']}: {_e}")

    def test_the_new_links_are_real_urls(self):
        from src.gui.learn_content import _EXTRA_TOPICS
        for _cat, _topics in _EXTRA_TOPICS.items():
            for _t in _topics:
                for _label, _url in _t.get("links", []):
                    assert _url.startswith("https://"), (_cat, _label, _url)


# ══════════════════════════════════════════════════════════════════════
# Line endings — the B248 rule, applied to everything written this round
# ══════════════════════════════════════════════════════════════════════

def test_no_source_file_has_doubled_carriage_returns():
    _bad = [str(_f.relative_to(_SRC)) for _f in sorted(_SRC.rglob("*.py"))
            if b"\r\r\n" in _f.read_bytes()]
    assert _bad == [], _bad

# ══════════════════════════════════════════════════════════════════════
# B258 — every source file must parse on the oldest Python we claim
# ══════════════════════════════════════════════════════════════════════

def _oldest_supported():
    """(major, minor) from pyproject's requires-python, e.g. (3, 10)."""
    _t = (_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    _m = re.search(r'requires-python\s*=\s*"[^0-9]*(\d+)\.(\d+)', _t)
    assert _m, "requires-python is gone from pyproject.toml"
    return int(_m.group(1)), int(_m.group(2))


def test_every_source_file_parses_on_the_oldest_supported_python():
    """B258. settings_toolchain.py line 1435 reused the f-string's own
    quote inside its expression -- `f"... {found or "(nothing)"} ..."`.
    That is PEP 701, Python 3.12 and later, while pyproject declares
    >=3.10. On 3.10 and 3.11 the file raised SyntaxError at import and took
    the whole Settings toolchain page with it.

    It survived because nothing in the suite imported that module: the
    tests that read it read it as TEXT, and the GUI is not started here. It
    surfaced only when a v1.6.122 test ran ast.parse over it on the CI
    matrix's 3.10 leg.

    Two mechanisms, because the check has to run everywhere:
      * on the oldest supported Python, ast.parse IS the test -- a 3.12-only
        construct raises there, which is exactly the failure to catch;
      * on a newer interpreter it parses happily, so the f-strings are
        examined at token level instead. 3.12+ emits FSTRING_START/END
        around the literal and ordinary tokens for the expressions, so
        "does an expression inside this f-string contain the quote that
        opened it" has an exact answer.
    """
    _oldest = _oldest_supported()
    _bad = []

    if sys.version_info[:2] <= _oldest:
        for _f in sorted(_SRC.rglob("*.py")):
            try:
                ast.parse(_f.read_text(encoding="utf-8"))
            except SyntaxError as _e:                      # pragma: no cover
                _bad.append(f"{_f.relative_to(_SRC)}:{_e.lineno}: {_e.msg}")
        assert _bad == [], _bad
        return

    import tokenize
    if not hasattr(tokenize, "FSTRING_START"):             # pragma: no cover
        pytest.skip("needs either the oldest supported Python or 3.12+")

    for _f in sorted(_SRC.rglob("*.py")):
        with open(_f, "rb") as _fh:
            try:
                _toks = list(tokenize.tokenize(_fh.readline))
            except Exception as _e:                        # pragma: no cover
                _bad.append(f"{_f.relative_to(_SRC)}: {_e}")
                continue
        _stack = []
        _skip = (tokenize.FSTRING_MIDDLE, tokenize.NL, tokenize.NEWLINE,
                 tokenize.INDENT, tokenize.DEDENT)
        for _t in _toks:
            if _t.type == tokenize.FSTRING_START:
                _stack.append([_t.string[-1], _t.start[0], False])
            elif _t.type == tokenize.FSTRING_END:
                if _stack:
                    _q, _ln, _hit = _stack.pop()
                    if _hit:
                        _bad.append(
                            f"{_f.relative_to(_SRC)}:{_ln}: f-string reuses "
                            f"its own {_q} quote (PEP 701, needs 3.12+)")
            elif _stack and _t.type not in _skip:
                if _stack[-1][0] in _t.string:
                    _stack[-1][2] = True

    assert _bad == [], _bad
