"""Tests for v1.6.123 — B259 (Quick Launch gaps) and F226 (package reference)."""
import os
import pathlib
import re

import pytest

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"


def _read(rel):
    return (_SRC / rel).read_text(encoding="utf-8")


# conftest puts a stand-in for PySide6 in place when it is absent, and the
# stand-in answers anything -- importorskip is no test at all. The real
# package has a file on disk; the stand-in is a bare module object.
import PySide6 as _pyside  # noqa: E402

_QT = isinstance(getattr(_pyside, "__file__", None), str)


# ══════════════════════════════════════════════════════════════════════
# B259 — Quick Launch buttons drifted apart
# ══════════════════════════════════════════════════════════════════════

class TestQuickLaunchPacking:

    def test_the_rebuild_ends_with_a_stretch(self):
        """B254 put this container inside a QScrollArea with
        setWidgetResizable(True), which stretches it to the viewport
        height. A QVBoxLayout with slack and no stretch shares that slack
        BETWEEN its items, so two buttons in a tall sidebar drifted apart --
        which is what v1.6.122 shipped."""
        _s = _read("gui/quicklaunch.py")
        _fn = _s.split("def _rebuild_ql_buttons")[1]
        _fn = _fn.split("\n    def ")[0]
        assert "addStretch(1)" in _fn
        assert _fn.rindex("addStretch(1)") > _fn.rindex("addWidget"), \
            "the stretch has to be added last or it packs the wrong way"

    @pytest.mark.skipif(not _QT, reason="needs real PySide6")
    def test_two_buttons_sit_together_in_a_tall_sidebar(self):
        from PySide6.QtWidgets import QApplication, QPushButton, QWidget, QVBoxLayout
        QApplication.instance() or QApplication([])

        _host = QWidget()
        _host.resize(200, 900)
        _lay = QVBoxLayout(_host)
        _lay.setSpacing(2)
        _lay.setContentsMargins(0, 0, 0, 0)
        for _n in ("JupyterLab", "IPython"):
            _b = QPushButton(_n)
            _b.setFixedHeight(30)
            _lay.addWidget(_b)
        _lay.addStretch(1)
        _host.show()
        _host.adjustSize()
        QApplication.processEvents()

        _b1 = _lay.itemAt(0).widget()
        _b2 = _lay.itemAt(1).widget()
        _gap = _b2.y() - (_b1.y() + _b1.height())
        assert _gap <= 4, f"{_gap}px between buttons"
        assert _lay.itemAt(_lay.count() - 1).spacerItem() is not None


# ══════════════════════════════════════════════════════════════════════
# F226 — a destination for every package name the app shows
# ══════════════════════════════════════════════════════════════════════

class TestPackageReference:

    def test_it_reads_the_catalog_rather_than_copying_it(self):
        """518 of the packages already carry a description written for the
        Catalog tab. Copying them here would let the two drift."""
        _s = _read("gui/package_reference.py")
        assert "from src.utils.constants import PACKAGE_CATALOG" in _s
        from src.gui.package_reference import EXTRA_PACKAGES
        assert len(EXTRA_PACKAGES) <= 10, \
            "hand-written entries should be the exception, not the list"

    def test_every_catalogued_package_appears(self):
        from src.utils.constants import PACKAGE_CATALOG
        from src.gui.package_reference import build_category
        _listed = {_r[0].strip("`").lower()
                   for _t in build_category()["topics"]
                   for _r in _t["table"]["rows"]}
        _want = {_i["name"].lower()
                 for _b in PACKAGE_CATALOG.values()
                 for _i in _b.get("packages", [])}
        assert _want <= _listed, sorted(_want - _listed)[:10]

    def test_every_preset_package_resolves_to_a_section(self):
        """MEASURED before F226: 99 of the names on preset cards had no
        Learn match and rendered as plain grey text beside the linked
        ones -- which reads as "nothing to see here" when the truth was
        that nothing had been written yet."""
        from src.utils.constants import PRESETS
        from src.gui.package_reference import section_for_package
        _miss = [_p for _v in PRESETS.values() for _p in _v
                 if not section_for_package(_p)]
        assert _miss == [], sorted(set(_miss))

    def test_the_lookup_is_case_insensitive(self):
        """A preset says `mdanalysis` where the catalog says `MDAnalysis`;
        matching exactly would have reported a missing entry that is not
        missing."""
        from src.gui.package_reference import section_for_package
        assert section_for_package("mdanalysis")
        assert (section_for_package("mdanalysis")
                == section_for_package("MDAnalysis"))

    def test_pypi_links_are_derived_not_remembered(self):
        from src.gui.package_reference import pypi_url, build_category
        assert pypi_url("uvicorn") == "https://pypi.org/project/uvicorn/"
        for _t in build_category()["topics"]:
            for _row in _t["table"]["rows"]:
                assert "https://pypi.org/project/" in _row[2], _row[0]

    def test_every_curated_docs_url_is_https(self):
        from src.gui.package_reference import DOCS
        assert len(DOCS) > 50
        for _pkg, _url in DOCS.items():
            assert _url.startswith("https://"), (_pkg, _url)
            assert _pkg == _pkg.lower(), f"{_pkg} is looked up lower-cased"

    def test_no_package_is_left_without_a_description(self):
        from src.gui.package_reference import build_category
        _blank = [_r[0] for _t in build_category()["topics"]
                  for _r in _t["table"]["rows"] if not _r[1].strip()]
        assert _blank == []

    def test_the_category_is_marked_generated(self):
        """Its text is the catalog's own descriptions, which are English
        everywhere else in the app. The translation count skips generated
        categories rather than reporting a debt nobody should pay."""
        from src.gui.package_reference import build_category
        assert build_category()["generated"] is True

    def test_it_is_appended_after_the_written_curriculum(self):
        from src.gui.learn_content import LEARN_CATEGORIES, get_learn_categories
        _all = get_learn_categories("en")
        assert len(_all) == len(LEARN_CATEGORIES) + 1
        assert _all[-1]["id"] == "package_reference"

    def test_generated_text_is_not_counted_as_untranslated(self):
        from src.gui.learn_content import learn_translation_coverage
        _done, _total = learn_translation_coverage("tr")
        assert _done == _total

    def test_the_category_name_itself_is_translated(self):
        from src.gui.learn_content import get_learn_categories
        assert get_learn_categories("tr")[-1]["title"] == "Paket Rehberi"
        assert get_learn_categories("en")[-1]["title"] == "Package Reference"


