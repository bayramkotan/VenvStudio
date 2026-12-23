"""`vs pythons`, `tools`, `cache`, `doctor` and `config`: this computer."""

import sys
from src.commands.common import (
    _env_python_version, _find_env, _interpreter_path, _json_text,
    _managers, _pip_manager_for, _print_json)
from src.utils.platform_utils import subprocess_args

# Split out of src/cli.py (B17), which imports and re-exports everything here:
# `from src.cli import ...` keeps working and there is one place to look.


def _cmd_pythons(args) -> int:
    """Every interpreter VenvStudio can find, newest first."""
    from src.utils.platform_utils import find_system_pythons
    found = find_system_pythons() or []
    if getattr(args, "json", False):
        return _print_json([{"version": v, "path": p} for v, p in found])
    if not found:
        print("No Python installations found.")
        return 1
    width = max(len(v) for v, _p in found) + 2
    for version, path in found:
        print(f"{version:<{width}}{path}")
    print()
    print(f"{len(found)} interpreter(s). Use one with: "
          f"vs create NAME --python PATH")
    return 0


# Named here rather than discovered, because the point of the table is to
# say what VenvStudio MANAGES -- a `conda` on PATH that VenvStudio did not
# install still belongs in the list, and a random executable called `uv`
# in a project directory does not.
MANAGED_TOOLS = ("uv", "poetry", "pdm", "hatch", "pixi", "micromamba",
                 "pipx", "conda", "mamba")


def _version_number(text: str) -> str:
    """"uv 0.11.32 (x86_64-unknown-linux-gnu)" -> "0.11.32".

    Every tool answers --version in its own shape: a bare number, a
    sentence ("Poetry (version 2.4.3)"), a number with the build triple
    after it. Printed as given, the longest of them ran over the column
    and into the PATH beside it. The first dotted number is the part
    anyone reads.
    """
    import re as _re
    first = (text or "").strip().splitlines()[0] if (text or "").strip() else ""
    found = _re.search(r"\d+\.\d+(?:\.\d+)?(?:[-.\w]*)?", first)
    return found.group(0) if found else first[:24]


def _where(tool: str) -> str:
    import shutil
    from src.commands.toolchain import _find
    try:
        return _find(tool) or shutil.which(tool) or ""
    except Exception:
        return shutil.which(tool) or ""


def _cmd_tools(args) -> int:
    """Which environment tools are installed, where, and what version."""
    if getattr(args, "tools_command", None):
        from src.commands import toolchain
        return getattr(toolchain, "tools_" + args.tools_command)(
            args.names, args.yes)
    import subprocess
    rows = []
    for tool in MANAGED_TOOLS:
        # B290: shutil.which alone said "not installed" for a tool that the
        # window finds and uses, whenever its directory was not on PATH.
        path = _where(tool)
        version = ""
        if path and not args.fast:
            try:
                res = subprocess.run(
                    [path, "--version"],
                    **subprocess_args(capture_output=True, text=True,
                                      timeout=8))
                raw_out = ((res.stdout or "").strip() or
                           (res.stderr or "").strip())
                version = _version_number(raw_out)
            except Exception:
                version = ""
        rows.append({"tool": tool, "path": path, "version": version,
                     "installed": bool(path)})
    if getattr(args, "json", False):
        return _print_json(rows)
    width = max(len(r["tool"]) for r in rows) + 2
    print(f"{'TOOL':<{width}}{'VERSION':<26}PATH")
    for r in rows:
        print(f"{r['tool']:<{width}}"
              f"{(r['version'] or '-'):<26}{r['path'] or '(not installed)'}")
    missing = [r["tool"] for r in rows if not r["installed"]]
    if missing:
        print()
        print("Not installed: " + ", ".join(missing))
    return 0


def _cmd_cache(args) -> int:
    """B48 from the terminal: what the toolchain left on this disk.

    The same module the Settings page uses, so the same rule holds here:
    a cache can be cleaned, and the rows marked data -- every application
    pipx installed, every environment poetry made -- are shown with their
    size and cannot be cleaned from here at all.
    """
    from src.core import tool_caches as tc
    rows = tc.find_caches()
    for row in rows:
        row["size"] = tc.dir_size(row["path"], 3.0)

    if getattr(args, "json", False):
        return _print_json([
            {"tool": r["tool"], "kind": r["kind"], "label": r["label"],
             "path": str(r["path"]), "size_bytes": r["size"],
             "cleaned_by": tc.clean_plan(r)[0]} for r in rows])

    if not rows:
        print("Nothing found on this machine.")
        return 0

    width = max(len(r["tool"]) for r in rows) + 2
    print(f"{'TOOL':<{width}}{'WHAT':<22}{'SIZE':>10}  PATH")
    for row in rows:
        kind, _detail = tc.clean_plan(row)
        what = row["kind"] if row["label"] in ("cache", "data") \
            else f"{row['kind']} / {row['label']}"
        print(f"{row['tool']:<{width}}{what:<22}"
              f"{tc.human(row['size']):>10}  {row['path']}")
    reclaimable = sum(r["size"] or 0 for r in rows if r["kind"] == tc.CACHE)
    total = sum(r["size"] or 0 for r in rows)
    print()
    print(f"{tc.human(total)} in all, {tc.human(reclaimable)} can be freed.")

    if not args.clean:
        if reclaimable:
            print("Clean it with: vs cache --clean")
        return 0

    targets = [r for r in rows if r["kind"] == tc.CACHE]
    if args.clean != "all":
        targets = [r for r in targets if r["tool"] == args.clean]
        if not targets:
            print(f"No cache for '{args.clean}'.")
            return 1
    if not args.yes and sys.stdin.isatty():
        reply = input(f"Clean {len(targets)} cache(s)? [y/N] ").strip().lower()
        if reply not in ("y", "yes", "e", "evet"):
            print("Aborted.")
            return 1
    freed, failed = 0, []
    for row in targets:
        ok, msg = tc.clean(row)
        if ok:
            freed += row["size"] or 0
        else:
            failed.append(f"{row['tool']}: {msg}")
    print(f"Freed {tc.human(freed)}.")
    for line in failed:
        print("  failed: " + line)
    return 1 if failed else 0


