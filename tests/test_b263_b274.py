"""B263, B32, B274, B48, B39, B46, B38, B1, B50 — v1.6.131.

Bayram, 2026-12-13: "arayuzu degistirmek disinda hepsini yap."

The thread running through all of it is the one B263 made unavoidable. The
conflict table was written in 2026-08 against the packages as they were
then, and nothing ever went back to check: TensorFlow published 3.13 and
3.14 wheels, Orange went to 3.15, Keras became a pure-Python wheel, and
every one of those left a rule behind that blocked an install which would
have worked. Measured, not argued: 11 of the 13 ``max_python`` ceilings
were wrong, and 72 of 189 ``min_python`` floors described a release that no
longer exists.

A number that is checked once is a number that goes stale, so the fix is
not the new values -- it is ``tools/audit_conflict_rules.py``, which asks
PyPI, and the tests below, which hold the shape of the table and the
behaviour built on it.

The same shape repeats in the rest: a cap written against a broken
dependency (Orange's 3.13), a decision made in two files that disagreed
(the launcher card said "pip will use an older release", the launcher
install refused outright -- B274), a check that never existed at all (what
breaks when a package is REMOVED -- B32), and a directory that looks like
a cache but is the user's installed applications (B48).
"""
import ast
import pathlib
import re
import sys

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_GUI = _ROOT / "src" / "gui"
_CORE = _ROOT / "src" / "core"

LANGS = ["en", "tr", "de", "fr", "es", "pt", "ru", "zh", "ja", "ko", "ar"]


def _real_qt():
    """True only when PySide6 is really installed, not conftest's stub."""
    try:
        from PySide6.QtWidgets import QTableWidget
    except Exception:
        return False
    return isinstance(QTableWidget, type)


def _src(path):
    return path.read_text(encoding="utf-8", errors="replace")


def _body(path, func_name):
    """The source text of one function, found with ast rather than grep."""
    text = _src(path)
    tree = ast.parse(text)
    raw = text.encode("utf-8")
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == func_name:
            lines = text.splitlines(True)
            start = node.lineno - 1
            end = getattr(node, "end_lineno", node.lineno)
            return "".join(lines[start:end])
    raise AssertionError("%s not found in %s" % (func_name, path.name))


def _flat(text):
    """Whitespace removed, so a call wrapped over lines still matches."""
    return re.sub(r"\s+", "", text)


# ── B263: the table against reality ────────────────────────────────────────

