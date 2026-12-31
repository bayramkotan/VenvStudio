"""The static data tables, read from JSON instead of from Python source.

B275. Three tables used to be Python literals: CONFLICT_RULES and
PACKAGE_CATALOG in constants.py (1,938 and 736 lines of it) and the
launcher's 45-application table inside _create_launcher_tab() in
src/gui/launcher_ui.py, 767 lines in the body of a GUI method.

That last one is why `vs launch` could not exist. A command-line tool
cannot import the body of a method that builds Qt widgets, so the CLI had
no way to learn that JupyterLab starts with `-m jupyter lab`. The only
ways out were to copy the table into the CLI or to move it somewhere both
can read, and copying it is the mistake this project has now made four
times -- B235 was one conflict rule written twice, B273 a translated word
used as an identifier, B274 a version gate that disagreed with itself,
and v1.6.132 was six export formats written once in the window and once
in the CLI. A fifth copy was not going to end differently.

So the data moved here, and these files are the one place it lives.

WHY JSON AND NOT TOML. TOML reads better by hand and keeps comments, but
Python 3.10 has no TOML parser in its standard library -- tomllib arrived
in 3.11 -- and pyproject declares requires-python = ">=3.10". Reading TOML
would mean adding tomli to a dependency list that currently has two
entries, on a program whose whole job is to work against whatever Python
is already on the machine. json is in every version's standard library
and serde_json reads the same bytes on the Rust side. The notes carry no
quotes and no newlines (measured: 0 of 218), so nothing needs escaping.

WHERE THEY LIVE. Next to this module, inside src/utils/, because
pyproject already carries `"src.utils" = ["*.json"]` under package-data
and MANIFEST.in already has `recursive-include src *.py *.json`. B132 was
exactly this: assets were listed under package-data at a path that sat
inside no package, setuptools copied nothing, and every wheel shipped
without them. Data the program cannot run without does not go anywhere
that needs a packaging change to be found.

COMMENTS. The comments that were in those literals are fields here, not
lost: _section groups the rules the way the Python file's box-drawing
headers did, and _history holds the paragraphs explaining why a rule
reads the way it does -- the B235 duplicate, the Orange ceiling set
against a broken dependency and removed when upstream fixed it. Keys
beginning with an underscore are for whoever edits the file; the loader
strips them, so the program never sees them.

No Qt here, and none in the JSON either: src/utils and src/core have to
import on a machine with no PySide6, because that is how CI runs the
tests.
"""

import json
import os

DATA_DIR = os.path.dirname(os.path.abspath(__file__))

CONFLICT_RULES_FILE = "conflict_rules.json"
PACKAGE_CATALOG_FILE = "package_catalog.json"
CATALOG_I18N_FILE = "catalog_i18n.json"
UI_TEXT_I18N_FILE = "ui_text_i18n.json"
LEARN_TABLES_I18N_FILE = "learn_tables_i18n.json"
APPLICATIONS_FILE = "applications.json"

#: Every field a conflict rule may carry. The auditor rejects any other,
#: which is how a typo like "max_pyhton" is caught instead of silently
#: doing nothing -- an unknown field is not read, so the rule simply has
#: no ceiling and nothing says so.
RULE_FIELDS = (
    "category", "alternative", "max_python", "min_python",
    "latest_python", "blocked_envs", "note", "severity",
)

#: Fields an application may carry. Same reasoning.
APP_FIELDS = (
    "name", "icon", "icon_key", "desc", "note",
    "env_types", "package", "install_packages",
    "conda_packages", "conda_channels",
    "min_python", "max_python",
    "command", "workdir", "needs_console", "script_launcher",
    "pick_logdir", "open_browser", "browser_delay",
    "system_app", "system_commands", "system_search_paths",
    "system_exe_glob", "download_url", "install_note",
)

_CACHE = {}


class DataFileError(RuntimeError):
    """A data file is missing or will not parse.

    Raised rather than returning an empty table. An empty CONFLICT_RULES
    is not a program with no conflicts to report -- it is a program whose
    safety layer silently does nothing, and that is the one failure this
    project has spent several versions removing.
    """


def path_for(name):
    """The absolute path of a data file."""
    return os.path.join(DATA_DIR, name)


def _read(name):
    """Parse one data file, once per process."""
    if name in _CACHE:
        return _CACHE[name]
    path = path_for(name)
    try:
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
    except FileNotFoundError:
        raise DataFileError(
            "%s is missing. It ships inside the package; a copy installed "
            "without it is incomplete, so reinstall venvstudio." % path)
    except ValueError as exc:
        raise DataFileError("%s will not parse: %s" % (path, exc))
    if not isinstance(payload, dict):
        raise DataFileError("%s should hold an object, not %s"
                            % (path, type(payload).__name__))
    _CACHE[name] = payload
    return payload


def _strip(entry, fields):
    """One record with its editor-only keys removed."""
    return {k: v for k, v in entry.items() if k in fields}


def load_conflict_rules():
    """(rules, aliases) in the shape CONFLICT_RULES has always had."""
    payload = _read(CONFLICT_RULES_FILE)
    rules = payload.get("rules")
    aliases = payload.get("aliases")
    if not isinstance(rules, dict) or not rules:
        raise DataFileError("%s has no rules" % path_for(CONFLICT_RULES_FILE))
    if not isinstance(aliases, dict):
        raise DataFileError("%s has no aliases object"
                            % path_for(CONFLICT_RULES_FILE))
    return ({k: _strip(v, RULE_FIELDS) for k, v in rules.items()},
            dict(aliases))


def load_catalog_translations():
    """{language: {English description: description}}."""
    return _read(CATALOG_I18N_FILE)


def load_ui_text_translations():
    """{English sentence: {language: sentence}} for text written in place."""
    return _read(UI_TEXT_I18N_FILE)


def load_learn_table_translations():
    """{language: {English table cell: cell}}."""
    return _read(LEARN_TABLES_I18N_FILE)


def load_package_catalog():
    """{category: {"icon": str, "packages": [{"name", "desc"}]}}."""
    payload = _read(PACKAGE_CATALOG_FILE)
    cats = payload.get("categories")
    if not isinstance(cats, dict) or not cats:
        raise DataFileError("%s has no categories"
                            % path_for(PACKAGE_CATALOG_FILE))
    return cats


def load_applications():
    """The launcher's application table, as a list of plain dicts.

    A fresh list of fresh dicts on every call: the launcher writes
    ``card._app_def`` and the run path reads it back, and handing out the
    cached objects would let one window's edit reach the next one.
    """
    payload = _read(APPLICATIONS_FILE)
    apps = payload.get("applications")
    if not isinstance(apps, list) or not apps:
        raise DataFileError("%s has no applications"
                            % path_for(APPLICATIONS_FILE))
    return [_strip(a, APP_FIELDS) for a in apps]


def raw(name):
    """A data file exactly as written, underscore keys included.

    For the auditor and the tests, which check the editor-only fields
    the loaders strip.
    """
    return _read(name)


def forget():
    """Drop the parsed copies. For tests that write a data file."""
    _CACHE.clear()
