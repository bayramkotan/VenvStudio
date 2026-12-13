"""B19 / B32 — the CLI does what the window does, and the checks run.

Bayram asked whether `vs` already did everything. It did not: ten commands
against a window with four pages and thirty-two menu actions, and -- the
part that mattered -- it went round the Conflict Manager entirely.
MEASURED on v1.6.131 before this work: src/cli.py mentioned check_static
zero times and check_removal zero times, so

    vs install ENV pyside2        installed it on Python 3.13
    (the same install from the window was refused)

    vs uninstall ENV numpy        removed it with pandas still installed
    (pip does not warn, and neither did we)

The first class of test below is therefore not about new commands at all:
it holds the checks in place, so they cannot quietly fall out again.

The rest is the shape of a command-line interface, which is an interface
like any other: the command list that decides CLI-vs-GUI dispatch, the
exit codes a script reads, --json where a machine is the reader, and the
help text, which is the only documentation a CLI has.
"""
import argparse
import ast
import io
import json
import contextlib
import pathlib
import re
import sys

import pytest

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLI = _ROOT / "src" / "cli.py"


def _src(path):
    return path.read_text(encoding="utf-8", errors="replace")


def _body(path, name):
    text = _src(path)
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == name:
            lines = text.splitlines(True)
            return "".join(lines[node.lineno - 1:
                                 getattr(node, "end_lineno", node.lineno)])
    raise AssertionError("%s not found in %s" % (name, path.name))


def _flat(text):
    return re.sub(r"\s+", "", text)


def _parser():
    """The real parser, built the way run_cli builds it.

    run_cli parses and then runs, so the parser cannot simply be asked for
    itself; it is rebuilt here by calling run_cli with -h and catching the
    SystemExit, and separately walked through its registered subparsers.
    """
    from src import cli
    holder = {}
    original = argparse.ArgumentParser.parse_args

    def _capture(self, *a, **k):
        holder.setdefault("parser", self)
        raise SystemExit(0)

    argparse.ArgumentParser.parse_args = _capture
    try:
        with contextlib.suppress(SystemExit):
            cli.run_cli(["vs", "list"])
    finally:
        argparse.ArgumentParser.parse_args = original
    assert "parser" in holder, "run_cli did not build a parser"
    return holder["parser"]


def _subparsers(parser):
    for action in parser._actions:
        if isinstance(getattr(action, "choices", None), dict):
            return action.choices
    raise AssertionError("no subparsers found")


# ── B32: the checks the CLI did not have ───────────────────────────────────

