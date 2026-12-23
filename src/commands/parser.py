"""The `vs` command line: every command, argument and help text."""

import argparse
from src.commands.common import (
    _ACTIVATE)
from src.core.tool_install import INSTALLABLE
from src.commands.completion import COMPLETION_SHELLS, EXPORT_FORMATS

# Split out of src/cli.py (B17), which imports and re-exports everything here:
# `from src.cli import ...` keeps working and there is one place to look.


def build_parser(commands: dict) -> argparse.ArgumentParser:
    """Every command, its arguments and its help.

    `commands` maps the function names to the functions. They are looked up
    there rather than imported so that this file is only the shape of the
    command line and never decides which code runs.
    """
    _cmd_activate = commands["_cmd_activate"]
    _cmd_cache = commands["_cmd_cache"]
    _cmd_catalog = commands["_cmd_catalog"]
    _cmd_check = commands["_cmd_check"]
    _cmd_clone = commands["_cmd_clone"]
    _cmd_completion = commands["_cmd_completion"]
    _cmd_config = commands["_cmd_config"]
    _cmd_create = commands["_cmd_create"]
    _cmd_delete = commands["_cmd_delete"]
    _cmd_doctor = commands["_cmd_doctor"]
    _cmd_export = commands["_cmd_export"]
    _cmd_freeze = commands["_cmd_freeze"]
    _cmd_gui = commands["_cmd_gui"]
    _cmd_import = commands["_cmd_import"]
    _cmd_info = commands["_cmd_info"]
    _cmd_install = commands["_cmd_install"]
    _cmd_launch = commands["_cmd_launch"]
    _cmd_learn = commands["_cmd_learn"]
    _cmd_list = commands["_cmd_list"]
    _cmd_outdated = commands["_cmd_outdated"]
    _cmd_packages = commands["_cmd_packages"]
    _cmd_path = commands["_cmd_path"]
    _cmd_preset = commands["_cmd_preset"]
    _cmd_python = commands["_cmd_python"]
    _cmd_project = commands["_cmd_project"]
    _cmd_pythons = commands["_cmd_pythons"]
    _cmd_rename = commands["_cmd_rename"]
    _cmd_run = commands["_cmd_run"]
    _cmd_search = commands["_cmd_search"]
    _cmd_show = commands["_cmd_show"]
    _cmd_tools = commands["_cmd_tools"]
    _cmd_uninstall = commands["_cmd_uninstall"]
    _cmd_update = commands["_cmd_update"]
    _cmd_upgrade = commands["_cmd_upgrade"]
    _cmd_version = commands["_cmd_version"]

    from src.utils.constants import APP_VERSION
    parser = argparse.ArgumentParser(
        prog="vs",
        description="VenvStudio CLI — manage Python environments without the GUI.",
        epilog=(
            "ENVIRONMENTS\n"
            "  vs                                Launch the GUI\n"
            "  vs list                           List all environments\n"
            "  vs info ENV                       One environment in detail\n"
            "  vs create NAME                    Create a plain venv\n"
            "  vs create NAME -t uv              uv, poetry, conda, hatch,\n"
            "                                     pdm or pixi\n"
            "  vs create NAME --python PATH      Use a specific interpreter\n"
            "  vs clone SRC DST                  Copy an environment\n"
            "  vs rename OLD NEW [--full]        Rename it\n"
            "  vs delete NAME [-y]               Delete it\n"
            "  vs doctor [ENV]                   Check for problems\n"
            "\n"
            "PACKAGES\n"
            "  vs packages ENV                   What is installed\n"
            "  vs install ENV PKG [PKG ...]      Install (conflict-checked)\n"
            "  vs uninstall ENV PKG [PKG ...]    Uninstall (dependents checked)\n"
            "  vs upgrade ENV [PKG ...] [--all]  Upgrade\n"
            "  vs outdated ENV                   What has a newer release\n"
            "  vs check ENV [PKG ...]            Conflict check, installs nothing\n"
            "  vs preset list                    List all presets\n"
            "  vs preset install NAME ENV        Install a preset into ENV\n"
            "  vs preset remove NAME ENV         Remove a preset from ENV\n"
            "\n"
            "WORKING IN AN ENVIRONMENT\n"
            "  vs run ENV CMD [ARGS ...]         Run a command inside it\n"
            "                                     vs run ml jupyter lab\n"
            "  vs launch [ENV] [APP]             Start a launcher application\n"
            "                                     vs launch --list\n"
            "                                     vs launch ml jupyterlab\n"
            "  vs activate ENV [-s SHELL]        Print the activation line\n"
            "                                     eval \"$(vs activate ml)\"\n"
            "  vs python ENV                     Print the interpreter path\n"
            "  vs path ENV                       Print the directory\n"
            "\n"
            "MOVING AN ENVIRONMENT SOMEWHERE ELSE\n"
            "  vs freeze ENV [-o FILE]           pip freeze\n"
            "  vs import ENV FILE                Install a requirements file\n"
            "  vs export ENV -f FORMAT [-o PATH] requirements, dockerfile,\n"
            "                                     compose, pyproject, conda, json\n"
            "\n"
            "FINDING THINGS\n"
            "  vs search QUERY                   Search the 535-package catalogue\n"
            "  vs catalog [--categories]         Browse it\n"
            "  vs show PKG                       Catalogue entry, conflict rule,\n"
            "                                     and where it is installed\n"
            "\n"
            "PROJECTS (uv, poetry, pdm, hatch, pixi)\n"
            "  vs project new NAME -t TOOL       Start one\n"
            "  vs project list|scan|info         Find them, look at one\n"
            "  vs project sync|update|build P    With the project's own tool\n"
            "  vs project add P PKG              Declares it and installs it\n"
            "  vs project run P CMD              Inside its environment\n"
            "\n"
            "LEARNING\n"
            "  vs learn                          The subjects\n"
            "  vs learn WORDS                    Find a page and read it\n"
            "  vs learn TITLE --code             Only its example\n"
            "\n"
            "THIS MACHINE\n"
            "  vs pythons                        Interpreters found\n"
            "  vs tools                          uv, poetry, pdm, hatch, pixi,\n"
            "                                     micromamba, pipx, conda\n"
            "  vs tools install|remove TOOL      Per-user, no password\n"
            "  vs cache [--clean [TOOL]]         Toolchain disk usage\n"
            "  vs config list|get KEY|set K V    Settings\n"
            "  vs update [--check]               Update VenvStudio itself\n"
            "  vs version / vs gui\n"
            "\n"
            "  --json                            On info, outdated, check, search,\n"
            "                                     catalog, show, pythons, tools,\n"
            "                                     cache and config\n"
            "  Exit codes: 0 done, 1 failed, 2 bad arguments,\n"
            "              3 refused by the conflict check\n"
            "\n"
            "  vs --verbose install ENV PKG      Show every command on the console\n"
            "  vs --quiet update                 Console silent; the log file still\n"
            "                                     records everything\n"
            "  (--verbose/--quiet go BEFORE the command, not after it)\n"
            "\n"
            "  vs completion bash > ~/.local/share/bash-completion/completions/vs\n"
            "  vs completion zsh  > ~/.zfunc/_vs\n"
            "  vs completion fish > ~/.config/fish/completions/vs.fish\n"
            "\n"
            "Every subcommand also works as --<command>, e.g.\n"
            "  vs --create NAME  is the same as  vs create NAME"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-V", "--version", action="version",
        version=f"VenvStudio v{APP_VERSION}",
    )

    # F135. Console logging was all-or-nothing and decided for you: on when
    # stdout is a terminal, off otherwise, with VENVSTUDIO_QUIET=1 as the
    # only escape -- an environment variable, which is a poor thing to have
    # to remember for one command. These are the two flags every CLI has.
    #
    # They are mutually exclusive, and argparse says so rather than silently
    # picking one. Both are read before the logger is configured, which is
    # why they live on the top-level parser and not on each subcommand.
    # No -v short form: `vs -v` has printed the version since the beginning
    # (_FLAG_ALIASES folds it to -V), and quietly turning a version flag into
    # a logging flag is the kind of change that breaks somebody's script.
    _noise = parser.add_mutually_exclusive_group()
    _noise.add_argument(
        "--verbose", action="store_true",
        help="Show every command and event on the console, TTY or not",
    )
    _noise.add_argument(
        "-q", "--quiet", action="store_true",
        help="Console output off; the log file still records everything",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="List all environments")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_list)

    p = sub.add_parser("create", help="Create a new environment")
    p.add_argument("name")
    p.add_argument("-t", "--type", choices=["venv", "uv", "poetry", "conda", "hatch", "pdm", "pixi"], default="venv",
                    help="Environment type (default: venv). pipx not supported here.")
    p.add_argument("--python", help="Path to the Python interpreter to use")
    p.add_argument("--no-pip", action="store_true", help="Create without pip (venv type only)")
    p.add_argument("--system-site-packages", action="store_true", help="venv type only")
    p.set_defaults(func=_cmd_create)

    p = sub.add_parser("delete", help="Delete an environment")
    p.add_argument("name")
    p.add_argument("-y", "--yes", action="store_true", help="Do not ask for confirmation")
    p.set_defaults(func=_cmd_delete)

    p = sub.add_parser("packages", help="List packages in an environment")
    p.add_argument("env")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_packages)

    p = sub.add_parser("install", help="Install packages into an environment")
    p.add_argument("env")
    p.add_argument("packages", nargs="+")
    p.add_argument("-f", "--force", action="store_true",
                   help="Install even if the conflict check refuses")
    p.set_defaults(func=_cmd_install)

    p = sub.add_parser("uninstall", help="Uninstall packages from an environment")
    p.add_argument("env")
    p.add_argument("packages", nargs="+")
    p.add_argument("-y", "--yes", action="store_true",
                   help="Do not ask when other packages need these")
    p.add_argument("-f", "--force", action="store_true",
                   help="Same as -y")
    p.set_defaults(func=_cmd_uninstall)

    p = sub.add_parser("preset", help="List, install, or remove a preset (works with any env type)")
    preset_sub = p.add_subparsers(dest="preset_command", required=True)
    preset_sub.add_parser("list", help="List all available presets")
    pp = preset_sub.add_parser("install", help="Install a preset's packages into an environment")
    pp.add_argument("preset", help="Preset name or slug, e.g. data-science-starter")
    pp.add_argument("env")
    pp.add_argument("-f", "--force", action="store_true",
                    help="Install even if the conflict check refuses")
    pp = preset_sub.add_parser("remove", help="Uninstall a preset's packages from an environment")
    pp.add_argument("preset", help="Preset name or slug, e.g. data-science-starter")
    pp.add_argument("env")
    pp.add_argument("-y", "--yes", action="store_true",
                    help="Do not ask when other packages need these")
    p.set_defaults(func=_cmd_preset)


    # ── B19: the rest of the application, from the terminal ─────────────
    # Grouped the way the help lists them: environments, then packages,
    # then the machine. Every one of these had a window equivalent and no
    # command.

    p = sub.add_parser("info", help="Show one environment in detail")
    p.add_argument("env")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_info)

    p = sub.add_parser("clone", help="Copy an environment under a new name")
    p.add_argument("source")
    p.add_argument("target")
    p.set_defaults(func=_cmd_clone)

    p = sub.add_parser("rename", help="Rename an environment")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--full", action="store_true",
                   help="Reinstall every package instead of renaming the "
                        "folder (slower, fixes absolute paths)")
    p.set_defaults(func=_cmd_rename)

    p = sub.add_parser("path", help="Print an environment's directory")
    p.add_argument("env")
    p.set_defaults(func=_cmd_path)

    p = sub.add_parser("python", help="Print an environment's interpreter path")
    p.add_argument("env")
    p.set_defaults(func=_cmd_python)

    p = sub.add_parser("activate",
                       help="Print the activation command for your shell")
    p.add_argument("env")
    p.add_argument("-s", "--shell", choices=sorted(_ACTIVATE),
                   help="Which shell to print for (default: the one you are in)")
    p.set_defaults(func=_cmd_activate)

    p = sub.add_parser("run",
                       help="Run a command inside an environment")
    p.add_argument("env")
    p.add_argument("cmd", nargs=argparse.REMAINDER,
                   help="The command and its arguments")
    p.set_defaults(func=_cmd_run)

    p = sub.add_parser(
        "launch",
        help="Start a launcher application in an environment",
        description=(
            "Start a launcher application in an environment.\n"
            "\n"
            "The same applications the Launcher tab offers, from a terminal:\n"
            "\n"
            "  vs launch --list              what is on offer\n"
            "  vs launch ml jupyterlab       start JupyterLab in the env 'ml'\n"
            "  vs launch ml jupyter          ambiguous -- it lists the matches\n"
            "  vs launch ml orange3 --yes    do not ask about the Python floor\n"
            "\n"
            "The name is matched case-insensitively, by prefix, and against\n"
            "the package an application installs, so 'vs launch ml notebook'\n"
            "finds Jupyter Notebook. The working directory is resolved the\n"
            "same way the Launch button resolves it."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("env", nargs="?", default="",
                   help="The environment to start it in")
    p.add_argument("app", nargs="?", default="",
                   help="Application name, or the package it installs")
    p.add_argument("-l", "--list", action="store_true",
                   help="List the applications instead of starting one")
    p.add_argument("-y", "--yes", action="store_true",
                   help="Do not ask when the Python version is below the floor")
    p.add_argument("--json", action="store_true",
                   help="Print the applications as JSON (with --list)")
    p.set_defaults(func=_cmd_launch)

    p = sub.add_parser("upgrade", help="Upgrade packages in an environment")
    p.add_argument("env")
    p.add_argument("packages", nargs="*")
    p.add_argument("-a", "--all", action="store_true",
                   help="Upgrade everything that is outdated")
    p.add_argument("-f", "--force", action="store_true",
                   help="Upgrade even if the conflict check refuses")
    p.set_defaults(func=_cmd_upgrade)

    p = sub.add_parser("outdated", help="List packages with a newer release")
    p.add_argument("env")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_outdated)

    p = sub.add_parser("freeze", help="Print pip freeze for an environment")
    p.add_argument("env")
    p.add_argument("-o", "--output", help="Write to this file instead of stdout")
    p.set_defaults(func=_cmd_freeze)

    p = sub.add_parser("export",
                       help="Export an environment (requirements, Dockerfile, "
                            "compose, pyproject, conda, json)")
    p.add_argument("env")
    p.add_argument("-f", "--format", choices=list(EXPORT_FORMATS),
                   default="requirements")
    p.add_argument("-o", "--output",
                   help="File or directory to write to (default: stdout)")
    p.set_defaults(func=_cmd_export)

    p = sub.add_parser("import",
                       help="Install everything in a requirements file")
    p.add_argument("env")
    p.add_argument("file")
    p.add_argument("-f", "--force", action="store_true",
                   help="Install even if the conflict check refuses")
    p.set_defaults(func=_cmd_import)

    p = sub.add_parser("check",
                       help="Run the Conflict Manager without installing")
    p.add_argument("env")
    p.add_argument("packages", nargs="*",
                   help="Packages to check (default: what is installed)")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_check)

    p = sub.add_parser("search", help="Search the package catalogue")
    p.add_argument("query")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_search)

    p = sub.add_parser("catalog", help="Browse the package catalogue")
    p.add_argument("-c", "--category", help="Show one category")
    p.add_argument("--categories", action="store_true",
                   help="List the categories and how many packages each has")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_catalog)

    p = sub.add_parser("show",
                       help="What is known about one package: catalogue entry, "
                            "conflict rule, where it is installed")
    p.add_argument("package")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_show)

    p = sub.add_parser("pythons", help="List the Python interpreters found")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_pythons)

    p = sub.add_parser("tools",
                       help="Which environment tools are installed (uv, poetry, "
                            "pdm, hatch, pixi, micromamba, pipx, conda)")
    p.add_argument("--fast", action="store_true",
                   help="Skip the version lookups")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_tools)

    tools_sub = p.add_subparsers(dest="tools_command")
    for _verb, _help in (("install", "Install tools for this user"),
                         ("remove", "Remove tools the way they came")):
        tp = tools_sub.add_parser(_verb, help=_help)
        tp.add_argument("names", nargs="+", metavar="TOOL",
                        choices=INSTALLABLE,
                        help=", ".join(INSTALLABLE))
        tp.add_argument("-y", "--yes", action="store_true",
                        help="Do not ask for confirmation")

    p = sub.add_parser("cache",
                       help="What the toolchain left on this disk, and clean it")
    p.add_argument("--clean", nargs="?", const="all", metavar="TOOL",
                   help="Clean every cache, or one tool's cache")
    p.add_argument("-y", "--yes", action="store_true",
                   help="Do not ask for confirmation")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_cache)

    p = sub.add_parser("doctor",
                       help="Check environments and report what is wrong")
    p.add_argument("env", nargs="?", help="One environment (default: all)")
    p.set_defaults(func=_cmd_doctor)

    p = sub.add_parser("config", help="Read and write VenvStudio settings")
    config_sub = p.add_subparsers(dest="config_command")
    # --json on the subparsers as well as the parent: argparse hands every
    # argument after the subcommand name to the SUBparser, so with it only
    # on `config` the usable spelling was `vs config --json list` -- flag
    # before the verb, which nobody types.
    # default=SUPPRESS matters: a subparser flag with an ordinary default
    # OVERWRITES whatever the parent parsed, so with plain store_true here
    # `vs config --json list` came back as a plain table -- the flag was
    # accepted and then silently undone. SUPPRESS leaves the attribute
    # alone unless the flag is actually given, so both spellings work.
    _cl = config_sub.add_parser("list", help="Show every setting")
    _cl.add_argument("--json", action="store_true",
                     default=argparse.SUPPRESS,
                     help="Machine-readable output")
    cp = config_sub.add_parser("get", help="Print one setting")
    cp.add_argument("key")
    cp.add_argument("--json", action="store_true",
                    default=argparse.SUPPRESS,
                    help="Machine-readable output")
    cp = config_sub.add_parser("set", help="Change one setting")
    cp.add_argument("key")
    cp.add_argument("value")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_config, config_command=None)

    p = sub.add_parser("gui", help="Start the graphical interface")
    p.add_argument("--wait", action="store_true",
                   help="Stay in the foreground until the window closes")
    p.set_defaults(func=_cmd_gui)

    p = sub.add_parser("update", help="Check for a newer VenvStudio and install it")
    p.add_argument("-c", "--check", action="store_true",
                   help="Only report what is available; change nothing")
    p.add_argument("-y", "--yes", action="store_true",
                   help="Do not ask for confirmation")
    p.set_defaults(func=_cmd_update)

    sub.add_parser("version", help="Show VenvStudio version").set_defaults(func=_cmd_version)

    p = sub.add_parser("learn",
                       help="Read the Learn pages in the terminal")
    p.add_argument("topic", nargs="*",
                   help="A subject, a page title, or words to look for")
    p.add_argument("--lang", default="",
                   help="Language code (default: the one in Settings)")
    p.add_argument("--code", action="store_true",
                   help="Print only the example, to pipe or save")
    p.add_argument("--json", action="store_true", help="Machine-readable output")
    p.set_defaults(func=_cmd_learn)

    p = sub.add_parser("project",
                       help="uv, poetry, pdm, hatch and pixi projects")
    project_sub = p.add_subparsers(dest="project_command", required=True)
    pp = project_sub.add_parser("list", help="Projects VenvStudio knows")
    pp.add_argument("--json", action="store_true")
    pp = project_sub.add_parser("scan", help="Look for projects in folders")
    pp.add_argument("folders", nargs="*", help="Default: this folder")
    pp.add_argument("--depth", type=int, default=3)
    pp.add_argument("--save", action="store_true",
                    help="Add what is found to the list")
    pp.add_argument("--json", action="store_true")
    pp = project_sub.add_parser("info", help="One project in detail")
    pp.add_argument("project", nargs="?", default="",
                    help="A name from the list or a folder (default: here)")
    pp.add_argument("--json", action="store_true")
    pp = project_sub.add_parser("new", help="Start a project")
    pp.add_argument("name")
    pp.add_argument("-t", "--tool", default="uv",
                    choices=["uv", "poetry", "pdm", "hatch", "pixi"])
    pp.add_argument("-C", "--location", default=".",
                    help="Folder to create it in (default: here)")
    pp.add_argument("--layout", default="",
                    help="uv: app, lib; poetry: src, flat; hatch: cli; "
                         "pdm: a build backend; pixi: pyproject, pixi")
    pp.add_argument("--no-git", action="store_true")
    for _verb, _help in (
            ("sync", "Install what the project declares"),
            ("update", "Upgrade within the declared ranges"),
            ("build", "Build a wheel and an sdist"),
            ("forget", "Take it off the list; the folder stays")):
        pp = project_sub.add_parser(_verb, help=_help)
        pp.add_argument("project", nargs="?", default="")
    pp = project_sub.add_parser("run", help="Run a command inside it")
    pp.add_argument("project")
    pp.add_argument("args", nargs=argparse.REMAINDER, metavar="CMD")
    pp = project_sub.add_parser("add", help="Add dependencies")
    pp.add_argument("project")
    pp.add_argument("args", nargs="+", metavar="PKG")
    pp.add_argument("-f", "--force", action="store_true",
                    help="Add even if the conflict check refuses")
    p.set_defaults(func=_cmd_project)

    # F54: shell completion. The command tree and the global flags only --
    # see completion_script for why environment names are left out.
    p = sub.add_parser("completion",
                       help="Print a shell completion script (bash/zsh/fish)")
    p.add_argument("shell", choices=list(COMPLETION_SHELLS))
    p.set_defaults(func=_cmd_completion)
    return parser