class TestPresetCardsLinkEverything:

    @pytest.mark.skipif(not _QT, reason="needs a PackagePanel")
    def test_no_preset_package_renders_as_plain_text(self):
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from src.gui.main_window import MainWindow
        from src.utils.constants import PRESETS

        _w = MainWindow()
        _f = _w.package_panel._find_learn_topic_for_pkg
        _miss = [_p for _v in PRESETS.values() for _p in _v if not _f(_p)]
        assert _miss == [], sorted(set(_miss))

    @pytest.mark.skipif(not _QT, reason="needs a PackagePanel")
    def test_a_written_topic_still_wins_over_the_reference(self):
        """The curriculum teaches; the reference only describes."""
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from src.gui.main_window import MainWindow

        _w = MainWindow()
        _t = _w.package_panel._find_learn_topic_for_pkg("numpy")
        assert "NumPy" in _t and _t != "Data Exploration & Transformation"

    @pytest.mark.skipif(not _QT, reason="needs a PackagePanel")
    def test_every_link_target_exists_in_the_learn_tree(self):
        """A link that scrolls to nothing is worse than no link."""
        from PySide6.QtWidgets import QApplication
        QApplication.instance() or QApplication([])
        from src.gui.main_window import MainWindow
        from src.utils.constants import PRESETS
        from src.gui.learn_content import get_learn_categories

        _w = MainWindow()
        _f = _w.package_panel._find_learn_topic_for_pkg
        _titles = {_t["title"] for _c in get_learn_categories("en")
                   for _t in _c["topics"]}
        _bad = [_p for _v in PRESETS.values() for _p in _v
                if _f(_p) not in _titles]
        assert _bad == [], sorted(set(_bad))


# ══════════════════════════════════════════════════════════════════════
# F226 — the renderer had to learn links for any of this to be clickable
# ══════════════════════════════════════════════════════════════════════

class TestMarkdownLinks:

    @pytest.mark.skipif(not _QT, reason="learn_page imports QtWidgets")
    def test_markdown_links_become_anchors(self):
        from src.gui.learn_page import _md_to_html
        _c = {"accent": "#89b4fa", "input_bg": "#1e1e2e", "fg": "#cdd6f4"}
        _out = _md_to_html("[PyPI](https://pypi.org/project/uvicorn/)", _c)
        assert 'href="https://pypi.org/project/uvicorn/"' in _out
        assert ">PyPI</a>" in _out

    @pytest.mark.skipif(not _QT, reason="learn_page imports QtWidgets")
    def test_an_underscore_in_a_url_is_not_eaten_as_italic(self):
        """The link rule runs before the emphasis rules for this reason;
        the other order turns half a URL into <i> and the link 404s."""
        from src.gui.learn_page import _md_to_html
        _c = {"accent": "#89b4fa", "input_bg": "#1e1e2e", "fg": "#cdd6f4"}
        _out = _md_to_html("[x](https://example.com/a_b_c)", _c)
        assert 'href="https://example.com/a_b_c"' in _out
        assert "<i>" not in _out

    @pytest.mark.skipif(not _QT, reason="learn_page imports QtWidgets")
    def test_only_http_targets_are_linked(self):
        """These labels open external links; a javascript: or file: target
        arriving from content is not something to render."""
        from src.gui.learn_page import _md_to_html
        _c = {"accent": "#89b4fa", "input_bg": "#1e1e2e", "fg": "#cdd6f4"}
        for _bad in ("javascript:alert(1)", "file:///etc/passwd"):
            _out = _md_to_html(f"[click]({_bad})", _c)
            assert "<a " not in _out, _bad

    def test_table_cells_can_actually_open_a_link(self):
        """A RichText QLabel without this swallows the click silently."""
        _s = _read("gui/learn_page.py")
        _tbl = _s.split("table_data = self._topic.get(\"table\")")[1][:3000]
        assert "setOpenExternalLinks(True)" in _tbl


