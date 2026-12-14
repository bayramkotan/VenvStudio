"""B275 -- the static data tables moved out of Python source into JSON.

What these check is not "does the JSON parse". It is the three ways the
move could have gone wrong and said nothing:

1. The data changed on the way across. The counts, the records and the
   particular values other tests already depend on are pinned here.
2. A copy was left behind. If the literal is still in constants.py or in
   launcher_ui.py, there are two tables again and the next edit lands in
   whichever one the editor happened to open -- B235, four times over.
3. A missing data file turns the safety layer into a no-op. An empty
   CONFLICT_RULES is not a program with no conflicts to report; it is a
   program that reports none, which looks identical from outside and is
   the exact failure v1.6.132 was built to remove.

The whole of the rest of the suite is the fourth check: 1,195 tests read
these tables through constants.py, and they pass unchanged only if the
data really is what it was.
"""

import ast
import io
import json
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
_UTILS = _ROOT / "src" / "utils"
_GUI = _ROOT / "src" / "gui"

sys.path.insert(0, str(_ROOT))

from src.utils import data_files as df  # noqa: E402

DATA_FILES = (df.CONFLICT_RULES_FILE, df.PACKAGE_CATALOG_FILE,
              df.APPLICATIONS_FILE)


def _src(path):
    return path.read_text(encoding="utf-8")


# ── the data survived the move ─────────────────────────────────────────────

class TestTheDataIsWhatItWas:
    """Counts and values measured on v1.6.132, before the move."""

    def test_the_rule_count(self):
        rules, aliases = df.load_conflict_rules()
        assert len(rules) == 218
        assert len(aliases) == 19

    def test_the_catalogue_count(self):
        cats = df.load_package_catalog()
        assert len(cats) == 39
        assert sum(len(c["packages"]) for c in cats.values()) == 535

    def test_the_application_count(self):
        assert len(df.load_applications()) == 45

    @pytest.mark.parametrize("package,field,value", [
        # The ones other tests and the Conflict Manager depend on.
        ("pyqt5", "min_python", "3.8"),
        ("pyqt5", "max_python", None),
        ("tensorflow", "max_python", "3.14"),
        ("tensorflow", "latest_python", "3.10"),
        ("orange3", "max_python", "3.15"),
        ("orange3", "latest_python", "3.11"),
        ("pygame", "max_python", "3.13"),
        ("pyside2", "max_python", "3.10"),
        ("tensorflow-gpu", "max_python", "3.11"),
    ])
    def test_particular_rules(self, package, field, value):
        rules, _ = df.load_conflict_rules()
        assert rules[package].get(field) == value

    def test_the_rules_are_still_in_the_order_they_were_written(self):
        """Not cosmetic: the Conflict Manager lists them in file order,
        and sorting them alphabetically would reshuffle a dialog Bayram
        reads top to bottom."""
        rules, _ = df.load_conflict_rules()
        keys = list(rules)
        assert keys[0] == "pyqtwebengine"
        assert keys[1] == "tensorflow"
        assert keys != sorted(keys)

    def test_every_alias_points_at_a_real_rule(self):
        rules, aliases = df.load_conflict_rules()
        missing = sorted(a for a, t in aliases.items() if t not in rules)
        assert not missing, missing

    def test_the_catalogue_shape_is_unchanged(self):
        """{category: {"icon", "packages": [{"name", "desc"}]}}. Read as
        {category: {name: desc}} once, and every description came back as
        a list -- vs search raised AttributeError on it."""
        for cat, entry in df.load_package_catalog().items():
            assert isinstance(entry, dict), cat
            assert isinstance(entry.get("icon"), str), cat
            assert isinstance(entry.get("packages"), list), cat
            for pkg in entry["packages"]:
                assert isinstance(pkg.get("name"), str), cat
                assert isinstance(pkg.get("desc"), str), cat


# ── no copy was left behind ────────────────────────────────────────────────

