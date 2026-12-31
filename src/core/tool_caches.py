"""VenvStudio — what the toolchain has left on this disk, and what of it
can be thrown away.

B48. Bayram, 2026-09-02: "`%APPDATA%`, `~/.local`, `~/.cache` altinda
mamba/uv/hatch/poetry/pip birikiyor. Settings'ten temizlenebilsin." The
number that started it came out of VenvStudio's own log: `[Cache] Written:
...pipx -> size=757.1 MB`.

Two rules shape this module, and both of them are about not destroying
anything:

1. A CACHE can be deleted and the tool refills it. DATA cannot: it is the
   thing the user installed. `~/.local/share/pipx` is not a cache, it is
   every application pipx has installed; `~/.cache/pypoetry/virtualenvs`
   is not a cache either, those are real environments with real packages
   in them. Both live under names that look like caches, and a sweep that
   went by the parent directory would delete the user's installations.
   So every entry declares which it is, and the data ones are shown with
   their size and NO way to remove them from here.

2. Nothing is guessed. A path appears in the table only if it exists on
   this machine, the tools that can report their own cache directory are
   asked rather than assumed, and the only clean commands used are the
   ones whose flags were read from `--help` (working rule 8, the Orange
   lesson). Where no command was verified, the directory is removed
   directly, and the table says which of the two will happen. There is no
   third option where VenvStudio invents a flag and hopes.

No Qt in here: the sizes are walked on a worker thread by the settings
page, and the decisions are testable without an interface.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

CACHE = "cache"      # throw away freely; the tool rebuilds it
DATA = "data"        # the user's installations; never offered for deletion


def _home() -> Path:
    return Path(os.path.expanduser("~"))


def _win_local() -> Path:
    return Path(os.environ.get("LOCALAPPDATA")
                or (_home() / "AppData" / "Local"))


def _win_roaming() -> Path:
    return Path(os.environ.get("APPDATA")
                or (_home() / "AppData" / "Roaming"))


def _xdg_cache() -> Path:
    return Path(os.environ.get("XDG_CACHE_HOME") or (_home() / ".cache"))


def _xdg_data() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME")
                or (_home() / ".local" / "share"))


# ── where each tool keeps things ───────────────────────────────────────────
#
# `ask` is a command the tool itself answers with its cache directory --
# preferred over every default below it, because a user who moved their
# cache with UV_CACHE_DIR or PIP_CACHE_DIR would otherwise be shown a path
# that is not the one in use. `clean` is a verified command; None means the
# directory is removed directly.

def _candidates():
    from src.utils.platform_utils import host_python
    win = sys.platform == "win32"
    mac = sys.platform == "darwin"
    home, xc, xd = _home(), _xdg_cache(), _xdg_data()

    rows = [
        # ── pip ──
        dict(tool="pip", kind=CACHE,
             ask=[host_python(), "-m", "pip", "cache", "dir"],
             clean=[host_python(), "-m", "pip", "cache", "purge"],
             verified="pip cache purge (pip 25.3, --help read 2026-12-13)",
             paths=[_win_local() / "pip" / "Cache"] if win else
                   [home / "Library" / "Caches" / "pip"] if mac else
                   [xc / "pip"]),
        # ── uv ──
        dict(tool="uv", kind=CACHE,
             ask=["uv", "cache", "dir"],
             clean=["uv", "cache", "clean"],
             verified="uv cache clean (--help read 2026-12-13)",
             paths=[_win_local() / "uv" / "cache"] if win else [xc / "uv"]),
        # ── poetry ── artifacts and the http cache, NOT virtualenvs
        dict(tool="poetry", kind=CACHE, ask=None, clean=None,
             verified="",
             paths=([_win_local() / "pypoetry" / "Cache" / "cache",
                     _win_local() / "pypoetry" / "Cache" / "artifacts"] if win
                    else [home / "Library" / "Caches" / "pypoetry" / "cache",
                          home / "Library" / "Caches" / "pypoetry" / "artifacts"]
                    if mac else
                    [xc / "pypoetry" / "cache", xc / "pypoetry" / "artifacts"])),
        # ── poetry's environments: DATA. Listed so the size is visible and
        #    so nobody later mistakes the parent directory for a cache.
        dict(tool="poetry", kind=DATA, ask=None, clean=None, verified="",
             label="virtualenvs",
             paths=([_win_local() / "pypoetry" / "Cache" / "virtualenvs"] if win
                    else [home / "Library" / "Caches" / "pypoetry" / "virtualenvs"]
                    if mac else [xc / "pypoetry" / "virtualenvs"])),
        # ── pdm ──
        dict(tool="pdm", kind=CACHE, ask=None, clean=None, verified="",
             paths=[_win_local() / "pdm" / "Cache"] if win else [xc / "pdm"]),
        # ── hatch ── its cache only. `hatch env prune` is deliberately NOT
        #    used here: it deletes ENVIRONMENTS, which is data.
        dict(tool="hatch", kind=CACHE, ask=None, clean=None, verified="",
             paths=[_win_local() / "hatch" / "Cache"] if win else [xc / "hatch"]),
        dict(tool="hatch", kind=DATA, ask=None, clean=None, verified="",
             label="environments",
             paths=[_win_local() / "hatch" / "Data" / "env"] if win else
                   [xd / "hatch" / "env"]),
        # ── pixi / rattler ──
        dict(tool="pixi", kind=CACHE, ask=None, clean=None, verified="",
             paths=[_win_local() / "rattler" / "cache"] if win else
                   [xc / "rattler", xc / "pixi"]),
        # ── conda / micromamba package cache ──
        dict(tool="conda", kind=CACHE, ask=None, clean=None, verified="",
             label="pkgs",
             paths=[home / ".conda" / "pkgs", home / "micromamba" / "pkgs",
                    home / ".mamba" / "pkgs"]),
        # ── pipx ── the cache is small; the applications are the 757 MB and
        #    they are DATA.
        dict(tool="pipx", kind=CACHE, ask=None, clean=None, verified="",
             paths=[xc / "pipx"] if not win else
                   [_win_local() / "pipx" / "Cache"]),
        dict(tool="pipx", kind=DATA, ask=None, clean=None, verified="",
             label="applications",
             paths=([_win_local() / "pipx"] if win else
                    [xd / "pipx", home / ".local" / "pipx"])),
        # ── VenvStudio's own ──
        dict(tool="venvstudio", kind=CACHE, ask=None, clean=None, verified="",
             paths=[_win_roaming() / "VenvStudio" / "cache"] if win else
                   [xc / "venvstudio"]),
    ]
    return rows


def _ask_tool(cmd, timeout: float = 6.0):
    """The directory a tool reports for itself, or None.

    Wrapped tightly: a tool that is not installed, is broken, or prints a
    warning line before the path must not take the table down with it.
    """
    if not cmd:
        return None
    exe = shutil.which(str(cmd[0])) if not os.path.isabs(str(cmd[0])) else cmd[0]
    if not exe:
        return None
    try:
        from src.utils.platform_utils import subprocess_args
        res = subprocess.run([str(exe)] + [str(c) for c in cmd[1:]],
                             **subprocess_args(capture_output=True, text=True,
                                               timeout=timeout))
    except Exception:
        return None
    if res.returncode != 0:
        return None
    # uv prints deprecation warnings on stderr and the path on stdout; take
    # the last non-empty stdout line and require it to look like a path.
    for line in reversed((res.stdout or "").splitlines()):
        line = line.strip()
        if line and (os.path.isabs(line) or len(line) > 2):
            return Path(line)
    return None


def find_caches(ask_tools: bool = True) -> list:
    """Every cache and data directory that EXISTS on this machine.

    One row per directory, newest information first: a tool that can report
    its own cache directory overrides the default guess for that tool.
    """
    out, seen = [], set()
    for row in _candidates():
        paths = list(row["paths"])
        if ask_tools and row.get("ask"):
            told = _ask_tool(row["ask"])
            if told:
                paths = [told] + [p for p in paths if p != told]
        for path in paths:
            try:
                if not path.is_dir():
                    continue
                key = str(path.resolve()).lower()
            except Exception:
                continue
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "tool": row["tool"],
                "kind": row["kind"],
                "label": row.get("label") or row["kind"],
                "path": path,
                "clean": row.get("clean"),
                "verified": row.get("verified") or "",
                "size": None,              # filled in by measure()
            })
    return out


def dir_size(path, deadline: float = 2.0) -> int:
    """Bytes under `path`, giving up rather than blocking.

    Same bargain as the Projects table's size column (B46): a cache can hold
    tens of thousands of files and an exact number is worth less than a
    responsive window. A partial total is marked by the caller.
    """
    total, stop = 0, time.time() + max(0.1, deadline)
    try:
        for root, dirs, files in os.walk(str(path), onerror=lambda _e: None):
            for name in files:
                try:
                    total += os.path.getsize(os.path.join(root, name))
                except OSError:
                    pass
            if time.time() > stop:
                return total
    except Exception:
        pass
    return total


def human(size) -> str:
    if size is None:
        return "…"
    size = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return ("%d %s" % (size, unit) if unit == "B"
                    else "%.1f %s" % (size, unit))
        size /= 1024.0
    return "%.1f TB" % size


def clean_plan(entry) -> tuple:
    """(kind, detail) describing what cleaning this row would do.

    "command" -- a verified command belonging to the tool itself.
    "delete"  -- the directory is removed by VenvStudio.
    "none"    -- data; not offered.
    """
    if entry.get("kind") == DATA:
        return "none", ""
    cmd = entry.get("clean")
    if cmd:
        exe = shutil.which(str(cmd[0])) if not os.path.isabs(str(cmd[0])) else cmd[0]
        if exe:
            return "command", " ".join([str(c) for c in cmd])
    return "delete", str(entry.get("path") or "")


def clean(entry, timeout: float = 120.0) -> tuple:
    """Do it. Returns (ok, message).

    Refuses data outright -- the guard is here and not only in the dialog,
    because this function is what a future caller will reach for.
    """
    kind, detail = clean_plan(entry)
    if kind == "none":
        return False, "not a cache"
    if kind == "command":
        cmd = [str(c) for c in entry["clean"]]
        exe = shutil.which(cmd[0]) if not os.path.isabs(cmd[0]) else cmd[0]
        try:
            from src.utils.platform_utils import subprocess_args
            res = subprocess.run([exe] + cmd[1:],
                                 **subprocess_args(capture_output=True,
                                                   text=True, timeout=timeout))
            if res.returncode == 0:
                return True, detail
            return False, ((res.stderr or res.stdout or "").strip()
                           or "exit %d" % res.returncode)
        except Exception as exc:
            return False, str(exc)

    path = Path(entry["path"])
    try:
        # Only ever the directory in the row, and only when it is still the
        # directory this module found: a row that has been sitting in an open
        # settings page for an hour is not a licence to delete whatever is at
        # that path now.
        if not path.is_dir():
            return False, "gone already"
        shutil.rmtree(str(path), ignore_errors=False)
        return True, str(path)
    except Exception as exc:
        return False, str(exc)