def _cmd_doctor(args) -> int:
    """Check an environment, or all of them, and say what is wrong.

    Every check prints OK or a line saying what to do about it; the exit
    code is non-zero if anything failed, so this is usable in CI. The
    checks are the ones that have actually broken for people: a missing
    interpreter after a folder was moved, a venv with no pip, and a
    package whose rule says it cannot work on this Python.
    """
    import os as _os
    _config, vm = _managers()
    if args.env:
        info = _find_env(vm, args.env)
        if not info:
            print(f"Error: environment '{args.env}' not found. Try: vs list")
            return 1
        targets = [info]
    else:
        targets = vm.list_venvs_fast(skip_calc=True)
    if not targets:
        print("No environments found.")
        return 0

    problems = 0
    for info in targets:
        print(f"{info.name}")
        exe = _interpreter_path(info)
        if exe and _os.path.exists(exe):
            print(f"  interpreter   OK  {exe}")
        else:
            problems += 1
            print("  interpreter   MISSING -- the environment was moved or "
                  "partly deleted.")
            print(f"                Recreate it: vs delete {info.name} -y && "
                  f"vs create {info.name}")
            continue

        py_ver = _env_python_version(info)
        print(f"  python        OK  {py_ver or 'unknown'}")

        pm = _pip_manager_for(info)
        try:
            pkgs = pm.list_packages() or []
            print(f"  packages      OK  {len(pkgs)} installed")
        except Exception as exc:
            problems += 1
            pkgs = []
            print(f"  packages      FAILED -- {exc}")

        names = [(p.get("name") if isinstance(p, dict)
                  else getattr(p, "name", "")) for p in pkgs]
        names = [n for n in names if n]
        if names:
            from src.core.conflict_resolver import check_static
            report = check_static(
                names, python_version=py_ver,
                env_type=getattr(info, "env_type", "venv") or "venv")
            if report.blocks:
                problems += 1
                print(f"  conflicts     {len(report.blocks)} package(s) "
                      f"cannot work here:")
                for finding in report.blocks:
                    print(f"                {finding['name']}: "
                          f"{finding['reasons'][0]}")
            elif report.warnings:
                print(f"  conflicts     {len(report.warnings)} warning(s) -- "
                      f"vs check {info.name}")
            else:
                print("  conflicts     OK  none")
        print()

    if problems:
        print(f"{problems} problem(s) found.")
        return 1
    print("No problems found.")
    return 0


def _cmd_config(args) -> int:
    """Read and write the same settings file the window uses."""
    from src.core.config_manager import ConfigManager
    config = ConfigManager()
    if args.config_command == "get":
        value = config.get(args.key)
        if value is None:
            print(f"(not set) {args.key}")
            return 1
        print(value if not isinstance(value, (dict, list))
              else _json_text(value))
        return 0
    if args.config_command == "set":
        # Numbers and booleans typed on a command line arrive as strings,
        # and a config file full of "true" is a config file that silently
        # does nothing. They are converted here, where the mistake is
        # visible, rather than in whatever reads the value later.
        raw = args.value
        value = raw
        if raw.lower() in ("true", "false"):
            value = raw.lower() == "true"
        else:
            try:
                value = int(raw)
            except ValueError:
                try:
                    value = float(raw)
                except ValueError:
                    value = raw
        config.set(args.key, value)
        print(f"{args.key} = {value!r}")
        return 0

    data = getattr(config, "_settings", None)
    if not isinstance(data, dict):
        print("Could not read the configuration.")
        return 1
    if getattr(args, "json", False):
        return _print_json(data)
    width = max((len(k) for k in data), default=10) + 2
    for key in sorted(data):
        value = data[key]
        if isinstance(value, (dict, list)):
            value = f"<{type(value).__name__}, {len(value)} item(s)>"
        print(f"{key:<{width}}{value}")
    print()
    print(f"{len(data)} setting(s) in {config.config_file_path}")
    return 0