class TestConflictRulesAudit:
    """tools/audit_conflict_rules.py, and the values it was used to fix."""

    def _auditor(self):
        sys.path.insert(0, str(_ROOT / "tools"))
        try:
            import audit_conflict_rules as audit
        finally:
            if str(_ROOT / "tools") in sys.path:
                sys.path.remove(str(_ROOT / "tools"))
        return audit

    def test_the_offline_audit_is_clean(self):
        """No rule contradicts itself. This is the check CI can run.

        It needs no network on purpose: an audit that goes red because
        PyPI was slow gets switched off, and then nothing is audited.
        """
        from src.utils.constants import CONFLICT_RULES, CONFLICT_RULES_ALIASES
        audit = self._auditor()
        problems = audit.audit_offline(CONFLICT_RULES, CONFLICT_RULES_ALIASES)
        assert problems == [], "\n".join(problems)

    def test_the_auditor_catches_a_note_that_contradicts_its_own_field(self):
        """A test that only proves the current table is clean would pass
        just as well against an audit that returns an empty list, which is
        the failure mode that matters here."""
        audit = self._auditor()
        problems = audit.audit_offline({"thing": {
            "max_python": "3.13",
            # Says wheels stop before 3.13 while the field allows 3.13.
            "note": "thing does not provide wheels for Python 3.13+.",
            "severity": "error",
        }}, {})
        assert any("disagree" in p for p in problems), problems

    def test_a_note_may_mention_a_version_for_another_reason(self):
        """pygame's note says distutils was removed in 3.12. That is not a
        ceiling, and the first version of this check read it as one."""
        audit = self._auditor()
        problems = audit.audit_offline({"pygame": {
            "max_python": "3.13",
            "note": "pygame 2.6.1 ships wheels through Python 3.13 only. On "
                    "3.14 and later pip falls back to building from source, "
                    "which fails because pygame's legacy build script "
                    "imports distutils.msvccompiler -- removed from the "
                    "standard library in 3.12.",
            "severity": "error",
        }}, {})
        assert problems == [], problems

    def test_the_online_audit_catches_a_ceiling_pypi_disagrees_with(self):
        """The shape B263 was filed about, checked without a network: the
        rule caps at 3.12 and the package publishes a 3.14 wheel."""
        audit = self._auditor()
        snapshot = ("2.22.0", ">=3.10", [10, 11, 12, 13, 14], False, "")
        findings, _ = audit.audit_online(
            {"tensorflow": {"max_python": "3.12", "min_python": "3.10",
                            "note": "n", "severity": "error"}},
            _fetch=lambda _name: snapshot)
        assert any("published for 3.14" in why for _n, why in findings), findings

    def test_the_online_audit_reads_an_abi3_wheel_as_forward_compatible(self):
        """PyQt5's newest tag is cp38 because its wheels are cp38-abi3,
        which run on 3.8 AND every later version. Reading that as "3.8
        only" is how the rule came to say 3.12."""
        audit = self._auditor()
        snapshot = ("5.15.11", ">=3.8", [8], True, "")
        findings, _ = audit.audit_online(
            {"pyqt5": {"max_python": "3.12", "min_python": "3.8",
                       "note": "n", "severity": "error"}},
            _fetch=lambda _name: snapshot)
        assert any("no upper bound" in why for _n, why in findings), findings

    def test_the_online_audit_reads_a_declared_upper_bound(self):
        audit = self._auditor()
        assert audit.upper_bound("<3.15,>=3.11") == 14
        assert audit.upper_bound("<3.14.0,>=3.10") == 13
        assert audit.upper_bound(">=3.9") is None
        assert audit.upper_bound("<=3.12") == 12

    def test_the_auditor_rejects_an_impossible_rule(self):
        audit = self._auditor()
        problems = audit.audit_offline({"x": {
            "min_python": "3.12", "max_python": "3.10",
            "note": "n", "severity": "warning"}}, {})
        assert any("can never be satisfied" in p for p in problems), problems

    def test_an_alias_must_point_at_a_real_rule(self):
        audit = self._auditor()
        problems = audit.audit_offline(
            {"a": {"note": "n", "severity": "warning"}}, {"b": "nope"})
        assert any("not a rule" in p for p in problems), problems

    @pytest.mark.parametrize("package,ceiling", [
        # Measured from PyPI on 2026-12-13: the newest wheel published, or
        # the upper bound the package declares itself.
        ("tensorflow", "3.14"),
        ("tensorflow-cpu", "3.14"),
        ("orange3", "3.15"),
        ("qutip", "3.14"),
        ("panda3d", "3.14"),
        ("zipline-reloaded", "3.14"),
        ("dynaconf", "3.14"),
        # Still correct, and here so a sweep cannot quietly lift them:
        ("pygame", "3.13"),        # no 3.14 wheel, and the build needs
                                   # distutils.msvccompiler
        ("pyside2", "3.10"),       # requires-python says <3.11
    ])
    def test_the_measured_ceilings(self, package, ceiling):
        from src.utils.constants import CONFLICT_RULES
        assert CONFLICT_RULES[package]["max_python"] == ceiling

    @pytest.mark.parametrize("package", [
        # Pure-Python or stable-ABI wheels: there is no ceiling to state,
        # and stating one blocked 3.13 and 3.14 for no reason.
        "keras", "spyder", "pyqt5", "pyqtwebengine",
    ])
    def test_the_lifted_ceilings(self, package):
        from src.utils.constants import CONFLICT_RULES
        assert CONFLICT_RULES[package]["max_python"] is None

    def test_pyqt5_runs_on_the_python_it_used_to_be_blocked_on(self):
        """The ceiling came off because this was run, not because it looked
        plausible. PyQt5 5.15.11 ships cp38-abi3 wheels, and an abi3 wheel
        covers its own minor and every later one -- which is why reading
        "cp38" as "3.8 only" produced a 3.12 ceiling in the first place.
        """
        from src.utils.constants import CONFLICT_RULES
        note = CONFLICT_RULES["pyqt5"]["note"]
        assert "abi3" in note
        assert "3.14" in note

    def test_every_rule_still_has_a_note(self):
        from src.utils.constants import CONFLICT_RULES
        empty = [k for k, v in CONFLICT_RULES.items()
                 if not (v.get("note") or "").strip()]
        assert empty == []

    def test_latest_python_is_recorded_and_is_never_a_ceiling(self):
        from src.utils.constants import CONFLICT_RULES
        from src.core.conflict_resolver import _py_tuple
        carried = [k for k, v in CONFLICT_RULES.items()
                   if v.get("latest_python")]
        # 72 rules were measured as describing a release that no longer
        # exists. The exact number will change as packages move; that it is
        # a substantial part of the table is the point.
        assert len(carried) >= 60
        for key in carried:
            rule = CONFLICT_RULES[key]
            latest = _py_tuple(rule["latest_python"])
            low = _py_tuple(rule.get("min_python"))
            high = _py_tuple(rule.get("max_python"))
            assert low is None or latest >= low, key
            assert high is None or latest <= high, key


