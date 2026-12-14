"""B278 the About dialog and the brand marks, B279 `vs launch`.

B278. Bayram asked for the Kotan Tech and VenvStudio marks, with their
addresses, in the empty space beside the About dialog's icon and in the
empty strip above the sidebar's licence line, and for kotan-tech to join
the GitHub links.

Doing that the way the dialog was built would have meant editing eleven
language files, because the dialog's whole body -- tagline, labels and
four URLs -- was one translation key. Twenty-two more copies of an
address inside text a translator edits. That is B273 again, so the
addresses moved to src/utils/links.py first and the dialog was rebuilt
around them.

B279. `vs launch` is the item the TODO has carried since B275 moved the
45-application table out of the GUI method body that made it impossible.
"""

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))

from src.utils import links  # noqa: E402

_I18N = _ROOT / "src" / "utils" / "i18n_data"


# conftest stubs PySide6 when it is absent, and a stub answers any attribute
# with a dummy -- so importorskip("PySide6") succeeds against the stub and the
# test then fails on the first real widget call. Subclassing is the probe that
# tells them apart: a stub is not a class, so `class _X(QLabel)` raises there.
try:
    from PySide6.QtWidgets import QLabel as _QL

    class _RealQtProbe(_QL):
        pass
    _QT = True
except Exception:                                          # pragma: no cover
    _QT = False


def _read(path):
    return path.read_text(encoding="utf-8")


# ── the addresses live in one place ────────────────────────────────────────

