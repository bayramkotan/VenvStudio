"""What every `vs` command needs: the managers, one environment, JSON."""


from src.utils.platform_utils import subprocess_args

# Split out of src/cli.py (B17), which imports and re-exports everything here:
# `from src.cli import ...` keeps working and there is one place to look.


# B200 again, with teeth: this tuple decides what counts as a CLI
# invocation, so a command missing from it launches the GUI instead of
# running. It is defined ONCE and the completion section below reuses it.
COMMANDS = ("list", "create", "delete", "info", "clone", "rename", "path",
            "python", "activate", "run", "launch", "packages", "install",
            "uninstall", "upgrade", "outdated", "freeze", "export",
            "import", "check", "preset", "search", "catalog", "show",
            "pythons", "tools", "cache", "doctor", "config", "gui",
            "update", "version", "completion",
            "learn", "project")


EXIT_REFUSED = 3


# shell -> (the script inside the environment, how it is invoked).
#
# Split in two so the path is built with os.path.join and comes out with
# the right separator on the machine it is printed for. Written as one
# template string with a backslash in it, `vs activate demo -s powershell`
# on Linux printed /tmp/envs/demo/bin\Activate.ps1 -- both separators in
# one path, which no shell will take. pwsh runs on Linux too, so this is
# not a Windows-only line.
_ACTIVATE = {
    "bash": ("activate", "source {path}"),
    "zsh": ("activate", "source {path}"),
    "fish": ("activate.fish", "source {path}"),
    "powershell": ("Activate.ps1", "{path}"),
    "cmd": ("activate.bat", "{path}"),
    "nu": ("activate.nu", "overlay use {path}"),
}


def _shell_path(path: str, shell: str) -> str:
    """`path` as one word of `shell`. Untouched when it already is one.

    B309: an environment called "my env" gave a line the shell read as two
    words, and `eval "$(vs activate "my env")"` failed.
    """
    import re
    if re.fullmatch(r"[\w@%+=:,./\\~-]+", path) and "%" not in path:
        return path
    if shell == "cmd":
        return f'"{path}"'
    if shell == "powershell":
        return "& '" + path.replace("'", "''") + "'"
    if shell == "fish":
        return "'" + path.replace("\\", "\\\\").replace("'", "\\'") + "'"
    if shell == "nu":
        return f'"{path}"'
    return "'" + path.replace("'", "'\"'\"'") + "'"


def _python_by_version(wanted: str):
    """"3.12" -> the newest 3.12 on this machine, or None.

    B310: `vs create ml --python 3.12` looked for a file called 3.12.
    """
    from src.utils.platform_utils import find_system_pythons
    for version, path in find_system_pythons() or []:
        if version == wanted or version.startswith(wanted + "."):
            return path
    return None


def _pip_manager_for(info):
    from pathlib import Path
    from src.core.pip_manager import PipManager
    backend_map = {"uv": "uv", "poetry": "pip", "conda": "pip", "pipx": "pip"}
    etype = getattr(info, "env_type", "venv") or "venv"
    # B298: env_type was not passed, so `vs install` ran plain pip inside a
    # poetry, pdm or pixi environment -- the package was importable and
    # missing from pyproject.toml -- while the window, which does pass it,
    # ran `poetry add` for the same click (B44).
    return PipManager(Path(info.path), backend=backend_map.get(etype, "pip"),
                      env_type=etype)


def _packages_changed(vm, info) -> None:
    """Forget what the list remembers about this environment.

    B297. The window does this after every install; the commands did not, so
    `vs install ml rich` followed by `vs list`, or by opening the window,
    showed the package count from before.
    """
    try:
        from pathlib import Path
        vm.invalidate_cache(Path(info.path))
        vm.invalidate_memory_cache()
    except Exception:
        pass          # a stale number is not worth failing an install over


def _env_python_version(info, timeout: float = 10.0) -> str:
    """"3.12" for an environment, or "" when it cannot be asked.

    Two digits, because that is what every rule in CONFLICT_RULES is
    written against; the third would never match anything.
    """
    import subprocess
    try:
        from src.utils.platform_utils import get_python_executable
        exe = get_python_executable(info.path)
        res = subprocess.run([str(exe), "--version"],
                             **subprocess_args(capture_output=True, text=True,
                                               timeout=timeout))
        raw = (res.stdout or "").strip() or (res.stderr or "").strip()
        parts = raw.replace("Python ", "").split(".")
        return ".".join(parts[:2]) if len(parts) >= 2 else ""
    except Exception:
        return ""


def _managers():
    """Build core managers exactly like the GUI does (shared config)."""
    from src.core.config_manager import ConfigManager
    from src.core.venv_manager import VenvManager
    config = ConfigManager()
    return config, VenvManager(config.get_venv_base_dir())


def _find_env(vm, name: str):
    """Resolve an environment by name; returns VenvInfo or None."""
    for info in vm.list_venvs_fast(skip_calc=True):
        if info.name == name:
            return info
    return None


def _env_or_exit(name: str):
    """(venv_manager, info) for `name`, or print and return (vm, None)."""
    _config, vm = _managers()
    info = _find_env(vm, name)
    if not info:
        print(f"Error: environment '{name}' not found. Try: vs list")
    return vm, info


def _interpreter_path(info) -> str:
    try:
        from src.utils.platform_utils import get_python_executable
        return str(get_python_executable(info.path))
    except Exception:
        return ""


def _print_json(payload) -> int:
    import json
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    return 0


def _json_text(value) -> str:
    import json
    return json.dumps(value, indent=2, ensure_ascii=False, default=str)


def _env_with_venv(info):
    """A copy of os.environ with this environment in front of PATH.

    What activation actually does, minus the shell prompt: VIRTUAL_ENV
    set, the environment's bin directory first on PATH, and
    PYTHONHOME removed because a stray one breaks the interpreter.
    """
    import os as _os
    from src.utils.platform_utils import env_root
    env = dict(_os.environ)
    root = str(env_root(info.path))
    bindir = _os.path.join(root, "Scripts" if _os.name == "nt" else "bin")
    env["VIRTUAL_ENV"] = root
    env["PATH"] = bindir + _os.pathsep + env.get("PATH", "")
    env.pop("PYTHONHOME", None)
    return env