# ══════════════════════════════════════════════════════════════════════
# F54 (completion half) — vs completion bash|zsh|fish
# ══════════════════════════════════════════════════════════════════════

class TestShellCompletion:

    def test_all_three_shells_produce_a_script(self):
        from src.cli import completion_script, COMPLETION_SHELLS
        assert set(COMPLETION_SHELLS) == {"bash", "zsh", "fish"}
        for _sh in COMPLETION_SHELLS:
            _s = completion_script(_sh)
            assert len(_s) > 200, _sh
            assert _s.endswith("\n"), _sh

    def test_an_unknown_shell_is_refused(self):
        from src.cli import completion_script
        with pytest.raises(ValueError):
            completion_script("powershell")

    def test_the_command_list_matches_the_parser(self):
        """A completion that offers a command the CLI does not have, or
        misses one it does, is worse than none -- it teaches the wrong
        command tree."""
        from src.cli import COMMANDS
        _src = (_SRC / "commands" / "parser.py").read_text(encoding="utf-8")
        # The lookbehind matters: "preset_sub.add_parser" also ends in
        # "sub.add_parser", and without it the preset subcommands are
        # counted as top-level ones. The \s* matters too: a parser with
        # enough arguments to wrap puts its name on the next line, and
        # without it `launch` read as a command the CLI did not have.
        _declared = set(re.findall(r'(?<![_a-z])sub\.add_parser\(\s*"([a-z]+)"',
                                   _src))
        assert _declared == set(COMMANDS), _declared.symmetric_difference(COMMANDS)

    def test_the_preset_subcommands_match_too(self):
        from src.cli import PRESET_SUB
        _src = (_SRC / "commands" / "parser.py").read_text(encoding="utf-8")
        _declared = set(re.findall(r'preset_sub\.add_parser\(\s*"([a-z]+)"', _src))
        assert _declared == set(PRESET_SUB), _declared.symmetric_difference(PRESET_SUB)

    def test_both_command_names_are_completed(self):
        """pyproject installs the tool as vs AND venvstudio."""
        from src.cli import completion_script
        for _sh in ("bash", "zsh", "fish"):
            _s = completion_script(_sh)
            assert "venvstudio" in _s and "vs" in _s, _sh

    def test_the_bash_script_is_valid_bash(self):
        import shutil as _sh
        import subprocess as _sp
        if not _sh.which("bash"):                          # pragma: no cover
            pytest.skip("no bash here")
        from src.cli import completion_script
        # B282. The script goes in on stdin, not as a file path. On
        # Windows the bash on PATH is Git Bash or WSL, and a path like
        # C:\Users\...\tmp.bash reaches it with every backslash eaten:
        # "C:UsersbayramAppData...: No such file or directory". That was
        # the failure, not the script. With no file argument bash reads
        # its program from stdin, and -n still only parses it.
        #
        # And as BYTES. A text-mode pipe on Windows turns every \n into
        # \r\n on the way out, and bash then reads `{\r` and stops with
        # "syntax error near unexpected token". Measured on Bayram's
        # machine after the first half of this fix. The script itself has
        # no \r in it; the assertion below says so.
        _script = completion_script("bash")
        assert "\r" not in _script
        _r = _sp.run(["bash", "-n"], input=_script.encode("utf-8"),
                     capture_output=True)
        assert _r.returncode == 0, _r.stderr.decode("utf-8", "replace")

    def test_the_command_runs_and_prints(self, capsys):
        from src.cli import run_cli
        assert run_cli(["vs", "completion", "zsh"]) == 0
        assert "#compdef" in capsys.readouterr().out

    def test_it_is_in_the_help_so_it_can_be_found(self):
        _src = (_SRC / "commands" / "parser.py").read_text(encoding="utf-8")
        assert "vs completion bash" in _src