class TestTheAddresses:

    def test_the_two_new_ones_are_there(self):
        assert links.KOTAN_TECH == "https://kotan.tech"
        assert links.VENVSTUDIO_SITE == "https://venvstudio.com"
        assert links.GITHUB_ORG == "https://github.com/kotan-tech"

    def test_the_link_row_carries_all_of_them(self):
        urls = [url for _, url in links.ABOUT_LINKS]
        for url in (links.GITHUB_REPO, links.PYPI_PROJECT,
                    links.VENVSTUDIO_SITE, links.KOTAN_TECH,
                    links.GITHUB_USER, links.GITHUB_ORG, links.LINKEDIN):
            assert url in urls, url

    def test_no_url_is_written_into_a_translation(self):
        """The whole point. An address inside translated prose is one
        slip away from being edited by someone translating the sentence
        around it -- and it was eleven copies of each."""
        offenders = []
        for path in sorted(_I18N.glob("*.py")):
            text = _read(path)
            for needle in ("github.com", "pypi.org", "linkedin.com",
                           "kotan.tech", "venvstudio.com"):
                if needle in text:
                    offenders.append("%s: %s" % (path.name, needle))
        assert not offenders, offenders

    def test_the_update_failure_takes_its_link_as_a_placeholder(self):
        """The one key that still carried a URL after the blob went.

        It is an error message, so it is the key most likely to be
        reworded -- and it held the PyPI address eleven times. Now it
        holds {link} and main_window fills it from links.PYPI_PROJECT.
        """
        from src.utils import i18n
        for code, words in i18n.TRANSLATIONS.items():
            value = words["could_not_check_for_updates_br"]
            assert "{link}" in value, code
            assert "{e}" in value, code
            filled = value.format(e="timed out", link=links.anchor(links.PYPI_PROJECT))
            assert links.PYPI_PROJECT in filled, code

    def test_the_window_fills_that_placeholder(self):
        source = _read(_ROOT / "src" / "gui" / "main_window.py")
        assert "link=links.anchor(links.PYPI_PROJECT)" in source

    def test_no_module_keeps_an_address_of_its_own(self):
        """links.py is the single home, and five modules were still
        holding their own copies of these after it was written.

        Only the strings the program uses are checked. A docstring that
        explains where an address went is prose, and prose is allowed to
        name it -- it is read by someone fixing the code, not by urlopen.
        """
        needles = ("github.com/bayramkotan", "github.com/kotan-tech",
                   "pypi.org/project/", "pypi.org/pypi/",
                   "linkedin.com", "//kotan.tech", "//venvstudio.com")
        offenders = []
        for path in sorted((_ROOT / "src").rglob("*.py")):
            if path.name == "links.py" or path.parent.name == "i18n_data":
                continue
            tree = ast.parse(_read(path))
            docstrings = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef,
                                     ast.FunctionDef, ast.AsyncFunctionDef)):
                    first = (node.body or [None])[0]
                    if (isinstance(first, ast.Expr)
                            and isinstance(first.value, ast.Constant)
                            and isinstance(first.value.value, str)):
                        docstrings.add(id(first.value))
            for node in ast.walk(tree):
                if (not isinstance(node, ast.Constant)
                        or not isinstance(node.value, str)
                        or id(node) in docstrings):
                    continue
                for needle in needles:
                    if needle in node.value:
                        offenders.append("%s:%d: %s"
                                         % (path.name, node.lineno, needle))
        assert not offenders, offenders

    def test_a_package_address_is_derived_and_quoted(self):
        assert links.pypi_project("scikit-learn") == \
            "https://pypi.org/project/scikit-learn/"
        assert links.pypi_json("scikit-learn") == \
            "https://pypi.org/pypi/scikit-learn/json"
        # Four places built these by hand and two forgot the quoting.
        assert links.pypi_project("a b") == "https://pypi.org/project/a%20b/"
        assert links.pypi_json("a b") == "https://pypi.org/pypi/a%20b/json"

    def test_the_gui_helper_delegates_rather_than_repeating(self):
        from src.gui import package_reference
        for name in ("requests", "scikit-learn", "a b"):
            assert package_reference.pypi_url(name) == links.pypi_project(name)

    def test_an_address_reads_without_its_scheme(self):
        assert links.short("https://pypi.org/project/venvstudio/") == \
            "pypi.org/project/venvstudio"
        assert links.short("http://example.com/") == "example.com"
        assert links.short("kotan.tech") == "kotan.tech"

    def test_an_anchor_labels_itself_when_no_label_is_given(self):
        assert links.anchor(links.KOTAN_TECH) == \
            "<a href='https://kotan.tech'>kotan.tech</a>"
        assert links.anchor(links.KOTAN_TECH, "Kotan Tech", "#fff") == (
            "<a href='https://kotan.tech' "
            "style='color:#fff; text-decoration:none'>Kotan Tech</a>")

    def test_the_old_html_blob_is_gone_from_the_dialog(self):
        main = _read(_ROOT / "src" / "gui" / "main_window.py")
        assert "h2_v_h2_p_b_lightweight" not in main
        assert "show_about" in main

    def test_the_labels_are_translated_and_the_proper_nouns_are_not(self):
        from src.utils import i18n
        for code, table in i18n.TRANSLATIONS.items():
            for key in ("about_tagline", "about_blurb", "about_author",
                        "about_license", "about_platform"):
                assert table.get(key), (code, key)
        # Python and Qt are the same word everywhere, so they are written
        # in the dialog rather than given a key that could hold one answer.
        assert "about_python" not in i18n.TRANSLATIONS["en"]
        assert "about_qt" not in i18n.TRANSLATIONS["en"]

    def test_every_language_kept_its_own_words(self):
        """The new keys were extracted from the HTML blob each language
        already had, not translated afresh. So they must differ between
        languages that differ."""
        from src.utils import i18n
        authors = {c: t["about_author"] for c, t in i18n.TRANSLATIONS.items()}
        assert authors["en"] == "Author"
        assert authors["tr"] == "Yazar"
        assert authors["de"] == "Autor"
        assert len(set(authors.values())) >= 7

    def test_the_html_carries_the_colour_on_each_anchor(self):
        """Qt draws rich-text links in its palette blue, which on this
        background was almost exactly the background. Measured: a
        stylesheet `a` rule does not reach inside a QLabel and
        QPalette.Link does not take either."""
        html = links.about_links_html(color="#89b4fa")
        assert html.count("#89b4fa") == len(links.ABOUT_LINKS)
        assert "text-decoration:none" in html

    def test_the_links_come_in_two_rows(self):
        """Seven do not fit on one line at this width, and letting them
        wrap broke github.com/kotan-tech across the middle of the word."""
        assert len(links.ABOUT_LINK_ROWS) == 2
        flat = [l for row in links.ABOUT_LINK_ROWS for l in row]
        assert tuple(flat) == links.ABOUT_LINKS

    def test_links_imports_no_qt(self):
        tree = ast.parse(_read(_ROOT / "src" / "utils" / "links.py"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert not any(a.name.startswith("PySide") for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert not (node.module or "").startswith("PySide")


# ── the marks ──────────────────────────────────────────────────────────────

class TestTheBrandMarks:

    @pytest.mark.parametrize("name", ["venvstudio", "kotan_tech"])
    @pytest.mark.parametrize("size", links.BRAND_SIZES)
    def test_each_mark_exists_at_each_size(self, name, size):
        # B281 moved these from assets/brand/ into the package itself.
        path = _ROOT / "src" / "utils" / "brand" / ("%s_%d.png" % (name, size))
        assert path.is_file(), path
        assert path.stat().st_size > 400

    def test_an_odd_size_gets_the_nearest_one(self):
        """The sidebar asks for 26px, which is not a file."""
        path = links.brand_icon("venvstudio", 26)
        assert path.endswith("venvstudio_48.png"), path

    def test_a_missing_mark_returns_empty_rather_than_raising(self):
        assert links.brand_icon("no-such-mark", 48) == ""

    def test_they_are_listed_for_packaging(self):
        """B281 changed this decision. They were data-files under
        sys.prefix, which is not where a --user install puts them, and
        on Windows the dialog came up with no marks. They are
        package-data now -- see tests/test_b281_brand_location.py."""
        pyproject = _read(_ROOT / "pyproject.toml")
        assert '"src.utils" = ["*.json", "brand/*.png"]' in pyproject
        assert "share/venvstudio/brand" not in pyproject
        manifest = _read(_ROOT / "MANIFEST.in")
        assert "recursive-include src *.py *.json *.png" in manifest

    def test_the_package_directory_is_searched_first(self):
        """So a copy finds the marks that belong to the code running,
        whatever prefix the install used."""
        source = _read(_ROOT / "src" / "utils" / "links.py")
        bases = source[source.index("    bases = ["):]
        bases = bases[:bases.index("]")]
        assert bases.index('os.path.join(here, "brand")') < bases.index("sys.prefix")

    def test_each_mark_has_an_address(self):
        for name, label, url in links.BRANDS:
            assert label and url.startswith("https://")
            assert links.brand_icon(name, 48), name


# ── vs launch ──────────────────────────────────────────────────────────────

class TestLaunchIsWired:

    def test_it_is_a_command(self):
        """A command missing from COMMANDS is not a missing command: it
        LAUNCHES THE GUI, which is B200."""
        from src.cli import COMMANDS
        assert "launch" in COMMANDS

    def test_it_has_a_handler_and_its_own_help(self):
        out = subprocess.run([sys.executable, "-m", "src.main", "launch", "--help"],
                             capture_output=True, encoding="utf-8", cwd=str(_ROOT))
        assert out.returncode == 0, out.stderr
        assert "launcher application" in out.stdout.lower()

    def test_the_workdir_function_moved_out_of_the_gui(self):
        """Its own docstring says adding a third caller should get the
        behaviour for free. It could not, because launcher_run imports Qt
        at the top."""
        core = _ROOT / "src" / "core" / "launch_plan.py"
        assert core.is_file()
        assert "def resolve_launch_workdir" in _read(core)
        gui = _read(_ROOT / "src" / "gui" / "launcher_run.py")
        assert "from src.core.launch_plan import resolve_launch_workdir" in gui
        assert gui.count("def resolve_launch_workdir") == 0

    def test_the_moved_function_carries_no_qt(self):
        tree = ast.parse(_read(_ROOT / "src" / "core" / "launch_plan.py"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert not (node.module or "").startswith("PySide")

    def test_the_window_and_the_terminal_get_the_same_plan(self):
        from src.core.launch_plan import resolve_launch_workdir
        from src.utils.data_files import load_applications
        app = next(a for a in load_applications() if a["package"] == "jupyterlab")
        workdir, planned = resolve_launch_workdir(
            {"jupyter_workdir": "env"}, "/tmp/env-x", app, no_browser=False)
        assert workdir == "/tmp/env-x"
        assert "--notebook-dir" in planned["command"]
        # no_browser=False is the shortcut/terminal case: a --no-browser
        # here would start a server and show the user nothing.
        assert "--no-browser" not in planned["command"]


class TestLaunchBehaviour:

    def run(self, *args, home=None):
        env = dict(os.environ)
        if home:
            env["HOME"] = str(home)
        return subprocess.run([sys.executable, "-m", "src.main", "launch", *args],
                              capture_output=True, encoding="utf-8",
                              cwd=str(_ROOT), env=env, stdin=subprocess.DEVNULL)

    def test_listing_needs_no_environment(self):
        out = self.run("--list")
        assert out.returncode == 0, out.stderr
        assert "JupyterLab" in out.stdout
        assert "application(s)" in out.stdout

    def test_the_listing_leaves_out_what_pip_cannot_install(self):
        out = self.run("--list", "--json")
        assert out.returncode == 0, out.stderr
        names = {a["name"] for a in json.loads(out.stdout)}
        assert "JupyterLab" in names
        assert "napari" not in names        # system_app

    def test_an_unknown_name_is_an_argument_error(self, tmp_path):
        out = self.run("demo", "nosuchapp", home=tmp_path)
        assert out.returncode in (1, 2), out.stdout

    def test_an_ambiguous_name_lists_the_candidates(self, tmp_path):
        """Guessing which of JupyterLab and Jupyter Notebook was meant is
        not a thing to guess."""
        out = self.run("demo", "jupyter", home=tmp_path)
        assert "JupyterLab" in out.stdout or "not found" in out.stdout.lower()


# ── the sidebar and the dialog build ───────────────────────────────────────

pytest.importorskip("PySide6")


@pytest.mark.skipif(not _QT, reason="needs real PySide6")
class TestTheDialogBuilds:

    def test_the_dialog_has_both_marks_as_buttons(self, qt_app):
        from PySide6.QtWidgets import QToolButton
        from src.gui.about_dialog import AboutDialog
        from src.gui.styles import get_colors
        dialog = AboutDialog(get_colors("dark", 13, 22, 11))
        buttons = dialog.findChildren(QToolButton)
        assert len(buttons) == 2
        assert {b._url for b in buttons} == {links.VENVSTUDIO_SITE,
                                             links.KOTAN_TECH}

    def test_the_marks_are_reachable_by_keyboard(self, qt_app):
        """A QLabel with an <a href> in it cannot be tabbed to, and these
        are the one thing in the dialog Bayram asked to be clickable."""
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QToolButton
        from src.gui.about_dialog import AboutDialog
        from src.gui.styles import get_colors
        dialog = AboutDialog(get_colors("dark", 13, 22, 11))
        for button in dialog.findChildren(QToolButton):
            assert button.focusPolicy() == Qt.StrongFocus
            assert button.accessibleName()

    def test_the_dialog_shows_every_link(self, qt_app):
        from PySide6.QtWidgets import QLabel
        from src.gui.about_dialog import AboutDialog
        from src.gui.styles import get_colors
        dialog = AboutDialog(get_colors("dark", 13, 22, 11))
        text = " ".join(l.text() for l in dialog.findChildren(QLabel))
        for _, url in links.ABOUT_LINKS:
            assert url in text, url

    def test_the_sidebar_row_is_optional(self, qt_app, monkeypatch):
        """A copy that shipped without the brand assets should lose the
        pictures and nothing else."""
        from src.gui import about_dialog
        monkeypatch.setattr(about_dialog.links, "brand_icon",
                            lambda *a, **k: "")
        assert about_dialog.brand_row(size=26) is None


@pytest.fixture(scope="module")
def qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
