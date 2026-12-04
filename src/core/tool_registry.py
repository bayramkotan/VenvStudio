"""
Tool Registry — tracks installed tool paths and versions.

Stores a JSON file with tool metadata so VenvStudio knows where
uv, poetry, pipx, micromamba etc. are installed.
"""

import json
import os
import shutil
import platform as _platform
from datetime import datetime
from pathlib import Path


def find_tool(tool_name: str) -> str:
    """Where this tool is, or "" -- the one lookup for the whole program.

    B230/B231/B232 (Bayram, 2026-12-04): "poetry list yapinca hata veriyordu,
    sag click den cikan menude poetry exe bulunamadi".

    There were FOUR searches for the same thing. ToolRegistry.find() knows
    the registry and the common locations; EnvDialogToolsMixin._find_tool_exe
    knows a longer list but is a static method on a GUI dialog, so neither
    the core nor the CLI can reach it; MainWindow._find_pipx_exe is a third,
    shorter copy written for one button; and about thirty call sites simply
    ask shutil.which, which answers only for what is on PATH at the moment
    the window happened to be launched.

    On Linux they mostly agree, because ~/.local/bin is on PATH. On Windows
    they do not: a GUI started from the Start Menu inherits the PATH that
    existed at login, and the directories these tools install into are
    exactly the ones a fresh install has just added. The result was that the
    same machine could create a poetry environment and then be told, by the
    same program, that poetry was not installed.

    One function, so there is one answer. The codebase's own rule, from
    package_check.py: "Two places doing the same job differently is the
    failure this codebase repeats most; one module, two callers."
    """
    if not tool_name:
        return ""
    try:
        return ToolRegistry().find(tool_name) or ""
    except Exception:
        import shutil as _sh
        return _sh.which(tool_name) or _sh.which(tool_name + ".exe") or ""


def _get_registry_path() -> Path:
    """Return platform-appropriate registry file path."""
    system = _platform.system().lower()
    if system == "windows":
        base = Path(os.environ.get("APPDATA",
                                    Path.home() / "AppData" / "Roaming"))
    elif system == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME",
                                    Path.home() / ".config"))
    registry_dir = base / "VenvStudio"
    registry_dir.mkdir(parents=True, exist_ok=True)
    return registry_dir / "tool_registry.json"


