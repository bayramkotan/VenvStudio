"""Installing and removing the environment tools: which command, and why.

`vs tools install` and `vs tools remove` run these plans. The decisions are
here, apart from the running, so that they can be tested without touching a
machine and shown to the user before anything happens.

Per-user only, like the Toolchain page (N64): nothing here asks for a
password, and a tool that lives in a system directory belongs to whoever put
it there.
"""

import os
import sys
from pathlib import Path

from src.utils.platform_utils import host_python

# What pip and pipx call each one. pixi and micromamba are not Python
# packages; "pixi" on PyPI is an unrelated project, which is why asking pip
# for it installed the wrong program for a while.
PIP_NAMES = {"uv": "uv", "poetry": "poetry", "pdm": "pdm", "hatch": "hatch",
             "pipx": "pipx"}
INSTALLABLE = tuple(PIP_NAMES) + ("pixi", "micromamba")

_PIXI = {
    "win32": ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
              "-Command", "iwr -useb https://pixi.sh/install.ps1 | iex"],
    "posix": ["sh", "-c", "curl -fsSL https://pixi.sh/install.sh | sh"],
}


def externally_managed() -> bool:
    """PEP 668: pip refuses here without --break-system-packages."""
    import sysconfig
    lib = sysconfig.get_path("stdlib")
    return bool(lib) and (Path(lib) / "EXTERNALLY-MANAGED").exists()


def in_virtualenv() -> bool:
    return sys.prefix != getattr(sys, "base_prefix", sys.prefix)


def install_plan(tool: str, find=None, python: str = "",
                 platform: str = "") -> list:
    """Commands to try, best first. The first that works is enough.

    pipx before pip: these are applications, and pip would put their
    dependencies among everything else the user has.
    """
    platform = platform or sys.platform
    if find is None:
        from src.core.tool_registry import find_tool as find
    if tool == "pixi":
        return [_PIXI["win32" if platform == "win32" else "posix"]]
    if tool not in PIP_NAMES:
        return []
    package = PIP_NAMES[tool]
    plans = []
    if tool != "pipx":
        pipx, uv = find("pipx"), find("uv")
        if pipx:
            plans.append([pipx, "install", package])
        if uv and tool != "uv":
            plans.append([uv, "tool", "install", package])
    pip = [python or host_python(), "-m", "pip", "install"]
    # --user is refused inside a virtualenv, where a plain install is right.
    if not in_virtualenv():
        pip.append("--user")
        if externally_managed():
            pip.append("--break-system-packages")
    plans.append(pip + [package])
    return plans


def owner_of(tool: str, exe: str) -> str:
    """Who installed this executable: pipx, uv, self, system or unknown.

    B288. The Toolchain page deleted ~/.local/bin/uv whatever it was. After
    `pipx install uv` that file is a LINK into pipx's own environment, so the
    link went, pipx still listed uv as installed, and the next Install
    answered "already seems to be installed" and put nothing back.
    """
    if not exe:
        return "unknown"
    real = os.path.realpath(exe).replace("\\", "/")
    low = real.lower()
    if f"/pipx/venvs/{tool}/" in low:
        return "pipx"
    if f"/uv/tools/{tool}/" in low:
        return "uv"
    # On Windows pipx and uv COPY the launcher instead of linking to it, so
    # the path says nothing; their directories do.
    if sys.platform == "win32":
        for name, base in _windows_tool_homes(tool):
            if base.is_dir():
                return name
    plain = str(exe).replace("\\", "/").lower()
    system = ("/usr/", "/bin/", "/opt/", "/snap/", "/nix/",
              "c:/program files", "c:/programdata", "c:/windows")
    if low.startswith(system) and plain.startswith(system):
        return "system"
    home = str(Path.home()).replace("\\", "/").lower()
    if tool == "pixi" and f"{home}/.pixi/" in low:
        return "self"
    if tool == "poetry" and "/pypoetry/" in low:
        return "self"
    if tool == "uv" and low in (f"{home}/.local/bin/uv",
                                f"{home}/.cargo/bin/uv",
                                f"{home}/.local/bin/uv.exe"):
        return "self"
    return "unknown"


def _windows_tool_homes(tool: str) -> list:
    home = Path.home()
    local = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    roaming = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    return [("pipx", home / "pipx" / "venvs" / tool),
            ("pipx", local / "pipx" / "pipx" / "venvs" / tool),
            ("uv", roaming / "uv" / "tools" / tool)]


def remove_plan(tool: str, exe: str, find=None, python: str = "") -> tuple:
    """(kind, detail) for taking a tool away again.

      ("run", argv)       ask the program that installed it
      ("delete", path)    a single file its own installer put down
      ("refuse", reason)  not ours to touch
    """
    if find is None:
        from src.core.tool_registry import find_tool as find
    if not exe:
        return ("refuse", f"{tool} is not installed.")
    owner = owner_of(tool, exe)
    if owner == "pipx" and find("pipx"):
        return ("run", [find("pipx"), "uninstall", tool])
    if owner == "uv" and find("uv"):
        return ("run", [find("uv"), "tool", "uninstall", tool])
    if owner == "system":
        return ("refuse",
                f"{tool} is in a system directory ({exe}). Remove it with "
                f"what installed it, usually your package manager.")
    if owner == "self" and tool == "poetry":
        return ("refuse",
                "poetry came from its own installer. Remove it with:\n"
                "  curl -sSL https://install.python-poetry.org | "
                "python3 - --uninstall")
    if owner == "self" or tool in ("pixi", "micromamba"):
        return ("delete", exe)
    if tool in PIP_NAMES:
        argv = [python or host_python(), "-m", "pip", "uninstall", "-y"]
        if externally_managed() and not in_virtualenv():
            argv.append("--break-system-packages")
        return ("run", argv + [PIP_NAMES[tool]])
    return ("refuse", f"VenvStudio does not know how {tool} was installed.")