class TestThereIsOnlyOneCopy:

    def test_constants_defines_no_rule_literal(self):
        tree = ast.parse(_src(_UTILS / "constants.py"))
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id in (
                            "CONFLICT_RULES", "PACKAGE_CATALOG"):
                        assert not isinstance(node.value, (ast.Dict, ast.List)), (
                            "%s is a literal again" % t.id)
                    if isinstance(t, ast.Tuple):
                        for el in t.elts:
                            assert not isinstance(node.value, ast.Dict), el

    def test_constants_reads_the_data_files(self):
        text = _src(_UTILS / "constants.py")
        assert "data_files.load_conflict_rules()" in text
        assert "data_files.load_package_catalog()" in text

    def test_the_launcher_defines_no_application_literal(self):
        """The 830-line literal in _create_launcher_tab is why `vs launch`
        could not exist: the CLI cannot import a GUI method body."""
        tree = ast.parse(_src(_GUI / "launcher_ui.py"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if (isinstance(t, ast.Attribute)
                            and t.attr == "app_definitions"):
                        assert not isinstance(node.value, ast.List), (
                            "the application table is a literal again")

    def test_the_launcher_reads_the_data_file(self):
        assert "load_applications()" in _src(_GUI / "launcher_ui.py")

    def test_the_field_list_is_defined_once(self):
        """The auditor used to write the list of legal rule fields out a
        second time. A field added to one and not the other is read by
        nobody and rejected by nobody."""
        text = _src(_ROOT / "tools" / "audit_conflict_rules.py")
        assert "from src.utils.data_files import RULE_FIELDS" in text
        tree = ast.parse(text)
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id == "VALID_KEYS":
                        assert not isinstance(node.value, ast.Set)

    def test_the_two_files_the_data_left_are_smaller(self):
        """B17/B30 ask for no file over 1,000 lines. These two were 3,286
        and 1,579."""
        for path in (_UTILS / "constants.py", _GUI / "launcher_ui.py"):
            n = len(_src(path).splitlines())
            assert n < 1000, (path.name, n)


# ── a missing file is loud ─────────────────────────────────────────────────

class TestAMissingFileIsNotAnEmptyTable:

    def _reload(self, tmp_path, monkeypatch, name, text):
        monkeypatch.setattr(df, "DATA_DIR", str(tmp_path))
        df.forget()
        if text is not None:
            (tmp_path / name).write_text(text, encoding="utf-8")

    def test_missing_rules_file_raises(self, tmp_path, monkeypatch):
        self._reload(tmp_path, monkeypatch, df.CONFLICT_RULES_FILE, None)
        with pytest.raises(df.DataFileError):
            df.load_conflict_rules()
        df.forget()

    def test_unparseable_file_raises(self, tmp_path, monkeypatch):
        self._reload(tmp_path, monkeypatch, df.CONFLICT_RULES_FILE,
                     '{"rules": {"a": {}},')
        with pytest.raises(df.DataFileError):
            df.load_conflict_rules()
        df.forget()

    def test_an_empty_rules_object_raises(self, tmp_path, monkeypatch):
        """The dangerous one. Rules that load as {} mean check_static
        finds nothing and every install is waved through in silence."""
        self._reload(tmp_path, monkeypatch, df.CONFLICT_RULES_FILE,
                     '{"rules": {}, "aliases": {}}')
        with pytest.raises(df.DataFileError):
            df.load_conflict_rules()
        df.forget()

    def test_an_empty_application_list_raises(self, tmp_path, monkeypatch):
        self._reload(tmp_path, monkeypatch, df.APPLICATIONS_FILE,
                     '{"applications": []}')
        with pytest.raises(df.DataFileError):
            df.load_applications()
        df.forget()

    def test_the_error_names_the_file(self, tmp_path, monkeypatch):
        self._reload(tmp_path, monkeypatch, df.CONFLICT_RULES_FILE, None)
        with pytest.raises(df.DataFileError) as exc:
            df.load_conflict_rules()
        assert df.CONFLICT_RULES_FILE in str(exc.value)
        df.forget()


# ── what the loader hands over ─────────────────────────────────────────────

class TestTheLoader:

    def test_editor_fields_never_reach_the_program(self):
        """_section and _history are for whoever edits the file. A rule
        carrying them into check_static would put them in front of a
        user."""
        rules, _ = df.load_conflict_rules()
        strays = sorted(k for r in rules.values() for k in r
                        if k.startswith("_"))
        assert not strays, strays
        apps = df.load_applications()
        strays = sorted(k for a in apps for k in a if k.startswith("_"))
        assert not strays, strays

    def test_only_known_fields_are_handed_over(self):
        rules, _ = df.load_conflict_rules()
        unknown = sorted({k for r in rules.values() for k in r}
                         - set(df.RULE_FIELDS))
        assert not unknown, unknown
        unknown = sorted({k for a in df.load_applications() for k in a}
                         - set(df.APP_FIELDS))
        assert not unknown, unknown

    def test_each_call_gives_fresh_application_records(self):
        """launcher_ui writes card._app_def and the run path reads it
        back. Handing out one shared list would let one window's edit
        reach the next."""
        first = df.load_applications()
        first[0]["name"] = "edited"
        first.pop()
        second = df.load_applications()
        assert second[0]["name"] != "edited"
        assert len(second) == 45

    def test_the_file_is_parsed_once(self):
        df.forget()
        before = len(df._CACHE)
        df.load_conflict_rules()
        df.load_conflict_rules()
        assert len(df._CACHE) == before + 1

    def test_raw_keeps_the_editor_fields(self):
        """The auditor and these tests need what the loaders strip."""
        payload = df.raw(df.CONFLICT_RULES_FILE)
        sections = [r for r in payload["rules"].values() if "_section" in r]
        assert len(sections) >= 30


# ── the knowledge in the comments survived ─────────────────────────────────

class TestTheCommentsCameAcross:
    """A comment explaining why a rule reads the way it does is the
    reason the next reader does not undo it. Dropping those on the way
    into JSON would have been the real cost of the move."""

    def test_the_b235_duplicate_lesson_is_still_recorded(self):
        payload = df.raw(df.CONFLICT_RULES_FILE)
        history = " ".join(p for r in payload["rules"].values()
                           for p in r.get("_history", []))
        assert "B235" in history
        assert "DUPLICATE" in history or "duplicate" in history

    def test_the_orange_ceiling_story_is_still_recorded(self):
        payload = df.raw(df.APPLICATIONS_FILE)
        app = next(a for a in payload["applications"]
                   if a.get("package") == "orange3")
        why = " ".join(app.get("_history", []))
        assert "0.2.10" in why
        assert "3.14.6" in why

    def test_the_rules_are_still_grouped(self):
        payload = df.raw(df.CONFLICT_RULES_FILE)
        sections = [r["_section"] for r in payload["rules"].values()
                    if "_section" in r]
        assert len(sections) == 32
        assert "GUI toolkits" in sections
        assert all(s.strip() for s in sections)

    def test_each_file_says_what_it_is(self):
        for name in DATA_FILES:
            about = df.raw(name).get("_about")
            assert isinstance(about, list) and about, name
            assert all(isinstance(p, str) and p.strip() for p in about), name


# ── the files themselves ───────────────────────────────────────────────────

class TestTheFilesOnDisk:

    @pytest.mark.parametrize("name", DATA_FILES)
    def test_it_is_utf8_json_ending_in_a_newline(self, name):
        raw = Path(df.path_for(name)).read_bytes()
        assert raw.endswith(b"\n")
        json.loads(raw.decode("utf-8"))

    @pytest.mark.parametrize("name", DATA_FILES)
    def test_it_is_indented_so_a_diff_is_readable(self, name):
        """One rule per several lines, not one 70 KB line. A data file
        nobody can read a diff of is a data file nobody reviews."""
        text = Path(df.path_for(name)).read_text(encoding="utf-8")
        assert "\n  " in text
        assert max(len(l) for l in text.splitlines()) < 2000

    @pytest.mark.parametrize("name", DATA_FILES)
    def test_it_is_listed_for_packaging(self, name):
        """B132: assets were listed under package-data at a path inside
        no package, setuptools copied nothing, and every wheel shipped
        without them. Nothing said so until the icons were missing on
        Bayram's desktop. These files sit in src/utils/ precisely because
        *.json there is already covered."""
        if tomllib is None:
            pytest.skip("no TOML parser: Python 3.10 without tomli")
        pyproject = _src(_ROOT / "pyproject.toml")
        # B281 added brand/*.png to the same line, so the whole line is
        # no longer a fixed string; what this test is about is that
        # *.json is covered for src.utils.
        patterns = tomllib.loads(pyproject)["tool"]["setuptools"][
            "package-data"]["src.utils"]
        assert "*.json" in patterns
        manifest = _src(_ROOT / "MANIFEST.in")
        assert "recursive-include src *.py *.json" in manifest
        assert Path(df.path_for(name)).parent == _UTILS

    def test_the_data_carries_no_qt(self):
        """src/utils and src/core import on a machine with no PySide6 --
        that is how CI runs the tests."""
        tree = ast.parse(_src(_UTILS / "data_files.py"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    assert not a.name.startswith("PySide"), a.name
            elif isinstance(node, ast.ImportFrom):
                assert not (node.module or "").startswith("PySide"), node.module


# ── the auditor checks the files ───────────────────────────────────────────

class TestTheAuditorReadsTheFiles:

    def _audit(self):
        sys.path.insert(0, str(_ROOT / "tools"))
        import audit_conflict_rules as audit
        return audit

    def test_the_real_files_pass(self):
        assert self._audit().audit_data_files() == []

    def test_a_misspelt_editor_field_is_caught(self, tmp_path, monkeypatch):
        """`_histroy` is dropped by the loader, so the paragraph it holds
        is simply gone and nothing says so. This is what says so."""
        audit = self._audit()
        payload = json.loads(
            Path(df.path_for(df.CONFLICT_RULES_FILE)).read_text(encoding="utf-8"))
        payload["rules"]["pyqt5"]["_histroy"] = ["typo"]
        for name in DATA_FILES:
            data = Path(df.path_for(name)).read_text(encoding="utf-8")
            (tmp_path / name).write_text(data, encoding="utf-8")
        (tmp_path / df.CONFLICT_RULES_FILE).write_text(
            json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(df, "DATA_DIR", str(tmp_path))
        df.forget()
        problems = audit.audit_data_files()
        df.forget()
        assert any("_histroy" in p for p in problems), problems

    def test_an_impossible_application_gate_is_caught(self, tmp_path, monkeypatch):
        audit = self._audit()
        for name in DATA_FILES:
            data = Path(df.path_for(name)).read_text(encoding="utf-8")
            (tmp_path / name).write_text(data, encoding="utf-8")
        payload = json.loads(
            (tmp_path / df.APPLICATIONS_FILE).read_text(encoding="utf-8"))
        payload["applications"][0]["min_python"] = "3.13"
        payload["applications"][0]["max_python"] = "3.11"
        (tmp_path / df.APPLICATIONS_FILE).write_text(
            json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(df, "DATA_DIR", str(tmp_path))
        df.forget()
        problems = audit.audit_data_files()
        df.forget()
        assert any("blocks above" in p for p in problems), problems
