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


def _pip_manager_for(info):
    from pathlib import Path
    from src.core.pip_manager import PipManager
    backend_map = {"uv": "uv", "poetry": "pip", "conda": "pip", "pipx": "pip"}
    etype = getattr(info, "env_type", "venv") or "venv"
    return PipManager(Path(info.path), backend=backend_map.get(etype, "pip"))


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
    env = dict(_os.environ)
    bindir = _os.path.join(str(info.path),
                           "Scripts" if _os.name == "nt" else "bin")
    env["VIRTUAL_ENV"] = str(info.path)
    env["PATH"] = bindir + _os.pathsep + env.get("PATH", "")
    env.pop("PYTHONHOME", None)
    return env