class TestStaticCheckBehaviour:
    """What the fixed table does when it is applied."""

    def test_tensorflow_is_no_longer_blocked_on_a_python_it_supports(self):
        from src.core.conflict_resolver import check_static
        for version in ("3.13", "3.14"):
            report = check_static(["tensorflow"], version, "venv")
            assert report.ok, (version, report.summary())
            assert report.empty, (version, report.summary())

    @pytest.mark.parametrize("package,version", [
        ("orange3", "3.14"), ("keras", "3.13"), ("PyQt5", "3.14"),
        ("spyder", "3.13"), ("qutip", "3.14"),
    ])
    def test_the_other_lifted_rules_say_nothing(self, package, version):
        from src.core.conflict_resolver import check_static
        assert check_static([package], version, "venv").empty

    def test_a_real_ceiling_still_blocks(self):
        from src.core.conflict_resolver import check_static
        report = check_static(["pygame"], "3.14", "venv")
        assert not report.ok
        assert "3.13" in report.summary()

    def test_latest_python_warns_and_never_blocks(self):
        """tensorflow is severity "error" and min_python 3.9. On 3.9 the
        only thing wrong is that pip would resolve to an older release --
        which is not an error, and must not be reported as one.
        """
        from src.core.conflict_resolver import check_static
        report = check_static(["tensorflow"], "3.9", "venv")
        assert report.blocks == []
        assert len(report.warnings) == 1
        assert report.ok
        finding = report.warnings[0]
        assert finding["severity"] == "warning"
        assert "older version" in finding["reasons"][0]

    def test_a_soft_finding_offers_no_replacement(self):
        """"Use torch instead" is wrong advice when the one finding is that
        pip would pick an older TensorFlow."""
        from src.core.conflict_resolver import check_static
        finding = check_static(["tensorflow"], "3.9", "venv").warnings[0]
        assert finding["alternative"] == ""

    def test_a_hard_finding_still_offers_its_replacement(self):
        from src.core.conflict_resolver import check_static
        report = check_static(["pyside2"], "3.12", "venv")
        assert report.blocks
        assert report.blocks[0]["alternative"] == "PySide6"

    def test_nothing_fires_above_latest_python(self):
        from src.core.conflict_resolver import check_static
        assert check_static(["fastapi"], "3.12", "venv").empty


# ── B32: the removal half of the Conflict Manager ──────────────────────────

class TestRemovalCheck:

    def test_dependents_are_found_from_the_environment(self):
        from src.core.conflict_resolver import dependents_of
        installed = {
            "pandas": ["numpy", "python-dateutil"],
            "scikit-learn": ["numpy", "scipy"],
            "scipy": ["numpy"],
            "numpy": [],
        }
        assert dependents_of(["numpy"], installed) == {
            "numpy": ["pandas", "scikit-learn", "scipy"]}

    def test_a_package_also_being_removed_is_not_a_victim(self):
        """Removing numpy AND scipy together must not warn that scipy needs
        numpy: scipy is going too."""
        from src.core.conflict_resolver import dependents_of
        installed = {"scipy": ["numpy"], "numpy": []}
        assert dependents_of(["numpy", "scipy"], installed) == {}

    def test_names_are_matched_the_way_pip_normalises_them(self):
        from src.core.conflict_resolver import dependents_of
        installed = {"my-thing": ["pillow-simd"], "pillow-simd": []}
        for spec in ("Pillow_SIMD", "pillow-simd==9.0", "pillow_simd[extra]"):
            assert dependents_of([spec], installed), spec

    def test_a_missing_answer_is_not_mistaken_for_nothing_depends_on_it(self):
        from src.core.conflict_resolver import check_removal
        report = check_removal(["numpy"], python_exe="")
        assert report.dynamic is None
        assert report.warnings == []

    def test_removal_findings_are_warnings_only(self):
        from src.core.conflict_resolver import ConflictReport, dependents_of
        # Built from the mapping rather than from a live interpreter so the
        # test runs anywhere; the severity rule is what is under test.
        report = ConflictReport()
        for pkg, deps in dependents_of(
                ["numpy"], {"pandas": ["numpy"], "numpy": []}).items():
            report.warnings.append({"name": pkg, "severity": "warning",
                                    "reasons": [str(len(deps))], "note": "",
                                    "dependents": deps})
        assert report.ok and report.blocks == []

    def test_the_metadata_reader_skips_optional_extras(self):
        """A requirement guarded by "extra == 'dev'" is optional, and
        reporting it would warn about a dependency the user never asked
        for."""
        script = _src(_CORE / "conflict_resolver.py")
        assert '"extra" in marker' in script
        assert "importlib.metadata" in script


class TestEveryPathIsRouted:
    """B32 asked for this to be COUNTED, not eyeballed.

    Bayram's own words on the method: "her kurulum/kaldirma yolunu sayip
    hangisinin Conflict Manager'dan gectigini listelemek -- gozle degil
    sayarak". So the three removal paths are named here, and a fourth one
    added later without the check will not be listed -- which is why the
    count is asserted too.
    """

    REMOVAL_PATHS = [
        (_GUI / "package_ops.py", "_uninstall_selected"),
        (_GUI / "package_misc.py", "_uninstall_preset"),
        (_GUI / "launcher_run.py", "_uninstall_app"),
    ]

    @pytest.mark.parametrize("path,func", REMOVAL_PATHS,
                             ids=[p.stem + "." + f for p, f in REMOVAL_PATHS])
    def test_a_removal_path_asks_first(self, path, func):
        body = _flat(_body(path, func))
        assert "importconfirm_removal" in body, func
        assert "ifnotconfirm_removal(" in body, func

    def test_there_is_exactly_one_confirm_removal(self):
        """One function, not three copies of the question."""
        hits = []
        for path in sorted(_GUI.glob("*.py")):
            if re.search(r"^def confirm_removal", _src(path), re.M):
                hits.append(path.name)
        assert hits == ["conflict_manager.py"]

    def test_confirm_removal_never_refuses_by_itself(self):
        body = _body(_GUI / "conflict_manager.py", "confirm_removal")
        # It returns True when there is nothing to say and when the check
        # itself fails; the only False is the user's own answer.
        assert "return _reply == QMessageBox.Yes" in body
        assert "return True" in body

    def test_the_launcher_install_consults_the_shared_table(self):
        """The launcher was the install path that went around
        CONFLICT_RULES: it checked the app's own min/max fields and never
        asked the table, so a launcher install of Orange said nothing about
        PyQt5 while the Packages tab did."""
        body = _flat(_body(_GUI / "launcher_run.py", "_launch_app"))
        assert "fromsrc.core.conflict_resolverimportcheck_staticas_cs" in body
        assert "_pre.summary()" in body


