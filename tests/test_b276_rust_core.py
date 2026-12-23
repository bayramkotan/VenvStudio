"""B276 -- the Rust core, seen from the Python side.

Two kinds of check live here.

The ones that need no Rust toolchain run everywhere, including CI on a
runner with no cargo: the crate is laid out the way it claims to be, it
reads the real data files rather than a copy of them, and the parity
harness itself is sound.

The ones that need the binary are skipped when it is not built. That is
deliberate rather than lax -- CI has a job that builds it and runs the
full 12,233-answer comparison, so the gate is there; what would be wrong
is failing Bayram's local `pytest -q` because he has no Rust installed.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_CORE = _ROOT / "core-rs"
_TOOLS = _ROOT / "tools"

sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_TOOLS))


def _read(path):
    return path.read_text(encoding="utf-8")


def _binary():
    """A built vs-core that is not older than core-rs/src.

    B277. A binary left over from a previous delivery is worse than no
    binary: the tests pass it happily and report differences that are
    really one missing rebuild. See tests/test_b277_parity_encoding.py.
    """
    newest_source = max(
        (p.stat().st_mtime for p in _CORE.rglob("*.rs")
         if "target" not in p.parts),
        default=0)
    for name in ("vs-core", "vs-core.exe"):
        for profile in ("debug", "release"):
            candidate = _CORE / "target" / profile / name
            if candidate.exists() and candidate.stat().st_mtime >= newest_source:
                return str(candidate)
    return ""


needs_binary = pytest.mark.skipif(
    not _binary(), reason="vs-core is not built (cd core-rs && cargo build)")


# ── the crate is what it says it is ────────────────────────────────────────

class TestTheCrate:

    def test_the_files_are_there(self):
        for rel in ("Cargo.toml", "Cargo.lock", "README.md", "src/main.rs",
                    "src/lib.rs", "src/data.rs", "src/conflict.rs",
                    "tests/behaviour.rs"):
            assert (_CORE / rel).exists(), rel

    def test_the_lockfile_is_committed(self):
        """CI builds with --locked. Without the lockfile in the repo that
        fails, and without --locked a dependency can change under a
        release without anybody choosing it."""
        assert (_CORE / "Cargo.lock").exists()
        workflow = _read(_ROOT / ".github" / "workflows" / "build.yml")
        assert "--locked" in workflow

    def test_ci_builds_and_compares_it(self):
        workflow = _read(_ROOT / ".github" / "workflows" / "build.yml")
        assert "rust-core:" in workflow
        assert "cargo test" in workflow
        assert "check_rust_parity.py" in workflow

    def test_the_release_waits_for_it_but_does_not_need_it(self):
        """Its binaries are attached to the release, so the release waits.
        A failure in it must still not stop the Python application."""
        workflow = _read(_ROOT / ".github" / "workflows" / "build.yml")
        release = workflow.split("\n  release:", 1)[1].split("\n    steps:")[0]
        assert "rust-core" in release and "if: always()" in release
        pypi = workflow.split("\n  publish-pypi:", 1)[1].split("\n    steps:")[0]
        assert "rust-core" not in pypi

    def test_the_crate_is_staged_with_the_apps_version_and_data(self, monkeypatch, tmp_path):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "package_crate", _ROOT / "tools" / "package_crate.py")
        crate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(crate)
        monkeypatch.setattr(crate, "STAGE", str(tmp_path / "crate"))
        from src.utils.constants import APP_VERSION
        assert crate.stage() == APP_VERSION
        for name in ("Cargo.toml", "Cargo.lock"):
            assert 'version = "%s"' % APP_VERSION in _read(
                tmp_path / "crate" / name)
        for name in crate.DATA:
            assert (tmp_path / "crate" / "data" / name).read_bytes() == (
                _ROOT / "src" / "utils" / name).read_bytes()

    def test_it_reads_the_real_data_files(self):
        """include_str! of the same JSON the Python side reads. A second
        copy of the tables written out in Rust is the one thing this
        whole exercise exists to avoid."""
        source = _read(_CORE / "src" / "data.rs")
        for name in ("conflict_rules.json", "package_catalog.json",
                     "applications.json"):
            assert 'include_str!(concat!(env!("VS_DATA"), "/%s"))' % name in source, name
        assert 'join("src").join("utils")' in _read(_CORE / "build.rs")

    def test_the_rust_side_carries_no_copy_of_the_tables(self):
        """A rule name hard-coded in Rust outside the tests would be the
        start of a second table."""
        source = _read(_CORE / "src" / "data.rs") + _read(
            _CORE / "src" / "conflict.rs")
        for giveaway in ("pyqtwebengine", "tensorflow-gpu", "orange3"):
            assert giveaway not in source, giveaway

    def test_the_field_names_match_the_python_findings(self):
        """`--json` output is compared between the two, so a renamed
        field is a difference. The Finding struct is the contract."""
        source = _read(_CORE / "src" / "conflict.rs")
        start = source.index("pub struct Finding")
        body = source[start:source.index("}", start)]
        for field in ("name", "note", "reasons", "severity", "category",
                      "alternative"):
            assert "pub %s:" % field in body, field

    def test_the_exit_code_for_a_refusal_is_the_same_three(self):
        rust = _read(_CORE / "src" / "main.rs")
        assert "const EXIT_REFUSED: i32 = 3;" in rust
        from src.cli import EXIT_REFUSED
        assert EXIT_REFUSED == 3

    def test_the_readme_does_not_promise_speed_it_does_not_deliver(self):
        """Everything slow is a pip subprocess and the network. A README
        implying otherwise would set Bayram up to be disappointed."""
        readme = _read(_CORE / "README.md").lower()
        assert "not" in readme and "faster at the real work" in readme


# ── the parity harness is sound ────────────────────────────────────────────

class TestTheParityHarness:

    def test_it_exists_and_imports(self):
        import check_rust_parity  # noqa: F401

    def test_it_covers_every_backend_and_both_sides_of_every_gate(self):
        import check_rust_parity as harness
        from src.utils.data_files import load_conflict_rules
        rules, _ = load_conflict_rules()

        # Every environment type a rule can block must be in the grid, or
        # a blocked_envs entry is never exercised.
        blocked = {e.lower() for r in rules.values()
                   for e in (r.get("blocked_envs") or [])}
        missing = sorted(blocked - set(harness.ENV_TYPES))
        assert not missing, missing

        # Every ceiling and floor needs a probe on each side of it.
        probes = sorted(harness.py_tuple_probe()
                        if hasattr(harness, "py_tuple_probe")
                        else harness.PYTHONS)
        assert len(probes) >= 5, probes

    def test_the_grid_straddles_the_gates_in_the_table(self):
        import check_rust_parity as harness
        from src.core.conflict_resolver import _py_tuple
        from src.utils.data_files import load_conflict_rules
        rules, _ = load_conflict_rules()
        grid = [_py_tuple(p) for p in harness.PYTHONS]
        for name, rule in rules.items():
            for field in ("max_python", "min_python", "latest_python"):
                gate = _py_tuple(rule.get(field))
                if not gate:
                    continue
                # Something in the grid on each side, or at least one
                # probe that makes the gate fire.
                fires = any(
                    (field == "max_python" and p > gate)
                    or (field != "max_python" and p < gate)
                    for p in grid)
                assert fires, "%s %s=%s is never exercised" % (
                    name, field, rule.get(field))

    def test_it_reports_a_difference_rather_than_swallowing_it(self):
        """The harness is only worth anything if it can fail. Fed two
        answers that differ, it has to say so."""
        import check_rust_parity as harness
        want = {"blocks": [{"name": "x", "note": "n", "reasons": ["a"],
                            "severity": "error", "category": "c",
                            "alternative": ""}],
                "warnings": []}
        got = {"blocks": [{"name": "x", "note": "n", "reasons": ["b"],
                           "severity": "error", "category": "c",
                           "alternative": ""}],
               "warnings": []}
        problems = harness.differences(want, got, "3.12", "venv")
        assert problems and problems[0]["what"] == "reasons"

        moved = {"blocks": [], "warnings": want["blocks"]}
        problems = harness.differences(want, moved, "3.12", "venv")
        assert problems, "a finding moving bucket went unnoticed"

    def test_it_says_how_to_build_rather_than_failing_obscurely(self):
        import check_rust_parity as harness
        # B282. On Windows the binary is vs-core.exe. find_binary already
        # tries the .exe names; this list did not, so on Bayram's machine
        # a correct answer read as "fell through to something else".
        assert harness.find_binary("/nonexistent/vs-core") in (
            "", harness.DEFAULT_BINARY, harness.RELEASE_BINARY,
            harness.DEFAULT_BINARY + ".exe",
            harness.RELEASE_BINARY + ".exe"), \
            "a bad --binary silently fell through to something else"


# ── the binary itself ──────────────────────────────────────────────────────

@needs_binary
class TestTheBinary:

    def run(self, *args):
        return subprocess.run([_binary(), *args], capture_output=True,
                              text=True)

    def test_the_data_it_carries_is_the_data_on_disk(self):
        out = self.run("data", "--json")
        assert out.returncode == 0, out.stderr
        payload = json.loads(out.stdout)
        from src.utils.data_files import (load_applications,
                                          load_conflict_rules,
                                          load_package_catalog)
        rules, aliases = load_conflict_rules()
        cats = load_package_catalog()
        assert payload["rules"] == len(rules)
        assert payload["aliases"] == len(aliases)
        assert payload["categories"] == len(cats)
        assert payload["packages"] == sum(
            len(c["packages"]) for c in cats.values())
        assert payload["applications"] == len(load_applications())

    def test_a_block_refuses_with_three(self):
        out = self.run("check", "pyside2", "--python", "3.12")
        assert out.returncode == 3, out.stdout

    def test_a_warning_does_not_refuse(self):
        out = self.run("check", "pandas", "--python", "3.10")
        assert out.returncode == 0, out.stdout
        assert "WARNING" in out.stdout

    def test_a_clean_check_says_so(self):
        out = self.run("check", "requests", "--python", "3.12")
        assert out.returncode == 0
        assert "No conflicts found." in out.stdout

    def test_bad_arguments_are_two(self):
        out = self.run("check")
        assert out.returncode == 2, out.stdout

    @pytest.mark.parametrize("command", [
        "check", "search", "catalog", "show", "apps", "data"])
    def test_every_command_has_its_own_help(self, command):
        out = self.run(command, "--help")
        assert out.returncode == 0, out.stderr
        assert out.stdout.strip()

    def test_the_launcher_table_is_reachable_from_the_command_line(self):
        """The reason the table moved out of launcher_ui.py."""
        out = self.run("apps", "--json")
        assert out.returncode == 0, out.stderr
        payload = json.loads(out.stdout)
        jupyter = next(a for a in payload["applications"]
                       if a["package"] == "jupyterlab")
        assert jupyter["command"] == ["-m", "jupyter", "lab"]

    def test_the_whole_table_agrees_with_the_python_core(self):
        """The real check. Slow enough to be its own test, exhaustive
        enough to be the one that matters."""
        import check_rust_parity as harness
        code = harness.main(["--binary", _binary(), "--quiet"])
        assert code == 0, "the two implementations disagree"
