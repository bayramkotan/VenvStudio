"""B283: the suite must collect on Python 3.10.

v1.6.133's B281 delivery added `import tomllib` at the top of two test
modules. tomllib arrived in Python 3.11; pyproject declares
requires-python >= 3.10 and CI runs the suite on 3.10. Every local run
was on 3.13 or 3.14, so nothing failed until the manual Actions run on
main stopped at collection with ModuleNotFoundError, and every build job
behind it was skipped.

These tests read the source rather than running under 3.10, so they hold
wherever the suite runs: no module may import a 3.11-only standard library
module at the top level without a fallback, and CI must keep the fallback
installed on 3.10.
"""

import ast
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_WORKFLOW = _ROOT / ".github" / "workflows" / "build.yml"

# Standard library modules that do not exist on 3.10.
_NEWER_THAN_310 = {"tomllib"}


def _python_files():
    for top in ("src", "tests", "tools"):
        for path in sorted((_ROOT / top).rglob("*.py")):
            if "__pycache__" not in path.parts:
                yield path


def _unguarded_imports(path):
    """Top-level imports of a 3.11+ module that are not inside a try."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            names = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names = [(node.module or "").split(".")[0]]
        else:
            continue
        for name in names:
            if name in _NEWER_THAN_310:
                try:
                    shown = path.relative_to(_ROOT)
                except ValueError:
                    shown = path.name
                found.append("%s:%d import %s" % (shown, node.lineno, name))
    return found


class TestCollectsOnPython310:

    def test_no_top_level_import_of_a_311_only_module(self):
        bad = [hit for p in _python_files() for hit in _unguarded_imports(p)]
        assert not bad, "\n".join(bad)

    def test_the_checker_catches_the_b281_line(self, tmp_path):
        probe = tmp_path / "probe.py"
        probe.write_text("import os\nimport tomllib\n", encoding="utf-8")
        assert len(_unguarded_imports(probe)) == 1

    def test_the_checker_accepts_a_guarded_import(self, tmp_path):
        probe = tmp_path / "probe.py"
        probe.write_text(
            "try:\n    import tomllib\nexcept ModuleNotFoundError:\n"
            "    tomllib = None\n", encoding="utf-8")
        assert _unguarded_imports(probe) == []


@pytest.fixture(scope="module")
def workflow():
    return _WORKFLOW.read_text(encoding="utf-8")


class TestCiKeepsTheFallback:

    def test_ci_still_tests_310(self, workflow):
        assert '"3.10"' in workflow

    def test_ci_installs_tomli_on_310_only(self, workflow):
        assert "\"tomli; python_version < '3.11'\"" in workflow


class TestManualRunsCarryATitle:
    """Bayram: every run reads version first, then a short title. A manual
    run showed only the workflow name."""

    def test_the_run_is_named_from_the_input(self, workflow):
        assert "run-name: ${{ inputs.title }}" in workflow

    def test_dispatch_takes_a_title(self, workflow):
        head = workflow.split("jobs:", 1)[0]
        assert "workflow_dispatch:" in head
        assert "title:" in head.split("workflow_dispatch:", 1)[1]