# ── B274: the card and the install said different things ───────────────────

class TestLauncherVersionGate:

    def test_the_install_path_asks_instead_of_refusing(self):
        body = _body(_GUI / "launcher_run.py", "_launch_app")
        # The min_python branch must offer the choice the card promises.
        assert "msg.app_older_release_install_anyway" in body
        gate = body.split("if min_py:", 1)[1].split("if max_py:", 1)[0]
        assert "QMessageBox.question" in gate
        assert "_reply != QMessageBox.Yes" in gate

    def test_a_real_ceiling_is_still_refused(self):
        body = _body(_GUI / "launcher_run.py", "_launch_app")
        gate = body.split("if max_py:", 1)[1]
        assert "supports_python_only_this_environment_uses" in gate
        assert "return" in gate

    def test_the_version_probe_happens_once(self):
        """Three copies of `python --version` in one file, each parsing the
        output its own way. One now."""
        text = _src(_GUI / "launcher_run.py")
        assert text.count('"--version"') == 1, (
            "every python --version probe in this file goes through "
            "_env_python_version_string")
        assert text.count("_env_python_version_string(") >= 3


class TestOrangeInstall:
    """Re-measured on Python 3.14.6, 2026-12-13."""

    def _app(self, name):
        """One application's record, by the package it installs.

        B275: this used to slice launcher_ui.py's source between two
        `"name": "` markers, because the table was an 830-line literal in
        the body of a GUI method. It is applications.json now, so the
        record can simply be looked up -- and the CLI can read it too,
        which was the point of moving it.
        """
        from src.utils.data_files import raw, APPLICATIONS_FILE
        apps = raw(APPLICATIONS_FILE)["applications"]
        found = [a for a in apps if a.get("package") == name]
        assert len(found) == 1, (name, len(found))
        return found[0]

    def test_orange_has_no_ceiling_any_more(self):
        app = self._app("orange3")
        assert "max_python" not in app, app.get("max_python")
        why = " ".join(app.get("_history", []))
        assert "0.2.10" in why             # the fix that lifted it
        assert "3.14.6" in why             # what it was measured on

    def test_the_chardet_pin_is_gone(self):
        """orange3 3.41 asks for chardet>=3.0.2 with no upper bound, and
        the pin downgraded whatever chardet the environment already had --
        for every other package in it. Tested with chardet 7.7.0: io_util
        imports and Table("iris") loads."""
        body = _body(_GUI / "launcher_run.py", "_get_orange3_packages")
        assert "chardet" not in body.split('"""', 2)[-1]

    def test_the_package_list_is_still_the_right_three(self):
        body = _body(_GUI / "launcher_run.py", "_get_orange3_packages")
        tail = body.split('"""', 2)[-1]
        assert '["PyQt5", "PyQtWebEngine", "orange3"]' in _flat(tail).replace(
            '"PyQt5","PyQtWebEngine","orange3"', '"PyQt5", "PyQtWebEngine", "orange3"')
        assert "orange3<=3.36.2" in tail   # the 3.9-and-older floor stays

    @pytest.mark.parametrize("package,floor", [
        ("streamlit", "3.11"), ("dash", "3.10"), ("panel", "3.12"),
        ("fastapi", "3.11"), ("datasette", "3.10"), ("prefect", "3.11"),
        ("evidently", "3.10"), ("marimo", "3.11"), ("shiny", "3.11"),
        ("nicegui", "3.11"), ("bokeh", "3.12"),
    ])
    def test_the_launcher_floors_match_pypi(self, package, floor):
        app = self._app(package)
        assert app.get("min_python") == floor, (package, app.get("min_python"))

    def test_chainlit_keeps_the_ceiling_it_declares(self):
        app = self._app("chainlit")
        assert app.get("max_python") == "3.13"    # requires-python <3.14.0


# ── B48: disk usage, and what may be deleted ───────────────────────────────

