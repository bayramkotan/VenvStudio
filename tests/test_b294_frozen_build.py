"""B292-B294: the .exe, the AppImage and the macOS binary have to run.

v1.6.133 and v1.6.134 published three packages that stopped at import. Only
the wheel had been checked.
"""

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def build(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT))
    monkeypatch.chdir(ROOT)
    import build
    return build


def test_every_data_file_is_bundled(build):
    command = " ".join(build.build_command(one_file=True))
    for path in (ROOT / "src").rglob("*"):
        if (path.is_file() and "__pycache__" not in path.parts
                and path.suffix not in (".py", ".pyc", ".pyo")):
            assert path.relative_to(ROOT).as_posix() in command.replace("\\", "/")


def test_nothing_that_is_imported_is_excluded(build):
    imported = set()
    for path in [ROOT / "main.py", *(ROOT / "src").rglob("*.py")]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, ast.Import):
                imported |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                imported.add(node.module)
    tops = imported | {n.split(".")[0] for n in imported}
    assert not tops & set(build.get_excludes())


def test_every_job_that_builds_a_binary_runs_it():
    text = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
    jobs = re.split(r"(?m)^  (?=[\w-]+:\s*$)", text)
    building = [j for j in jobs if re.search(r"run: python build\.py", j)]
    assert len(building) == 3     # Windows, macOS, Linux
    for job in building:
        assert "tools/check_frozen.py" in job, job.splitlines()[0]
        assert job.index("check_frozen.py") < max(job.rfind("upload-artifact"), job.rfind("release upload"))


@pytest.mark.parametrize("argv,ours", [
    ([], False), (["-psn_0_12345"], False),
    (["--multiprocessing-fork", "x"], False), (["version"], True),
])
def test_b292_the_binary_answers_commands(argv, ours, monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(ROOT))
    import main
    monkeypatch.setattr(sys, "argv", ["VenvStudio", *argv])
    if ours:
        with pytest.raises(SystemExit) as stop:
            main._command_line()
        assert not stop.value.code
        assert "VenvStudio" in capsys.readouterr().out
    else:
        assert main._command_line() is False


def test_b293_missing_libraries_are_not_reported_through_qt():
    text = (ROOT / "main.py").read_text(encoding="utf-8")
    body = text.split("def _check_qt_xcb_deps", 1)[1].split("\ndef ", 1)[0]
    assert "QMessageBox" not in body
