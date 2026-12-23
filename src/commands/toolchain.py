"""`vs tools install|remove`: put an environment tool on this machine (B19)."""

import os
import subprocess
import sys

from src.core import tool_install


def _find(tool):
    from src.core.tool_registry import find_tool
    if tool == "micromamba":
        from src.core.micromamba_installer import get_micromamba_exe
        found = get_micromamba_exe()
        return str(found) if found else ""
    return find_tool(tool) or ""


def _forget(tool):
    """The registry caches both answers, found and not found."""
    try:
        from src.core.tool_registry import ToolRegistry
        ToolRegistry().remove(tool)
    except Exception:
        pass


def _run_shown(argv) -> int:
    """Print the command, then run it with its own output on screen."""
    print("$ " + " ".join(f'"{a}"' if " " in a else a for a in argv))
    sys.stdout.flush()
    from src.utils.platform_utils import subprocess_args
    keep = subprocess_args()
    # A console window is exactly what is wanted here: this one.
    keep.pop("creationflags", None)
    try:
        return subprocess.call(argv, **keep)
    except OSError as exc:
        print(f"could not start: {exc}")
        return 127


def _confirm(question, yes) -> bool:
    if yes or not sys.stdin.isatty():
        return True
    return input(f"{question} [y/N] ").strip().lower() in (
        "y", "yes", "e", "evet")


def tools_install(names, yes=False) -> int:
    """Install each tool for this user, best method first."""
    failed = []
    for tool in names:
        at = _find(tool)
        if at:
            print(f"{tool} is already installed: {at}")
            continue
        if tool == "micromamba":
            if not _confirm("Download micromamba from conda-forge?", yes):
                print("Aborted.")
                return 1
            try:
                from src.core.micromamba_installer import download_micromamba
                print(f"micromamba: {download_micromamba()}")
            except Exception as exc:
                print(f"micromamba: {exc}")
                failed.append(tool)
            continue
        plans = tool_install.install_plan(tool, find=_find)
        if not _confirm(f"Install {tool} with: {' '.join(plans[0])} ?", yes):
            print("Aborted.")
            return 1
        for argv in plans:
            if _run_shown(argv) == 0:
                break
        _forget(tool)
        at = _find(tool)
        if at:
            print(f"{tool} installed: {at}")
        else:
            # An exit code of 0 is not the question. pip has answered
            # "already satisfied" for a package whose launcher was gone.
            print(f"{tool}: no executable was found afterwards. A directory "
                  f"may be missing from PATH; open a new terminal and run "
                  f"'vs tools'.")
            failed.append(tool)
    return 1 if failed else 0


def tools_remove(names, yes=False) -> int:
    """Remove each tool the way it was installed."""
    failed = []
    for tool in names:
        exe = _find(tool)
        kind, detail = tool_install.remove_plan(tool, exe, find=_find)
        if kind == "refuse":
            print(detail)
            failed.append(tool)
            continue
        shown = detail if kind == "delete" else " ".join(detail)
        if not _confirm(f"Remove {tool} ({shown})?", yes):
            print("Aborted.")
            return 1
        if kind == "delete":
            try:
                os.remove(detail)
                print(f"deleted {detail}")
            except OSError as exc:
                print(f"{tool}: {exc}")
                failed.append(tool)
                continue
        elif _run_shown(detail) != 0:
            failed.append(tool)
            continue
        _forget(tool)
        left = _find(tool)
        if left:
            print(f"another copy of {tool} is still here: {left}")
        else:
            print(f"{tool} removed. Environments it made are left alone.")
    return 1 if failed else 0