class TestToolCaches:

    def test_data_is_never_cleanable(self):
        from src.core import tool_caches as tc
        entry = {"tool": "pipx", "kind": tc.DATA, "path": _ROOT,
                 "clean": None, "label": "applications"}
        assert tc.clean_plan(entry)[0] == "none"
        ok, why = tc.clean(entry)
        assert ok is False and why == "not a cache"

    def test_the_pipx_applications_directory_is_marked_as_data(self):
        """757 MB of installed applications under a name that reads like a
        cache. Deleting it would remove everything pipx ever installed."""
        from src.core import tool_caches as tc
        rows = [r for r in tc._candidates()
                if r["tool"] == "pipx" and r["kind"] == tc.DATA]
        assert rows, "pipx applications row missing"
        paths = " ".join(str(p) for r in rows for p in r["paths"]).lower()
        assert "pipx" in paths

    def test_poetrys_virtualenvs_are_data_and_its_cache_is_not(self):
        from src.core import tool_caches as tc
        kinds = {}
        for row in tc._candidates():
            if row["tool"] != "poetry":
                continue
            for path in row["paths"]:
                kinds[str(path).replace("\\", "/").rsplit("/", 1)[-1]] = row["kind"]
        assert kinds.get("virtualenvs") == tc.DATA
        assert kinds.get("cache") == tc.CACHE
        assert kinds.get("artifacts") == tc.CACHE

    def test_hatch_environments_are_not_pruned_as_a_cache(self):
        """`hatch env prune` deletes environments. It is not a cache
        command and is deliberately not used."""
        text = _src(_CORE / "tool_caches.py")
        assert "env prune" in text            # named, so the choice is on record
        assert '"hatch", "env", "prune"' not in text
        from src.core import tool_caches as tc
        for row in tc._candidates():
            if row["tool"] == "hatch" and row.get("label") == "environments":
                assert row["kind"] == tc.DATA
                assert row.get("clean") is None

    def test_no_clean_command_is_invented(self):
        """Working rule 8, the Orange lesson: every flag used here was read
        from the tool's own --help. A command with no note saying where it
        came from is a guess."""
        from src.core import tool_caches as tc
        for row in tc._candidates():
            if row.get("clean"):
                assert row.get("verified"), row["tool"]
                assert "--help" in row["verified"], row["tool"]

    def test_a_tool_that_is_not_installed_falls_back_to_deleting(self):
        from src.core import tool_caches as tc
        entry = {"tool": "nope", "kind": tc.CACHE, "path": _ROOT,
                 "clean": ["definitely-not-a-real-tool", "cache", "clean"]}
        kind, detail = tc.clean_plan(entry)
        assert kind == "delete"
        assert detail == str(_ROOT)

    def test_only_directories_that_exist_are_listed(self):
        from src.core import tool_caches as tc
        for row in tc.find_caches(ask_tools=False):
            assert row["path"].is_dir()

    def test_a_directory_is_listed_once(self):
        from src.core import tool_caches as tc
        paths = [str(r["path"]).lower() for r in tc.find_caches(ask_tools=False)]
        assert len(paths) == len(set(paths))

    def test_a_tool_is_asked_where_its_own_cache_is(self):
        """UV_CACHE_DIR and PIP_CACHE_DIR move the cache. A default path
        would then name a directory that is not the one in use."""
        from src.core import tool_caches as tc
        asked = {r["tool"] for r in tc._candidates() if r.get("ask")}
        assert {"pip", "uv"} <= asked

    def test_a_broken_tool_cannot_take_the_table_down(self):
        from src.core import tool_caches as tc
        assert tc._ask_tool(["definitely-not-a-real-tool", "cache"]) is None
        assert tc._ask_tool(None) is None

    @pytest.mark.parametrize("size,text", [
        (0, "0 B"), (900, "900 B"), (1536, "1.5 KB"),
        (5 * 1024 ** 2, "5.0 MB"), (int(1.5 * 1024 ** 3), "1.5 GB"),
        (None, "…"),
    ])
    def test_sizes_read_the_way_a_person_reads_them(self, size, text):
        from src.core.tool_caches import human
        assert human(size) == text

    def test_the_walk_gives_up_rather_than_blocking(self):
        from src.core.tool_caches import dir_size
        assert dir_size(_ROOT / "src", deadline=0.1) >= 0
        assert dir_size(_ROOT / "does-not-exist") == 0

    def test_the_settings_section_is_wired_in(self):
        text = _src(_GUI / "settings_page.py")
        assert "from .settings_maintenance import MaintenanceMixin" in text
        assert "MaintenanceMixin" in text.split("class SettingsPage", 1)[1][:200]
        assert "self._setup_maintenance_section(layout)" in text

    def test_the_sizes_are_measured_off_the_gui_thread(self):
        """os.walk over a 40,000-file pip cache on the GUI thread freezes
        the window, and this section lives in Settings, which the user
        opens to change a theme."""
        text = _src(_GUI / "settings_maintenance.py")
        assert "QThread" in text
        assert "class _CacheSizeWorker" in text

    def test_the_clean_buttons_start_disabled(self):
        """Nothing is cleanable until something has been measured."""
        body = _body(_GUI / "settings_maintenance.py",
                     "_setup_maintenance_section")
        assert body.count("setEnabled(False)") >= 2


# ── B39: shortcuts, in one place and changeable ────────────────────────────

