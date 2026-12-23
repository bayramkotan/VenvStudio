"""B281 — the brand marks live next to the code, not under sys.prefix.

v1.6.133 shipped them as data-files under sys.prefix/share/venvstudio/brand.
On Bayram's Windows machine the About dialog came up with its links and no
marks beside them, and the sidebar strip stayed empty. The code was there;
only the pictures were missing.

Measured against the v1.6.133 wheel with `pip install --user`:

    files landed in   <userbase>/share/venvstudio/brand   (they were there)
    sys.prefix was    /usr/local                          (the code looked here)
    brand_icon()      returned ""                         for every mark

The comment that put them there was wrong too. It said package-data would
put them "nowhere at all, which is B132" -- but B132 was that assets/ sits
inside NO package. A path that really is inside one works, which is how
src/utils/*.json has shipped since B275.
"""

import os
import sys
from pathlib import Path

import pytest

# B283: tomllib arrived in Python 3.11 and the project supports 3.10, where
# CI runs this suite too. tomli is the same parser under its pre-stdlib
# name; CI installs it on 3.10. Without either, only the tests that read
# pyproject.toml skip -- never the whole module.
try:
    import tomllib
except ModuleNotFoundError:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))

from src.utils import links  # noqa: E402

_PKG_BRAND = _ROOT / "src" / "utils" / "brand"
_EXPECTED = {"%s_%d.png" % (name, size)
             for name, _label, _url in links.BRANDS
             for size in links.BRAND_SIZES}


@pytest.fixture(scope="module")
def pyproject():
    if tomllib is None:
        pytest.skip("no TOML parser: Python 3.10 without tomli")
    with open(_ROOT / "pyproject.toml", "rb") as fh:
        return tomllib.load(fh)


class TestTheyAreInsideThePackage:

    def test_the_directory_sits_beside_links_py(self):
        assert _PKG_BRAND.is_dir()
        assert _PKG_BRAND.parent == Path(links.__file__).resolve().parent

    def test_every_mark_and_size_is_there(self):
        assert {p.name for p in _PKG_BRAND.glob("*.png")} == _EXPECTED
        assert len(_EXPECTED) == 6

    def test_there_is_only_one_copy(self):
        """Two copies of one picture is the fault B278 spent a release
        removing. It does not come back through the repair."""
        assert not (_ROOT / "assets" / "brand").exists()

    def test_the_files_are_real_pngs(self):
        for p in sorted(_PKG_BRAND.glob("*.png")):
            assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", p.name
            assert p.stat().st_size > 500, p.name


class TestPackaging:

    def test_they_are_package_data(self, pyproject):
        patterns = pyproject["tool"]["setuptools"]["package-data"]["src.utils"]
        assert "brand/*.png" in patterns

    def test_src_utils_is_a_declared_package(self, pyproject):
        assert "src.utils" in pyproject["tool"]["setuptools"]["packages"]

    def test_they_are_no_longer_data_files(self, pyproject):
        """data-files go under sys.prefix, which is what broke."""
        data_files = pyproject["tool"]["setuptools"].get("data-files", {})
        assert "share/venvstudio/brand" not in data_files
        for key, values in data_files.items():
            for v in values:
                assert "brand" not in v, (key, v)

    def test_the_sdist_carries_them(self):
        manifest = (_ROOT / "MANIFEST.in").read_text(encoding="utf-8")
        assert "recursive-include src *.py *.json *.png" in manifest

    def test_a_frozen_build_is_told_about_them(self):
        """PyInstaller bundles a package's modules but not the files
        beside them, and assets/ no longer carries the marks."""
        # B294 replaced the line per kind of file with a rule; what matters
        # is that the marks are among what it finds.
        source = (_ROOT / "build.py").read_text(encoding="utf-8")
        assert 'Path("src").rglob' in source
        assert "--add-data" in source


class TestItSurvivesAWrongPrefix:

    def test_the_package_directory_is_searched_first(self):
        source = (_ROOT / "src" / "utils" / "links.py").read_text(encoding="utf-8")
        bases = source[source.index("    bases = ["):]
        bases = bases[:bases.index("]")]
        assert bases.index('os.path.join(here, "brand")') < bases.index("sys.prefix")

    @pytest.mark.parametrize("size", (26, 48, 128, 256, 1000))
    def test_every_mark_resolves_with_sys_prefix_pointing_elsewhere(
            self, size, monkeypatch, tmp_path):
        """Bayram's Windows case, reproduced. Under the old scheme every
        one of these returned the empty string."""
        monkeypatch.setattr(sys, "prefix", str(tmp_path / "nowhere"))
        for name, label, _url in links.BRANDS:
            found = links.brand_icon(name, size)
            assert found, (label, size)
            assert os.path.isfile(found)
            assert Path(found).parent == _PKG_BRAND

    def test_sys_prefix_is_still_in_the_search(self):
        """So a machine that installed v1.6.133 keeps finding that copy
        if its package directory somehow has no marks."""
        source = (_ROOT / "src" / "utils" / "links.py").read_text(encoding="utf-8")
        assert "sys.prefix" in source

    def test_an_unknown_name_gives_nothing_rather_than_raising(self):
        assert links.brand_icon("no_such_mark", 128) == ""

    def test_an_odd_size_falls_back_to_a_real_one(self):
        for name, _label, _url in links.BRANDS:
            assert os.path.isfile(links.brand_icon(name, 999))


class TestTheUiGetsThem:

    def test_both_marks_resolve_at_the_sizes_the_ui_asks_for(self):
        """26 in the sidebar strip, 48 in the About dialog."""
        for name, label, _url in links.BRANDS:
            for size in (26, 48):
                assert links.brand_icon(name, size), (label, size)

    def test_the_about_dialog_still_names_both(self):
        assert {label for _n, label, _u in links.BRANDS} == \
            {"VenvStudio", "Kotan Tech"}
