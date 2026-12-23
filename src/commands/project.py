"""`vs project`: what the Projects page does, from the terminal (B19).

Everything about a project -- its tool, its environment, which command
belongs to which tool -- is read from src/core/projects.py, the module the
page reads too.
"""

import datetime
import os
import subprocess
import sys
from pathlib import Path

from src.commands.common import _print_json
from src.core import projects

PROJECT_SUB = ("list", "scan", "info", "new", "sync", "run", "add",
               "update", "build", "forget")

_TABLES = {"sync": projects.SYNC_CMD, "run": projects.RUN_CMD,
           "add": projects.ADD_CMD, "update": projects.UPDATE_CMD,
           "build": projects.BUILD_CMD}


def _config():
    from src.core.config_manager import ConfigManager
    return ConfigManager()


def _entries(config) -> list:
    """The list the Projects page shows, without folders that are gone."""
    out = []
    for entry in config.get("recent_projects", []) or []:
        path = entry.get("path", "") if isinstance(entry, dict) else str(entry)
        if path and Path(path).is_dir():
            out.append(path)
    return out


def _remember(config, path, tool):
    """Put a project on the shared list, newest first, once."""
    path = str(Path(path).resolve())
    kept = [e for e in config.get("recent_projects", []) or []
            if (e.get("path", "") if isinstance(e, dict) else str(e)) != path]
    config.set("recent_projects", ([{
        "name": Path(path).name, "path": path, "tool": tool,
        "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}]
        + kept)[:100])


def _resolve(config, name):
    """A project by path, or by name from the list. None when neither."""
    target = Path(name or ".").expanduser()
    if target.is_dir() and any(
            (target / f).is_file() for f in ("pyproject.toml", "pixi.toml")):
        return str(target.resolve())
    if name:
        for path in _entries(config):
            if Path(path).name == name or \
                    projects.read_project_meta_name(path) == name:
                return path
    return None


def _tool_argv(command):
    """`command` with its first word turned into a real path, or None."""
    from src.core.tool_registry import find_tool
    exe = find_tool(command[0])
    return [exe] + list(command[1:]) if exe else None


def _call(argv, cwd) -> int:
    print("$ " + " ".join(f'"{a}"' if " " in a else a for a in argv))
    sys.stdout.flush()
    from src.utils.platform_utils import subprocess_args
    keep = subprocess_args()
    keep.pop("creationflags", None)
    env = dict(keep.pop("env", None) or os.environ)
    # An activated environment would be used instead of the project's own.
    env.pop("VIRTUAL_ENV", None)
    try:
        return subprocess.call(argv, cwd=cwd, env=env, **keep)
    except OSError as exc:
        print(f"Error: {exc}")
        return 127
    except KeyboardInterrupt:
        return 130


def _row(path) -> dict:
    meta = projects.read_project_meta(path)
    state, _why = projects.lock_state(path, meta.get("tool") or "")
    return {"name": meta.get("name") or Path(path).name,
            "tool": meta.get("tool") or "", "path": str(path),
            "python": meta.get("python") or "",
            "dependencies": meta.get("deps"),
            "env": meta.get("env_path") or "", "lock": state}


def _print_rows(rows):
    width = max(len(r["name"]) for r in rows) + 2
    print(f"{'NAME':<{width}}{'TOOL':<9}{'ENV':<6}{'LOCK':<9}PATH")
    for r in rows:
        print(f"{r['name']:<{width}}{r['tool'] or '-':<9}"
              f"{'yes' if r['env'] else 'no':<6}{r['lock']:<9}{r['path']}")


def _cmd_project(args) -> int:
    config = _config()
    action = args.project_command

    if action in ("list", "scan"):
        if action == "scan":
            roots = [str(Path(r).expanduser().resolve())
                     for r in (args.folders or ["."])]
            missing = [r for r in roots if not Path(r).is_dir()]
            if missing:
                print(f"Not a folder: {missing[0]}")
                return 1
            paths = projects.scan_for_projects(roots, depth=args.depth)
            if args.save:
                for path in reversed(paths):
                    _remember(config, path, projects.detect_tool(path))
        else:
            paths = _entries(config)
        rows = [_row(p) for p in paths]
        if args.json:
            return _print_json(rows)
        if not rows:
            print("No projects found." if action == "scan" else
                  "No projects yet. Find some with: vs project scan FOLDER "
                  "--save")
            return 0
        _print_rows(rows)
        return 0

    if action == "new":
        folder = Path(args.location).expanduser().resolve() / args.name
        if folder.exists() and any(folder.iterdir()):
            print(f"{folder} exists and is not empty.")
            return 1
        folder.parent.mkdir(parents=True, exist_ok=True)
        argv = _tool_argv(projects.new_project_command(
            args.tool, folder, args.name, args.layout or "", not args.no_git))
        if argv is None:
            print(f"{args.tool} is not installed. Try: vs tools install "
                  f"{args.tool}")
            return 1
        if args.tool in ("pdm", "pixi"):
            folder.mkdir(exist_ok=True)
        code = _call(argv, str(folder.parent))
        if code == 0:
            _remember(config, folder, args.tool)
            print(f"\nCreated {folder}\nNext: vs project sync {args.name}")
        return code

    path = _resolve(config, args.project)
    if path is None:
        print(f"No project at or called '{args.project or os.getcwd()}'.")
        return 1

    if action == "forget":
        config.set("recent_projects", [
            e for e in config.get("recent_projects", []) or []
            if (e.get("path", "") if isinstance(e, dict) else str(e)) != path])
        print(f"Off the list. Nothing was deleted: {path}")
        return 0

    meta = projects.read_project_meta(path)
    tool = meta.get("tool") or ""

    if action == "info":
        row = _row(path)
        if args.json:
            return _print_json(row)
        for key in ("name", "tool", "path", "python", "dependencies", "env"):
            print(f"{key:<14}{row[key] if row[key] not in ('', None) else '-'}")
        state, why = projects.lock_state(path, tool)
        print(f"{'lock':<14}{state}{'  ' + why if why else ''}")
        return 0

    table = _TABLES[action]
    if tool not in table:
        note = projects.BUILD_NOTES.get(tool) if action == "build" else ""
        print(note or (f"{tool} has no '{action}' command."
                       if tool else "This project names no tool "
                       "(uv, poetry, pdm, hatch or pixi)."))
        return 1
    argv = _tool_argv(table[tool])
    if argv is None:
        print(f"{tool} is not installed. Try: vs tools install {tool}")
        return 1
    extra = list(getattr(args, "args", []) or [])
    if extra and extra[0] == "--":
        extra = extra[1:]
    if action in ("run", "add") and not extra:
        print(f"Nothing to {action}. Example: vs project {action} "
              f"{Path(path).name} "
              + ("python main.py" if action == "run" else "requests"))
        return 2
    if action == "add":
        code = _preflight(path, meta, extra, args.force)
        if code:
            return code
    return _call(argv + extra, path)


def _preflight(path, meta, packages, force) -> int:
    """The Conflict Manager looks first, as it does before every install."""
    from types import SimpleNamespace

    from src.cli import _preflight_install
    env = meta.get("env_path")
    if not env:
        return 0
    return _preflight_install(
        SimpleNamespace(name=Path(path).name, path=Path(env),
                        env_type=meta.get("tool") or "venv",
                        python_version=meta.get("python") or ""),
        packages, force=force)