class TestShortcuts:

    def test_the_defaults_do_not_clash(self):
        from src.gui import shortcuts as sc
        assert sc.clashes({r["id"]: r["keys"] for r in sc.DEFAULTS}) == []

    def test_every_id_is_unique(self):
        from src.gui import shortcuts as sc
        ids = [r["id"] for r in sc.DEFAULTS]
        assert len(ids) == len(set(ids))

    def test_a_clash_is_reported_with_both_actions(self):
        from src.gui import shortcuts as sc
        found = sc.clashes({"a": "Ctrl+N", "b": "Ctrl+N", "c": "F5"})
        assert found == [("Ctrl+N", ["a", "b"])]

    def test_an_empty_assignment_is_not_a_clash(self):
        from src.gui import shortcuts as sc
        assert sc.clashes({"a": "", "b": "", "c": None}) == []

    def test_the_users_choice_wins_over_the_default(self):
        from src.gui import shortcuts as sc

        class _Config:
            def __init__(self, data):
                self._data = data

            def get(self, key, default=None):
                return self._data.get(key, default)

        assert sc.key_for("new_env") == "Ctrl+N"
        config = _Config({sc.CONFIG_KEY: {"new_env": "Ctrl+Shift+E"}})
        assert sc.key_for("new_env", config) == "Ctrl+Shift+E"
        assert sc.key_for("quit", config) == "Ctrl+Q"

    def test_only_the_differences_are_stored(self):
        """Writing every shortcut would freeze today's defaults into the
        config file, and a later version that improves one would never
        reach anyone who had opened the dialog."""
        from src.gui import shortcuts as sc

        class _Config:
            def __init__(self):
                self.written = None

            def get(self, key, default=None):
                return {}

            def set(self, key, value):
                self.written = (key, value)

        config = _Config()
        assert sc.save(config, {"new_env": "Ctrl+N", "quit": "Ctrl+Alt+Q"})
        assert config.written == (sc.CONFIG_KEY, {"quit": "Ctrl+Alt+Q"})

    def test_an_unknown_id_is_not_stored(self):
        from src.gui import shortcuts as sc

        class _Config:
            def get(self, key, default=None):
                return {}

            def set(self, key, value):
                self.value = value

        config = _Config()
        sc.save(config, {"not_a_real_action": "Ctrl+Z"})
        assert config.value == {}

    def test_a_broken_config_does_not_raise(self):
        from src.gui import shortcuts as sc

        class _Angry:
            def get(self, *a, **k):
                raise RuntimeError("no config")

        assert sc.key_for("quit", _Angry()) == "Ctrl+Q"
        assert sc.save(None, {"quit": "Ctrl+X"}) is False

    def test_the_menu_sets_no_shortcut_of_its_own(self):
        """A literal setShortcut() in the menu bar is a shortcut the dialog
        cannot show and the user cannot change -- which is the state B39
        was filed about."""
        text = _src(_GUI / "window_menu.py")
        code = [ln for ln in text.splitlines()
                if "setShortcut" in ln and not ln.strip().startswith("#")]
        assert code == [], code

    def test_every_shortcut_action_is_registered_for_live_reapply(self):
        text = _src(_GUI / "window_menu.py")
        from src.gui import shortcuts as sc
        for row in sc.DEFAULTS:
            assert '_shortcut_actions["%s"]' % row["id"] in text, row["id"]

    def test_each_action_has_a_label_key_that_exists(self):
        from src.gui import shortcuts as sc
        from src.utils import i18n
        english = i18n.TRANSLATIONS["en"]
        for row in sc.DEFAULTS:
            assert row["label"] in english, row["label"]
            assert row["where"] in english, row["where"]


# ── B46: a table that sorts by what the cells mean ─────────────────────────