class TestConflictChecksAreWired:

    def test_the_cli_consults_the_conflict_manager_at_all(self):
        """The measurement that started this: zero mentions."""
        text = _src(_CLI)
        assert text.count("check_static") >= 1
        assert text.count("check_removal") >= 1

    def test_install_checks_before_installing(self):
        body = _flat(_body(_CLI, "_pkg_op"))
        assert "_preflight_install(" in body
        assert "_preflight_removal(" in body
        # and it must happen BEFORE the packages are touched
        order = _body(_CLI, "_pkg_op")
        assert order.index("_preflight_install") < order.index("pm.install_packages")

    def test_a_preset_is_checked_too(self):
        body = _flat(_body(_CLI, "_cmd_preset_op"))
        assert "_preflight_install(" in body
        assert "_preflight_removal(" in body

    def test_import_and_upgrade_are_checked(self):
        """Both install packages, so both go through the same gate."""
        for name in ("_cmd_import", "_cmd_upgrade"):
            assert "_preflight_install(" in _flat(_body(_CLI, name)), name

    def test_a_block_refuses_with_its_own_exit_code(self):
        """3, not 1: a script has to be able to tell "this would break your
        environment" from "pip fell over"."""
        from src import cli

        # Exercised through the real CONFLICT_RULES rather than a stub:
        # pyside2's own requires-python stops at 3.10, which is the rule
        # that still holds after the v1.6.131 audit.
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_install(_FakeInfo("3.13"), ["pyside2"])
        assert rc == cli.EXIT_REFUSED
        assert "Refused" in out.getvalue()

    def test_force_installs_anyway_and_says_so(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_install(_FakeInfo("3.13"), ["pyside2"],
                                        force=True)
        assert rc == 0
        assert "--force" in out.getvalue()

    def test_a_clean_install_prints_nothing_and_proceeds(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_install(_FakeInfo("3.13"), ["requests"])
        assert rc == 0
        assert out.getvalue() == ""

    def test_a_warning_does_not_stop_the_install(self):
        """A warning that stops the command is a block under another name."""
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_install(_FakeInfo("3.9"), ["tensorflow"])
        assert rc == 0
        assert out.getvalue().strip() != ""

    def test_removal_with_no_dependents_is_silent(self, monkeypatch):
        from src import cli
        from src.core import conflict_resolver as cr
        monkeypatch.setattr(cr, "installed_requirements",
                            lambda *_a, **_k: {"numpy": []})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_removal(_FakeInfo("3.13"), ["numpy"])
        assert rc == 0
        assert out.getvalue() == ""

    def test_removal_with_dependents_refuses_without_a_terminal(self,
                                                                monkeypatch):
        """A script that pipes nothing in must not be taken as a yes."""
        from src import cli
        from src.core import conflict_resolver as cr
        monkeypatch.setattr(cr, "installed_requirements",
                            lambda *_a, **_k: {"pandas": ["numpy"],
                                               "numpy": []})
        monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_removal(_FakeInfo("3.13"), ["numpy"])
        assert rc == cli.EXIT_REFUSED
        assert "pandas" in out.getvalue()
        assert "-y" in out.getvalue()

    def test_removal_with_dependents_proceeds_with_yes(self, monkeypatch):
        from src import cli
        from src.core import conflict_resolver as cr
        monkeypatch.setattr(cr, "installed_requirements",
                            lambda *_a, **_k: {"pandas": ["numpy"],
                                               "numpy": []})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._preflight_removal(_FakeInfo("3.13"), ["numpy"],
                                        assume_yes=True)
        assert rc == 0
        assert "pandas" in out.getvalue()

    def test_a_broken_check_never_blocks_the_command(self, monkeypatch):
        """The check is there to help. If it raises, the user still gets to
        install their package."""
        from src import cli
        from src.core import conflict_resolver as cr

        def _angry(*_a, **_k):
            raise RuntimeError("no table")

        monkeypatch.setattr(cr, "check_static", _angry)
        monkeypatch.setattr(cr, "check_removal", _angry)
        assert cli._preflight_install(_FakeInfo("3.13"), ["x"]) == 0
        assert cli._preflight_removal(_FakeInfo("3.13"), ["x"]) == 0


class _FakeInfo:
    """An environment with a known Python and no interpreter on disk."""

    def __init__(self, py):
        self._py = py
        self.name = "fake"
        self.path = "/nonexistent/fake"
        self.env_type = "venv"


@pytest.fixture(autouse=True)
def _no_subprocess_version(monkeypatch):
    """_env_python_version shells out; _FakeInfo has no interpreter, so it
    is answered from the fake instead of timing out per test."""
    from src import cli
    monkeypatch.setattr(
        cli, "_env_python_version",
        lambda info, timeout=10.0: getattr(info, "_py", "3.13"))
    monkeypatch.setattr(cli, "_interpreter_path", lambda info: "")


# ── the command list and dispatch ──────────────────────────────────────────

class TestCommandList:

    def test_every_registered_command_is_in_COMMANDS(self):
        """B200's trap, which is now a bigger trap: a command missing from
        COMMANDS is not a missing command, it LAUNCHES THE GUI."""
        from src.cli import COMMANDS
        registered = set(_subparsers(_parser()))
        assert registered == set(COMMANDS), (
            registered.symmetric_difference(COMMANDS))

    def test_there_are_at_least_thirty_commands(self):
        from src.cli import COMMANDS
        assert len(COMMANDS) >= 30
        assert len(set(COMMANDS)) == len(COMMANDS)

    def test_the_old_commands_all_survive(self):
        from src.cli import COMMANDS
        for old in ("list", "create", "delete", "packages", "install",
                    "uninstall", "preset", "update", "version", "completion"):
            assert old in COMMANDS, old

    @pytest.mark.parametrize("spelling", [
        "doctor", "DOCTOR", "--doctor", "--DOCTOR", "export", "run", "cache",
    ])
    def test_a_new_command_is_recognised_as_cli(self, spelling):
        from src.cli import is_cli_invocation
        assert is_cli_invocation(["vs", spelling])

    def test_an_unknown_word_still_reaches_argparse(self):
        from src.cli import is_cli_invocation
        assert is_cli_invocation(["vs", "--nonsense"])
        assert not is_cli_invocation(["vs", "nonsense"])
        assert not is_cli_invocation(["vs"])

    def test_every_command_has_a_handler(self):
        for name, parser in _subparsers(_parser()).items():
            assert parser.get_default("func") is not None, name

    def test_every_command_prints_its_own_help(self):
        from src.cli import run_cli, COMMANDS
        for name in COMMANDS:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), \
                    contextlib.redirect_stderr(buf):
                with pytest.raises(SystemExit) as exc:
                    run_cli(["vs", name, "-h"])
            assert exc.value.code == 0, name
            assert name in buf.getvalue(), name


class TestHelpText:
    """The help is the only documentation a CLI has."""

    def test_the_epilog_mentions_every_command(self):
        from src.cli import COMMANDS
        epilog = _parser().epilog or ""
        missing = [c for c in COMMANDS
                   if not re.search(r"\bvs %s\b" % re.escape(c), epilog)]
        # `completion` is documented in its own paragraph further down.
        assert set(missing) <= {"completion"}, missing

    def test_the_exit_codes_are_documented(self):
        epilog = _parser().epilog or ""
        assert "Exit codes" in epilog
        assert "refused by the conflict check" in epilog

    def test_the_module_docstring_shows_the_new_commands(self):
        import src.cli as cli
        doc = cli.__doc__ or ""
        for example in ("vs run ml", "vs export ml", "vs doctor",
                        "vs search", "vs cache"):
            assert example in doc, example


class TestExitCodes:

    def test_refused_is_three(self):
        from src.cli import EXIT_REFUSED
        assert EXIT_REFUSED == 3

    def test_a_missing_environment_is_one(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._cmd_path(argparse.Namespace(env="definitely-not-here"))
        assert rc == 1
        assert "not found" in out.getvalue()


class TestMachineReadableOutput:

    WANT = ["info", "outdated", "check", "search", "catalog", "show",
            "pythons", "tools", "cache"]

    @pytest.mark.parametrize("name", WANT)
    def test_json_is_available(self, name):
        parser = _subparsers(_parser())[name]
        flags = [o for a in parser._actions for o in a.option_strings]
        assert "--json" in flags, name

    def test_config_accepts_json_on_either_side_of_the_verb(self):
        """argparse overwrites a parent's value with the subparser's
        default, so a plain store_true here accepted --json and then
        silently undid it."""
        config = _subparsers(_parser())["config"]
        sub = _subparsers(config)
        for name in ("list", "get"):
            action = [a for a in sub[name]._actions
                      if "--json" in a.option_strings]
            assert action, name
            assert action[0].default is argparse.SUPPRESS, name


# ── activation, which cannot do what it says ───────────────────────────────

class TestActivate:

    def test_every_shell_has_a_script_and_a_template(self):
        from src.cli import _ACTIVATE
        for shell, entry in _ACTIVATE.items():
            script, template = entry
            assert script and "{path}" in template, shell

    def test_the_path_uses_one_separator(self, tmp_path):
        """`vs activate demo -s powershell` on Linux printed
        /tmp/envs/demo/bin\\Activate.ps1 -- both separators in one path,
        which no shell accepts. pwsh runs on Linux too."""
        from src import cli
        import os
        info = _FakeInfo("3.13")
        info.path = str(tmp_path / "demo")
        for shell in cli._ACTIVATE:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                with contextlib.suppress(Exception):
                    cli._cmd_activate(argparse.Namespace(
                        env="demo", shell=shell))
            # _cmd_activate resolves the env itself, so the formatting is
            # checked directly as well:
            script, template = cli._ACTIVATE[shell]
            line = template.format(
                path=os.path.join(str(info.path), "bin", script))
            wrong = "\\" if os.sep == "/" else "/"
            assert wrong not in line, (shell, line)

    def test_the_shell_guess_is_one_of_the_known_shells(self):
        from src.cli import _ACTIVATE, _guess_shell
        assert _guess_shell() in _ACTIVATE

    def test_it_says_what_it_cannot_do(self):
        """A process cannot activate a venv for its parent shell. Saying so
        beats appearing to work and leaving the shell untouched."""
        doc = _body(_CLI, "_cmd_activate")
        assert "cannot activate for its parent" in doc or \
               "cannot change its parent" in doc
        assert "eval" in doc


class TestRun:

    def test_the_environment_is_put_in_front_of_path(self):
        from src import cli
        import os
        info = _FakeInfo("3.13")
        info.path = os.path.join(os.sep, "tmp", "envs", "demo")
        env = cli._env_with_venv(info)
        bindir = os.path.join(str(info.path),
                              "Scripts" if os.name == "nt" else "bin")
        assert env["VIRTUAL_ENV"] == str(info.path)
        assert env["PATH"].split(os.pathsep)[0] == bindir
        assert "PYTHONHOME" not in env

    def test_a_missing_command_says_how_to_get_it(self):
        body = _body(_CLI, "_cmd_run")
        assert "FileNotFoundError" in body
        assert "vs install" in body
        assert "127" in body

    def test_the_child_exit_code_is_returned(self):
        body = _body(_CLI, "_cmd_run")
        assert "return subprocess.call(" in body


# ── the version column that ran into the path ──────────────────────────────

class TestToolVersions:

    @pytest.mark.parametrize("raw,want", [
        ("uv 0.11.32 (x86_64-unknown-linux-gnu)", "0.11.32"),
        ("Poetry (version 2.4.3)", "2.4.3"),
        ("1.4.3", "1.4.3"),
        ("pdm, version 2.20.1", "2.20.1"),
        ("conda 24.9.2", "24.9.2"),
    ])
    def test_only_the_number_is_kept(self, raw, want):
        from src.cli import _version_number
        assert _version_number(raw) == want

    def test_nothing_in_nothing_out(self):
        from src.cli import _version_number
        assert _version_number("") == ""
        assert _version_number(None) == ""

    def test_every_managed_tool_is_named(self):
        from src.cli import MANAGED_TOOLS
        for tool in ("uv", "poetry", "pdm", "hatch", "pixi", "micromamba",
                     "pipx", "conda"):
            assert tool in MANAGED_TOOLS, tool


# ── the catalogue, read from its real shape ────────────────────────────────

class TestCatalogReading:

    def test_the_rows_match_the_catalogue(self):
        """PACKAGE_CATALOG is {category: {"icon", "packages": [{"name",
        "desc"}]}}. Read as {category: {name: desc}} -- which is what the
        first version of this did -- every description came back as a list
        and `vs search` raised AttributeError."""
        from src.cli import _catalog_rows
        from src.utils.constants import PACKAGE_CATALOG
        rows = _catalog_rows()
        expected = sum(len((e or {}).get("packages", []) or [])
                       for e in PACKAGE_CATALOG.values())
        assert len(rows) == expected
        assert expected >= 500
        for category, name, desc in rows:
            assert isinstance(category, str) and category
            assert isinstance(name, str) and name
            assert isinstance(desc, str)

    def test_the_counts_cover_every_category(self):
        from src.cli import _catalog_counts
        from src.utils.constants import PACKAGE_CATALOG
        counts = _catalog_counts()
        assert set(counts) == set(PACKAGE_CATALOG)
        assert sum(counts.values()) >= 500

    def test_search_finds_a_known_package(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._cmd_search(argparse.Namespace(query="pandas",
                                                    json=False))
        assert rc == 0
        assert "pandas" in out.getvalue()

    def test_search_reports_a_miss_rather_than_an_empty_screen(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._cmd_search(argparse.Namespace(
                query="zzzznotathing", json=False))
        assert rc == 1
        assert "Nothing in the catalogue" in out.getvalue()

    def test_search_json_is_json(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli._cmd_search(argparse.Namespace(query="pandas", json=True))
        rows = json.loads(out.getvalue())
        assert rows and {"category", "name", "description"} <= set(rows[0])


# ── export, from one set of generators ─────────────────────────────────────

FREEZE = "numpy==2.1.0\npandas==2.2.3\n# a comment\nrequests==2.32.3\n"


class TestExportText:

    def test_every_format_renders(self):
        from src.core import env_export_text as ex
        for fmt in ex.FORMATS:
            text = ex.render(fmt, "demo", FREEZE, "3.12")
            assert text.strip(), fmt

    def test_an_unknown_format_is_refused(self):
        from src.core import env_export_text as ex
        with pytest.raises(ValueError):
            ex.render("parquet", "demo", FREEZE)

    def test_the_tables_agree_with_the_format_list(self):
        from src.core import env_export_text as ex
        assert set(ex.DEFAULT_NAME) == set(ex.FORMATS)
        assert set(ex.EXTRA_FILES) == set(ex.FORMATS)

    def test_comments_do_not_become_dependencies(self):
        from src.core import env_export_text as ex
        assert "# a comment" not in ex.pyproject(FREEZE)
        assert "# a comment" not in ex.conda_yml(FREEZE)
        assert '"# a comment"' not in ex.env_json("demo", FREEZE)

    def test_the_dockerfile_uses_the_environments_python(self):
        from src.core import env_export_text as ex
        assert "FROM python:3.11-slim" in ex.dockerfile("3.11")
        assert "requirements.txt" in ex.dockerfile()

    def test_compose_ships_a_second_dockerfile_and_says_so(self):
        from src.core import env_export_text as ex
        assert ex.EXTRA_FILES["compose"] == ("Dockerfile", "requirements.txt")
        assert "FROM python:3.12-slim" in ex.render_extra(
            "compose", "Dockerfile", FREEZE, "3.12")

    def test_the_json_export_parses_and_counts(self):
        from src.core import env_export_text as ex
        data = json.loads(ex.env_json("demo", FREEZE, "3.12"))
        assert data["environment"] == "demo"
        assert data["python_version"] == "3.12"
        assert data["package_count"] == 3
        assert {"name": "pandas", "version": "2.2.3"} in data["packages"]

    def test_pyproject_is_toml_shaped(self):
        from src.core import env_export_text as ex
        text = ex.pyproject(FREEZE, "3.11", name="thing")
        assert '[project]' in text and 'name = "thing"' in text
        assert 'requires-python = ">=3.11"' in text
        assert '    "numpy==2.1.0",' in text

    def test_conda_yml_lists_pip_dependencies(self):
        from src.core import env_export_text as ex
        text = ex.conda_yml(FREEZE, "3.12")
        assert "  - python=3.12" in text
        assert "    - numpy==2.1.0" in text

    def test_nothing_here_imports_qt(self):
        """The whole reason this module exists: the CLI cannot import the
        GUI, and the formats were written inside it."""
        tree = ast.parse(_src(_ROOT / "src" / "core" / "env_export_text.py"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names.append(node.module or "")
        assert not [n for n in names if "PySide" in n or "Qt" in n], names


class TestTheWindowUsesTheSameGenerators:
    """Written twice, a Dockerfile would drift and nobody would notice
    until the window and the CLI produced different images."""

    GUI = _ROOT / "src" / "gui" / "env_export.py"

    def test_the_gui_calls_the_shared_module(self):
        text = _src(self.GUI)
        assert text.count("env_export_text") >= 5

    @pytest.mark.parametrize("gone", [
        "FROM python:{py_ver}-slim",
        "version: '3.8'",
        "[build-system]",
        "channels:",
    ])
    def test_no_second_copy_of_the_text_remains(self, gone):
        assert gone not in _src(self.GUI)


# ── completion keeps up ────────────────────────────────────────────────────

class TestCompletion:

    @pytest.mark.parametrize("shell", ["bash", "zsh", "fish"])
    def test_every_command_is_completable(self, shell):
        from src.cli import completion_script, COMMANDS
        script = completion_script(shell)
        for name in COMMANDS:
            assert name in script, (shell, name)

    @pytest.mark.parametrize("shell", ["bash", "zsh", "fish"])
    def test_the_subcommands_and_formats_are_completable(self, shell):
        from src.cli import completion_script, CONFIG_SUB, EXPORT_FORMATS
        script = completion_script(shell)
        for name in CONFIG_SUB:
            assert name in script, (shell, name)
        for fmt in EXPORT_FORMATS:
            assert fmt in script, (shell, fmt)

    def test_an_unknown_shell_is_refused(self):
        from src.cli import completion_script
        with pytest.raises(ValueError):
            completion_script("csh")

    def test_the_export_formats_are_the_real_ones(self):
        from src.cli import EXPORT_FORMATS
        from src.core.env_export_text import FORMATS
        assert tuple(EXPORT_FORMATS) == tuple(FORMATS)


# ── the commands that only read ────────────────────────────────────────────

class TestReadOnlyCommands:

    def test_pythons_finds_the_interpreter_running_the_tests(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._cmd_pythons(argparse.Namespace(json=True))
        assert rc == 0
        rows = json.loads(out.getvalue())
        assert rows and {"version", "path"} <= set(rows[0])

    def test_tools_reports_every_managed_tool(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli._cmd_tools(argparse.Namespace(json=True, fast=True))
        rows = json.loads(out.getvalue())
        assert {r["tool"] for r in rows} == set(cli.MANAGED_TOOLS)
        for row in rows:
            assert set(row) == {"tool", "path", "version", "installed"}

    def test_cache_never_offers_to_clean_data(self):
        """B48's rule holds from the CLI too: the pipx application
        directory is not a cache."""
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli._cmd_cache(argparse.Namespace(json=True, clean=None,
                                              yes=False))
        rows = json.loads(out.getvalue())
        for row in rows:
            if row["kind"] == "data":
                assert row["cleaned_by"] == "none", row

    def test_show_reports_a_rule_and_the_catalogue(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._cmd_show(argparse.Namespace(package="pandas", json=True))
        assert rc == 0
        data = json.loads(out.getvalue())
        assert data["name"] == "pandas"
        assert data["catalog"], "pandas should be in the catalogue"
        assert data["rule"], "pandas has a conflict rule"

    def test_show_handles_a_package_it_has_never_heard_of(self):
        from src import cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cli._cmd_show(argparse.Namespace(
                package="zzzz-not-a-package", json=False))
        assert rc == 0
        assert "not in the VenvStudio catalogue" in out.getvalue()
