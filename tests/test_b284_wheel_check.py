"""B284: the wheel that ships is checked, not only its configuration.

v1.6.133 reached PyPI with its brand marks as data-files under
sys.prefix, and a `pip install --user` opened the About window without
them. B281 fixed where the marks live. Bayram, 2026-12-14: other people
must not run into this, and it must not happen in the next release.

tools/check_wheel_brand.py installs a wheel with --user into an empty
user base and asks for every mark with sys.prefix pointed nowhere. Run
against the v1.6.133 wheel it reports 0 of 8; against the current source
8 of 8. These tests keep it wired in where it matters: in the tests job
that every build waits on, and in front of the PyPI upload, against the
exact file being uploaded.
"""

import ast
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_TOOL = _ROOT / "tools" / "check_wheel_brand.py"
_WORKFLOW = _ROOT / ".github" / "workflows" / "build.yml"


@pytest.fixture(scope="module")
def workflow():
    return _WORKFLOW.read_text(encoding="utf-8")


def _job(workflow, name):
    """The text of one job, from its header to the next job's."""
    head = "\n  %s:\n" % name
    assert head in workflow, name
    body = workflow.split(head, 1)[1]
    nxt = [i for i, line in enumerate(body.splitlines())
           if line.startswith("  ") and not line.startswith("   ")
           and line.rstrip().endswith(":") and not line.lstrip().startswith("#")]
    lines = body.splitlines()
    return "\n".join(lines[:nxt[0]] if nxt else lines)


class TestTheToolIsThere:

    def test_it_exists_and_parses(self):
        ast.parse(_TOOL.read_text(encoding="utf-8"))

    def test_it_installs_with_user(self):
        src = _TOOL.read_text(encoding="utf-8")
        assert '"--user"' in src
        assert "PYTHONUSERBASE" in src

    def test_it_points_sys_prefix_nowhere(self):
        assert "sys.prefix = " in _TOOL.read_text(encoding="utf-8")

    def test_it_runs_outside_the_source_tree(self):
        assert "cwd=outside" in _TOOL.read_text(encoding="utf-8")


class TestCiRunsIt:

    def test_the_tests_job_runs_it(self, workflow):
        job = _job(workflow, "tests")
        assert "python tools/check_wheel_brand.py" in job

    def test_it_runs_before_the_pypi_upload(self, workflow):
        job = _job(workflow, "publish-pypi")
        check = job.find("tools/check_wheel_brand.py --wheel")
        upload = job.find("gh-action-pypi-publish")
        assert check != -1 and upload != -1
        assert check < upload

    def test_the_upload_check_reads_the_built_dist(self, workflow):
        assert 'check_wheel_brand.py --wheel "dist/*.whl"' in workflow