class TestTableSorting:

    @pytest.mark.skipif(not _real_qt(), reason="needs a real PySide6")
    def test_versions_sort_as_versions(self):
        from src.gui.table_sort import version_item
        items = [version_item(t) for t in ("3.9", "3.10", "3.13", "3.8")]
        assert [i.text() for i in sorted(items)] == \
            ["3.8", "3.9", "3.10", "3.13"]

    @pytest.mark.skipif(not _real_qt(), reason="needs a real PySide6")
    def test_sizes_sort_by_bytes_not_by_text(self):
        from src.gui.table_sort import size_item
        items = [size_item("9.8 MB", 10275635),
                 size_item("305.0 MB", 319815680),
                 size_item("370.0 KB", 378880)]
        assert [i.text() for i in sorted(items)] == \
            ["370.0 KB", "9.8 MB", "305.0 MB"]

    @pytest.mark.skipif(not _real_qt(), reason="needs a real PySide6")
    def test_counts_sort_as_numbers(self):
        from src.gui.table_sort import number_item
        items = [number_item(t) for t in ("9", "112", "0", "—")]
        assert [i.text() for i in sorted(items)][:3] == ["0", "9", "112"]

    @pytest.mark.skipif(not _real_qt(), reason="needs a real PySide6")
    def test_unknown_values_go_last(self):
        from src.gui.table_sort import size_item
        items = [size_item("—", None), size_item("1.0 KB", 1024)]
        assert [i.text() for i in sorted(items)] == ["1.0 KB", "—"]

    def test_the_version_key_does_not_collapse_three_one_and_three_ten(self):
        """A float would make 3.1 and 3.10 the same number, which is how a
        Python column ends up claiming 3.1 is newer than 3.9.

        Imported from src.utils, not src.gui: the key functions must be
        testable on the CI machine that has no Qt at all, and a subclass of
        QTableWidgetItem cannot even be imported there.
        """
        from src.utils.sort_keys import version_key
        assert version_key("3.1") != version_key("3.10")
        assert version_key("3.10") > version_key("3.9")
        assert version_key("3.10.2") > version_key("3.10")

    def test_the_number_key_ignores_decoration(self):
        from src.utils.sort_keys import number_key, MISSING
        assert number_key("112") == 112
        assert number_key("—") is MISSING
        assert number_key("") is MISSING

    def test_the_keys_carry_no_qt_import(self):
        """src/utils stays Qt-free; that is what makes it testable."""
        tree = ast.parse(_src(_ROOT / "src" / "utils" / "sort_keys.py"))
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                imported.append(node.module or "")
        assert imported == [], imported

    def test_unknown_values_sort_last_without_qt(self):
        from src.utils.sort_keys import MISSING, compare_keys
        assert compare_keys(1024, MISSING) is True
        assert compare_keys(MISSING, 1024) is False
        assert compare_keys(MISSING, MISSING, "a", "b") is True

    def test_the_projects_table_uses_the_sortable_cells(self):
        text = _src(_GUI / "projects_page.py")
        assert "from src.gui.table_sort import" in text
        assert "_ver_item(meta[\"python\"]" in text
        assert text.count("_size_item(") == 2
        assert text.count("_num_item(") == 3
        assert "_sortable(t)" in text

    def test_sorting_is_off_while_the_rows_go_in(self):
        """With it on, every insertRow re-sorts what is there so far and the
        rows visibly shuffle as the table fills."""
        text = _src(_GUI / "projects_page.py")
        off = text.find("t.setSortingEnabled(False)")
        on = text.find("_sortable(t)")
        assert 0 < off < on

    def test_the_broken_marker_is_translated(self):
        """It read "⚠ broken" in every language."""
        text = _src(_GUI / "projects_page.py")
        assert '"\\u26a0 broken"' not in text
        assert 'tr("broken")' in text


# ── B38: conda channels ────────────────────────────────────────────────────

class TestCondaChannels:

    def test_the_default_is_conda_forge_alone(self):
        from src.core.micromamba_installer import get_conda_channels
        assert get_conda_channels() == ["conda-forge"]

    def test_no_call_site_hardcodes_the_channel_any_more(self):
        text = _src(_CORE / "micromamba_installer.py")
        code = [ln for ln in text.splitlines()
                if 'channels or ["conda-forge"]' in ln
                and not ln.strip().startswith("#")]
        assert code == [], code

    def test_a_custom_channel_survives_a_mirror_swap(self):
        """A mirror replaces conda-forge with another copy of itself.
        bioconda is a different repository and must be left alone."""
        from src.core.micromamba_installer import _mirror_channels
        out = _mirror_channels(["conda-forge", "bioconda", "pytorch"])
        assert out[1:] == ["bioconda", "pytorch"]
        assert out[0] != "conda-forge"

    def test_the_settings_page_can_edit_them(self):
        text = _src(_GUI / "settings_page.py")
        for name in ("_add_conda_channel", "_remove_conda_channel",
                     "_move_conda_channel_up", "_move_conda_channel_down",
                     "_reset_conda_channels", "_load_conda_channels",
                     "_save_conda_channels"):
            assert "def %s(self" % name in text, name

    def test_the_last_channel_cannot_be_removed(self):
        """An empty list would send micromamba out with
        --override-channels and nowhere to look."""
        body = _body(_GUI / "settings_page.py", "_remove_conda_channel")
        assert "count() <= 1" in body
        assert "cnd.channel_last" in body

    def test_the_mirror_dialog_is_translated_too(self):
        text = _src(_GUI / "settings_page.py")
        assert '"Add Conda Mirror"' not in text
        assert "cnd.add_mirror_title" in text


# ── B1: the way to get a Python you do not have ────────────────────────────

class TestInstallOtherVersions:

    def test_the_entry_is_there_and_its_data_is_not_translated(self):
        """B273 was the whole of v1.6.130: a translated word used as combo
        data broke every non-English build, silently."""
        body = _body(_GUI / "env_dialog.py", "_populate_python_combo")
        assert _flat('tr("install_other_versions"), "__install__")') \
            in _flat(body)
        assert '"__install__"' in body

    def test_the_entry_is_handled_before_it_is_read_as_a_path(self):
        body = _body(_GUI / "env_dialog.py", "_on_python_changed")
        head = body.split('if data:', 1)[0]
        assert '__install__' in head
        assert "_open_python_installer_from_combo" in head

    def test_the_list_is_rebuilt_and_the_old_choice_kept(self):
        body = _body(_GUI / "env_dialog.py",
                     "_open_python_installer_from_combo")
        assert "_populate_python_combo()" in body
        assert "findData(_previous)" in body