class ToolRegistry:
    """Track installed tools (uv, poetry, pipx, micromamba) with paths and versions."""

    def __init__(self):
        self._path = _get_registry_path()
        self._data = self._load()

    def _load(self) -> dict:
        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save(self):
        try:
            with open(self._path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    @staticmethod
    def scope_of(path: str) -> str:
        """'user' or 'system' — can we write next to this executable?

        N57: the Toolchain Manager needs to tell the two apart to label a tool
        and to know whether an upgrade will need elevation. The question is not
        "which directory is this" but "can this process write there", so it is
        answered by trying, not by matching path prefixes that differ per
        distro, per Python installer and per Windows layout.
        """
        import tempfile as _tf
        d = os.path.dirname(path) if os.path.isfile(path) else path
        if not d or not os.path.isdir(d):
            return "unknown"
        try:
            with _tf.NamedTemporaryFile(dir=d, prefix=".vs-wtest-"):
                return "user"
        except OSError:
            return "system"

    def register(self, tool_name: str, path: str, version: str = "",
                 installed_by: str = "venvstudio", scope: str = ""):
        """Register a tool with its path, version, install source and scope.

        `installed_by` answers WHO put it there and only ever holds
        "venvstudio" or "external". It used to be set to "system" for anything
        merely discovered on PATH, which read like an install-scope claim and
        was not one -- a tool found in ~/.local/bin was recorded as "system".
        Scope is a separate question and now has its own field. (N57)
        """
        if installed_by not in ("venvstudio", "external"):
            # Tolerate the old "system" value from existing registry files and
            # from any caller not yet updated.
            installed_by = "external"
        self._data[tool_name] = {
            "path": str(path),
            "version": version,
            "installed_by": installed_by,
            "scope": scope or self.scope_of(str(path)),
            "installed_at": datetime.now().isoformat(),
        }
        self._save()

    def get_scope(self, tool_name: str) -> str:
        """'user', 'system' or '' — install scope of a registered tool.

        Recomputed when the stored entry predates the field, so upgrading
        VenvStudio does not leave every tool unlabelled.
        """
        entry = self._data.get(tool_name, {})
        scope = entry.get("scope", "")
        if not scope and entry.get("path"):
            scope = self.scope_of(entry["path"])
            if scope != "unknown":
                entry["scope"] = scope
                self._save()
        return scope

    def _user_scope_candidate(self, tool_name: str) -> str:
        """Per-user copy of the tool, if one exists.

        N64 (Bayram, 2026-08-25): a per-user install is preferred over anything
        else, because it is the only kind VenvStudio can upgrade or remove.
        Both can exist at once -- Bayram had hatch.exe in
        C:/Program Files/Python314/Scripts AND in
        %APPDATA%/Python/Python314/Scripts. The registry had recorded the
        system one, and since that file still existed `find()` kept handing it
        back for good: deleting the registry did not help either, because the
        very next scan looked the same way and wrote the same answer again.
        The Toolchain table therefore showed Hatch as System, with Remove
        refusing, while a perfectly manageable user copy sat right there.
        """
        import sys
        cands = []
        if sys.platform == "win32":
            base = os.path.join(os.environ.get("APPDATA", ""), "Python")
            # B228 (Bayram, 2026-12-04): %APPDATA%\Python\Scripts itself,
            # before the per-interpreter directories.
            #
            # This walked the SUBDIRECTORIES of %APPDATA%\Python -- Python313,
            # Python314 and so on -- and never looked in %APPDATA%\Python\
            # Scripts, which has no version in it. That is precisely where
            # Poetry's own installer puts the poetry wrapper it tells the user
            # to add to PATH (python-poetry.org/docs, "Add Poetry to your
            # PATH": %APPDATA%\Python\Scripts on Windows, $HOME/.local/bin
            # elsewhere). So on a Windows machine with Poetry installed the
            # documented way, every lookup in VenvStudio missed it, and the
            # context menu's `poetry show` and Manage Packages both answered
            # that poetry was not installed.
            cands += [os.path.join(base, "Scripts", tool_name + ".exe"),
                      os.path.join(base, "Scripts", tool_name)]
            if os.path.isdir(base):
                # Newest interpreter dir first; any of them beats a system copy.
                for sub in sorted(os.listdir(base), reverse=True):
                    sc = os.path.join(base, sub, "Scripts")
                    cands += [os.path.join(sc, tool_name + ".exe"),
                              os.path.join(sc, tool_name)]
        # B229: ~/.local/bin on EVERY platform, not only POSIX. pipx has
        # installed its apps there on Windows as well since 1.5 -- the same
        # release that moved its home to $XDG_DATA_HOME, which B212 already
        # had to catch up with. A tool installed with `pipx install poetry`
        # on Windows lives in %USERPROFILE%\.local\bin and was invisible here.
        cands += [os.path.expanduser(f"~/.local/bin/{tool_name}"),
                  os.path.expanduser(f"~/.local/bin/{tool_name}.exe")]
        return next((c for c in cands if os.path.isfile(c)), "")

    def find(self, tool_name: str) -> str:
        """Find tool executable — per-user copy first, then registry, then PATH.

        Returns path string or empty string if not found.
        """
        # 0. A per-user copy wins over everything -- see _user_scope_candidate.
        user_copy = self._user_scope_candidate(tool_name)
        if user_copy:
            entry = self._data.get(tool_name, {})
            if os.path.normcase(entry.get("path", "")) != os.path.normcase(user_copy):
                self.register(tool_name, user_copy,
                              installed_by=entry.get("installed_by", "external"))
            return user_copy

        # 1. Check registry
        entry = self._data.get(tool_name, {})
        reg_path = entry.get("path", "")
        if reg_path and os.path.isfile(reg_path):
            return reg_path

        # 2. shutil.which fallback
        found = shutil.which(tool_name)
        if not found:
            found = shutil.which(tool_name + ".exe")
        if found:
            # Discovered, not installed by us -- see register()'s note on why
            # this is no longer called "system".
            self.register(tool_name, found, installed_by="external")
            return found

        # 3. Common locations
        common_paths = self._common_paths(tool_name)
        for p in common_paths:
            if os.path.isfile(p):
                self.register(tool_name, p, installed_by="external")
                return p

        return ""

    def _common_paths(self, tool_name: str) -> list:
        """Return common installation paths for a tool.

        B228/B229. This list is the last thing find() tries, and on Windows
        it knew only the two Scripts directories that belong to a Python
        installation. Every manager that installs itself -- Poetry through
        its own installer, anything through pipx, uv and pixi through their
        curl/iwr scripts -- puts its executable somewhere else entirely, and
        none of those places were here. The locations below are the ones
        each tool's own documentation names.
        """
        import sys
        paths = []
        _win = sys.platform == "win32"
        _exe = ".exe" if _win else ""
        scripts = os.path.join(os.path.dirname(sys.executable),
                               "Scripts" if _win else "bin")
        for name in (tool_name, tool_name + ".exe"):
            paths.append(os.path.join(scripts, name))

        # User site-packages scripts
        try:
            import site
            user_scripts = os.path.join(
                site.getusersitepackages(), "..", "..",
                "Scripts" if _win else "bin")
            for name in (tool_name, tool_name + ".exe"):
                paths.append(os.path.normpath(os.path.join(user_scripts, name)))
        except Exception:
            pass

        # B250: and the user base directly. getusersitepackages() + "../.."
        # lands on the same place on a normal install, but not on every
        # layout -- a venv, or a Python built with a different scheme, puts
        # them elsewhere. site.getuserbase() is the documented answer and
        # was the one thing EnvDialogToolsMixin._find_tool_exe knew that
        # this list did not.
        try:
            import site
            _ub = os.path.join(site.getuserbase(),
                               "Scripts" if _win else "bin")
            for name in (tool_name, tool_name + ".exe"):
                paths.append(os.path.join(_ub, name))
        except Exception:
            pass

        # B229: ~/.local/bin on every platform. pipx >= 1.5 installs its
        # apps there on Windows too, and the POSIX installers of poetry, uv
        # and pixi have always used it.
        paths.append(os.path.expanduser(f"~/.local/bin/{tool_name}"))
        if _win:
            paths.append(os.path.expanduser(f"~/.local/bin/{tool_name}.exe"))

        if _win:
            # B228: the directory Poetry's installer tells the user to add
            # to PATH. No version in the name, so the loop over
            # %APPDATA%\Python\Python3xx\Scripts never reached it.
            _appdata = os.environ.get("APPDATA", "")
            if _appdata:
                for name in (tool_name, tool_name + ".exe"):
                    paths.append(os.path.join(_appdata, "Python", "Scripts", name))

        # The managers' own install roots, as their documentation gives them.
        #   poetry : %APPDATA%\pypoetry  /  ~/.local/share/pypoetry
        #            ~/Library/Application Support/pypoetry on macOS,
        #            or $POETRY_HOME when it is set.
        if tool_name == "poetry":
            _homes = []
            _ph = os.environ.get("POETRY_HOME", "")
            if _ph:
                _homes.append(_ph)
            if _win:
                _appdata = os.environ.get("APPDATA", "")
                if _appdata:
                    _homes.append(os.path.join(_appdata, "pypoetry"))
            else:
                _homes.append(os.path.expanduser("~/.local/share/pypoetry"))
                _homes.append(os.path.expanduser(
                    "~/Library/Application Support/pypoetry"))
            for _h in _homes:
                paths.append(os.path.join(_h, "bin", "poetry" + _exe))
                paths.append(os.path.join(
                    _h, "venv", "Scripts" if _win else "bin", "poetry" + _exe))

        if tool_name == "pixi":
            paths.append(os.path.expanduser(
                os.path.join("~", ".pixi", "bin", "pixi" + _exe)))

        # B250: ~/.cargo/bin for ANY tool, not just uv. The dialog's search
        # had it unconditional and this one had it for uv alone -- and uv is
        # not the only thing a developer installs with cargo.
        paths.append(os.path.expanduser(
            os.path.join("~", ".cargo", "bin", tool_name + _exe)))

        return [p for p in paths if p]

    def get_path(self, tool_name: str) -> str:
        """Get registered path for a tool (no search)."""
        entry = self._data.get(tool_name, {})
        return entry.get("path", "")

    def get_version(self, tool_name: str) -> str:
        """Get registered version for a tool."""
        entry = self._data.get(tool_name, {})
        return entry.get("version", "")

    def get_info(self, tool_name: str) -> dict:
        """Get full info dict for a tool."""
        return self._data.get(tool_name, {})

    def list_all(self) -> dict:
        """Return all registered tools."""
        return dict(self._data)

    def remove(self, tool_name: str):
        """Remove a tool from registry."""
        if tool_name in self._data:
            del self._data[tool_name]
            self._save()

    def update_version(self, tool_name: str, version: str):
        """Update just the version for a tool."""
        if tool_name in self._data:
            self._data[tool_name]["version"] = version
            self._save()