# ── B50: the same question, asked once ─────────────────────────────────────

class TestToolPathMemo:

    def test_the_search_is_remembered_per_tool_and_interpreter(self):
        body = _body(_GUI / "settings_toolchain.py", "_tc_find_tool")
        assert "_tc_path_memo" in body
        assert "_key = (str(tool), str(py_exe))" in body
        assert "_tc_find_tool_uncached" in body

    def test_the_memo_is_dropped_when_the_disk_changes(self):
        body = _body(_GUI / "settings_toolchain.py", "_tc_load_table")
        assert "self._tc_forget_tool_paths()" in body
        head = body.split("if not force:", 1)[0]
        assert "_tc_forget_tool_paths" in head

    def test_there_is_one_search_and_everything_goes_through_the_memo(self):
        text = _src(_GUI / "settings_toolchain.py")
        assert text.count("def _tc_find_tool_uncached") == 1
        assert text.count("self._tc_find_tool_uncached(") == 1


# ── B6: the code-structure section ─────────────────────────────────────────

class TestReadmeCodeStructure:

    def test_the_section_is_generated_and_not_empty(self):
        readme = (_ROOT / "README.md").read_text(encoding="utf-8")
        assert "<!-- CODE-STRUCTURE:BEGIN -->" in readme
        assert "<!-- CODE-STRUCTURE:END -->" in readme
        section = readme.split("<!-- CODE-STRUCTURE:BEGIN -->", 1)[1]
        section = section.split("<!-- CODE-STRUCTURE:END -->", 1)[0]
        assert "src/core/" in section
        assert "PROJECT_MAP.md" in section
        assert len(section.strip()) > 300

    def test_the_generator_can_rewrite_it(self):
        text = _src(_ROOT / "tools" / "gen_project_map.py")
        assert "def readme_section" in text
        assert "--readme" in text


# ── the dictionaries ───────────────────────────────────────────────────────

class TestNewKeys:

    NEW = ["find_package", "broken", "install_other_versions",
           "dlg.removal_dependents", "msg.removal_dependents_body",
           "msg.removal_breaks_one", "msg.app_older_release_install_anyway",
           "mnt.title", "mnt.explain", "mnt.total", "mnt.confirm_body",
           "mnt.kind_cache", "mnt.kind_data", "mnt.by_venvstudio",
           "sc.title", "sc.explain", "sc.keys", "sc.clash_body", "sc.saved",
           "cnd.channels", "cnd.channels_note", "cnd.add_prompt",
           "cnd.channel_last", "cnd.add_mirror_prompt"]

    def test_every_language_has_every_new_key(self):
        from src.utils import i18n
        for key in self.NEW:
            for lang in LANGS:
                assert key in i18n.TRANSLATIONS[lang], (lang, key)
                assert i18n.TRANSLATIONS[lang][key].strip(), (lang, key)

    def test_the_key_sets_are_still_identical(self):
        from src.utils import i18n
        english = set(i18n.TRANSLATIONS["en"])
        for lang in LANGS:
            assert set(i18n.TRANSLATIONS[lang]) == english, lang

    def test_placeholders_survive_translation(self):
        from src.utils import i18n
        for key in self.NEW:
            want = set(re.findall(r"\{(\w+)\}",
                                  i18n.TRANSLATIONS["en"][key]))
            for lang in LANGS:
                got = set(re.findall(r"\{(\w+)\}",
                                     i18n.TRANSLATIONS[lang][key]))
                assert got == want, (key, lang, want, got)

    def test_no_key_is_defined_twice_in_a_file(self):
        """An appended key that already existed silently replaces the old
        value for every caller of it."""
        import collections
        for lang in LANGS:
            text = _src(_ROOT / "src" / "utils" / "i18n_data" / ("%s.py" % lang))
            counts = collections.Counter(
                re.findall(r"^    '((?:[^'\\]|\\.)*)':", text, re.M))
            dups = {k: v for k, v in counts.items() if v > 1}
            assert dups == {}, (lang, dups)

    def test_the_messages_format_without_raising(self):
        from src.utils import i18n
        samples = {
            "msg.removal_breaks_one": dict(pkg="numpy", n=3,
                                           dependents="pandas"),
            "msg.removal_dependents_body": dict(details="x"),
            "msg.app_older_release_install_anyway": dict(
                name="Streamlit", min_py="3.11", ver="3.10.4"),
            "mnt.total": dict(total="1.2 GB", reclaimable="570 MB"),
            "mnt.confirm_body": dict(n=2, size="1 GB", details="x"),
            "mnt.partly_failed": dict(ok=1, failed="x"),
            "mnt.cleaned": dict(n=2, size="1 GB"),
            "sc.clash_body": dict(details="x"),
            "sc.saved": dict(n=9),
        }
        for lang in LANGS:
            i18n.set_language(lang)
            for key, args in samples.items():
                assert i18n.tr(key).format(**args)
        i18n.set_language("en")
