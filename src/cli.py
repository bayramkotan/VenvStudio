"""VenvStudio - Command Line Interface

Qt-free CLI over the same core the GUI uses (VenvManager / PipManager).
Dispatched from src.main:main when subcommand arguments are present, so it
works identically for `pip install venvstudio` and frozen builds
(AppImage / .exe launched with arguments). Both `vs` and `venvstudio`
install as entry points and behave identically -- `vs` is just shorter.

Usage examples:
    vs list                      vs info ml
    vs create ml                 vs clone ml ml-copy
    vs create web --type uv      vs rename ml ml2 [--full]
    vs delete ml -y              vs doctor [ml]

    vs packages ml               vs outdated ml
    vs install ml numpy pandas   vs upgrade ml --all
    vs uninstall ml numpy        vs check ml [numpy ...]
    vs preset install data-science-starter ml

    vs run ml jupyter lab        vs activate ml
    vs python ml                 vs path ml

    vs freeze ml -o req.txt      vs import ml req.txt
    vs export ml -f dockerfile -o ./deploy

    vs search dataframe          vs catalog --categories
    vs show pandas               vs tools / vs pythons
    vs cache [--clean]           vs config list

    vs update [--check]          vs version / vs gui

Every install and removal goes through the Conflict Manager, which is the
one thing this CLI did not do before v1.6.132.
"""
# B237: console-flash suppression + UTF-8 decoding for every subprocess.
try:
    from src.utils.platform_utils import subprocess_args
except Exception:                                    # pragma: no cover
    def subprocess_args(**kw):
        return kw

import argparse
import os
import sys

# B200 again, with teeth: this tuple decides what counts as a CLI
# invocation, so a command missing from it launches the GUI instead of
# running. It is defined ONCE and the completion section below reuses it.
COMMANDS = ("list", "create", "delete", "info", "clone", "rename", "path",
            "python", "activate", "run", "launch", "packages", "install",
            "uninstall", "upgrade", "outdated", "freeze", "export",
            "import", "check", "preset", "search", "catalog", "show",
            "pythons", "tools", "cache", "doctor", "config", "gui",
            "update", "version", "completion")


# argparse is case-sensitive, so `vs -v` failed with "the following arguments
# are required: command" while `vs -V` printed the version -- the same
# keystroke, one shift key apart, giving a confusing error instead of an
# answer. Same for -H vs -h. Nothing here is ambiguous (there is no separate
# lowercase -v meaning "verbose"), so both cases are simply accepted.
# (Bayram, 2026-08-19: "V v H h gibi buyuk kucuk problemi de olmasin")
_FLAG_ALIASES = {
    "-v": "-V", "--Version": "--version", "--VERSION": "--version",
    "-H": "-h", "--Help": "--help", "--HELP": "--help",
}


def _normalize_argv(argv):
    """Accept `--create NAME` as an alias for `create NAME` (and the
    same for every other subcommand). argparse subparsers are
    positional by nature, so `--create` alone would be rejected as an
    unrecognized flag -- rewrite it to the positional form first.
    Only argv[1] is ever touched, and only on an exact --<command>
    match, so unrelated flags (including genuinely unknown ones) are
    left alone and still reach argparse's own error message.

    Also folds case for the version/help flags and for subcommand names,
    so `vs -v`, `vs LIST` and `vs --Create x` all behave like their
    canonical spelling.
    """
    if len(argv) <= 1:
        return argv
    argv = list(argv)
    first = argv[1]

    if first in _FLAG_ALIASES:
        argv[1] = _FLAG_ALIASES[first]
        return argv

    if first.startswith("--") and first[2:].lower() in COMMANDS:
        argv[1] = first[2:].lower()
    elif not first.startswith("-") and first.lower() in COMMANDS:
        argv[1] = first.lower()
    return argv


def is_cli_invocation(argv) -> bool:
    """True if argv asks for CLI mode: a known subcommand, or ANY
    dash-prefixed argument. The latter matters because an unrecognized
    flag (a typo, or one that doesn't exist) used to fall straight
    through to launching the GUI silently -- now it reaches argparse,
    which reports the invalid choice and lists what IS available
    instead. This also routes -h/--help/-V/--version through argparse
    (one consistent place) instead of main.py's separate hardcoded
    handling of those two.

    B200. This compared argv[1] against COMMANDS directly, while
    run_cli() below compares the NORMALISED argv -- so the two disagreed
    about what counts as a subcommand, and `vs LIST` fell through to the
    GUI while `vs --LIST` worked. MEASURED before the fix:

        vs list    -> True      vs LIST   -> False
        vs update  -> True      vs UPDATE -> False
        vs --list  -> True      vs --LIST -> True

    `--LIST` escaped only because anything starting with a dash is
    treated as CLI, not because the case was handled. Asking
    _normalize_argv first means one function decides what a subcommand
    is, and both callers get the same answer.
    """
    if len(argv) <= 1:
        return False
    _first = _normalize_argv(list(argv))[1]
    return _first in COMMANDS or _first.startswith("-")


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


def _cmd_list(args) -> int:
    _config, vm = _managers()
    envs = vm.list_venvs_fast(skip_calc=True)
    if not envs:
        print("No environments found.")
        return 0
    w = max(len(e.name) for e in envs) + 2
    print(f"{'NAME':<{w}}{'TYPE':<8}{'PYTHON':<10}{'PACKAGES':<10}PATH")
    for e in envs:
        etype = getattr(e, "env_type", "") or "venv"
        py = getattr(e, "python_version", "") or "?"
        pkgs = getattr(e, "package_count", "")
        print(f"{e.name:<{w}}{etype:<8}{py:<10}{str(pkgs):<10}{e.path}")
    return 0


def _find_tool(name: str) -> str:
    """Look up a CLI tool (uv/poetry) on PATH. Unlike the GUI, the CLI
    does not auto-install a missing tool -- it reports how to install
    it and stops, which is what CLI users generally expect (no surprise
    background pip installs from a non-interactive command)."""
    import shutil
    return shutil.which(name) or ""


def _create_uv_env(name: str, path, python: str = None):
    """Create a uv-managed venv. Returns (ok, message)."""
    import subprocess
    from src.utils.platform_utils import subprocess_args
    uv_exe = _find_tool("uv")
    if not uv_exe:
        return False, "uv is not installed. Install it with: pip install uv"
    cmd = [uv_exe, "venv", str(path)]
    if python:
        cmd += ["--python", python]
    print(f"$ {' '.join(cmd)}")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120,
                        **subprocess_args())
    if r.returncode != 0:
        return False, r.stderr[:400] or "uv venv failed"
    # Same marker the GUI writes, so opening VenvStudio later recognises
    # this env as uv-managed instead of a plain venv.
    import json, datetime
    try:
        (path / ".venvstudio_env").write_text(json.dumps({
            "type": "uv", "name": name,
            "created": datetime.datetime.now().isoformat(),
        }, indent=2), encoding="utf-8")
    except Exception:
        pass
    return True, f"uv environment '{name}' created at {path}"


def _create_poetry_env(name: str, path, python: str = None):
    """Create a Poetry-managed venv. Covers the common path (poetry new
    + relax requires-python for the chosen Python + poetry env use);
    the GUI has extra retry/fallback branches for edge cases this
    simpler CLI version does not replicate."""
    import subprocess, re, json, datetime
    from pathlib import Path
    from src.utils.platform_utils import subprocess_args
    poetry_exe = _find_tool("poetry")
    if not poetry_exe:
        return False, "Poetry is not installed. Install it with: pip install poetry"
    path.mkdir(parents=True, exist_ok=True)
    cmd = [poetry_exe, "new", str(path)]
    print(f"$ {' '.join(cmd)}")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120,
                        cwd=str(path.parent), **subprocess_args())
    if r.returncode != 0:
        return False, r.stderr[:400] or "poetry new failed"

    if python:
        # An unbounded requires-python (">=X.Y") makes Poetry's
        # resolver reject packages carrying version exclusions later
        # (e.g. torchvision "!=3.14.1") -- cap at the next minor so
        # the range matches the ONE Python the env is built with.
        pyproject = path / "pyproject.toml"
        sel_xy = ""
        try:
            vr = subprocess.run(
                [python, "-c", "import sys;print('%d.%d'%sys.version_info[:2])"],
                capture_output=True, text=True, timeout=8, **subprocess_args())
            sel_xy = (vr.stdout.strip() or vr.stderr.strip())
        except Exception:
            pass
        if sel_xy:
            try:
                maj, minr = sel_xy.split(".")
                new_req = f">={sel_xy},<{maj}.{int(minr) + 1}"
            except Exception:
                new_req = f">={sel_xy}"
        else:
            new_req = ">=3.0"
        if pyproject.exists():
            try:
                txt = pyproject.read_text(encoding="utf-8")
                txt2 = re.sub(
                    r'(?m)^(\s*requires-python\s*=\s*)"[^"]*"',
                    lambda m: m.group(1) + f'"{new_req}"', txt)
                if txt2 != txt:
                    pyproject.write_text(txt2, encoding="utf-8")
            except Exception:
                pass
        cmd2 = [poetry_exe, "env", "use", python]
        print(f"$ {' '.join(cmd2)}")
        r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=60,
                             cwd=str(path), **subprocess_args())
        if r2.returncode != 0:
            print(f"Warning: poetry env use failed: {r2.stderr[:200]}")

    # Resolve + record the REAL venv path (poetry keeps it in its own
    # cache, not inside the project dir), same dual-marker approach
    # the GUI uses so features like Open Terminal can find it later.
    real_venv = ""
    try:
        vr = subprocess.run([poetry_exe, "env", "info", "--path"],
                             capture_output=True, text=True, timeout=10,
                             cwd=str(path), **subprocess_args())
        real_venv = vr.stdout.strip().splitlines()[-1].strip() if vr.stdout.strip() else ""
    except Exception:
        pass
    marker = {
        "type": "poetry", "name": name,
        "poetry_project_dir": str(path),
        "poetry_venv_path": real_venv,
        "created": datetime.datetime.now().isoformat(),
    }
    try:
        (path / ".venvstudio_env").write_text(json.dumps(marker, indent=2), encoding="utf-8")
        if real_venv:
            (Path(real_venv) / ".venvstudio_env").write_text(
                json.dumps(marker, indent=2), encoding="utf-8")
    except Exception:
        pass
    return True, f"poetry environment '{name}' created at {path}"


def _create_conda_env(name: str, path, python: str = None):
    """Create a conda-managed venv via micromamba. Returns (ok, message).
    Reuses the exact same core.micromamba_installer functions the GUI
    uses (create_conda_env / write_conda_marker) -- no subprocess logic
    duplicated here, including mirror rotation and error handling."""
    import subprocess, re
    from src.core.micromamba_installer import (
        get_micromamba_exe, create_conda_env, write_conda_marker,
    )
    if not get_micromamba_exe():
        return False, ("micromamba is not installed. Open VenvStudio once "
                        "and it will download it automatically, or put a "
                        "micromamba binary on PATH yourself.")
    py_version = ""
    if python:
        # Accept a bare version ("3.13") directly, or a Python executable
        # path (extract its version), since conda wants a version tag,
        # not a path -- unlike uv/poetry's --python.
        if re.match(r"^\d+\.\d+$", python):
            py_version = python
        else:
            try:
                from src.utils.platform_utils import subprocess_args
                vr = subprocess.run(
                    [python, "-c", "import sys;print('%d.%d'%sys.version_info[:2])"],
                    capture_output=True, text=True, timeout=8, **subprocess_args())
                py_version = (vr.stdout.strip() or vr.stderr.strip())
            except Exception:
                pass
    _pyspec = f" python={py_version}" if py_version else ""
    print(f"$ micromamba create --prefix {path} -c conda-forge{_pyspec}")
    ok = create_conda_env(path, python_version=py_version,
                          progress_cb=lambda m: print(f"  {m}"))
    if not ok:
        return False, "conda environment creation failed"
    try:
        write_conda_marker(path, python_version=py_version)
    except Exception:
        pass
    return True, f"conda environment '{name}' created at {path}"


def _create_modern_env(name: str, path, env_type: str, python: str = None):
    """Create a Hatch, PDM, or Pixi environment via CLI. Returns (ok, message)."""
    import subprocess, shutil, json, datetime, os
    from src.utils.platform_utils import subprocess_args

    _tool_install_hints = {
        "hatch": "pip install hatch",
        "pdm":   "pip install pdm",
        "pixi":  "curl -fsSL https://pixi.sh/install.sh | bash  (or iwr -useb https://pixi.sh/install.ps1 | iex on Windows)",
    }

    # Find tool executable
    if env_type == "pixi":
        _pixi_cands = [
            os.path.expanduser("~/.pixi/bin/pixi"),
            os.path.join(os.environ.get("USERPROFILE", ""), ".pixi", "bin", "pixi.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), ".pixi", "bin", "pixi.exe"),
        ]
        tool_exe = next((c for c in _pixi_cands if os.path.isfile(c)), None) \
                   or shutil.which("pixi")
    else:
        tool_exe = shutil.which(env_type)

    if not tool_exe:
        return False, (
            f"{env_type} is not installed or not on PATH.\n"
            f"Install it with: {_tool_install_hints.get(env_type, f'pip install {env_type}')}"
        )

    os.makedirs(str(path), exist_ok=True)

    if env_type == "hatch":
        cmd = [tool_exe, "new", name]
        print(f"$ hatch new {name}")
        r = subprocess.run(cmd, capture_output=True, text=True,
                           cwd=str(path.parent), **subprocess_args())
    elif env_type == "pdm":
        cmd = [tool_exe, "init", "--non-interactive"]
        if python:
            cmd += ["--python", python]
        print(f"$ pdm init --non-interactive" + (f" --python {python}" if python else ""))
        r = subprocess.run(cmd, capture_output=True, text=True,
                           cwd=str(path), **subprocess_args())
    elif env_type == "pixi":
        cmd = [tool_exe, "init", str(path)]
        print(f"$ pixi init {path}")
        r = subprocess.run(cmd, capture_output=True, text=True,
                           cwd=str(path.parent), **subprocess_args())

    if r.returncode != 0:
        return False, f"{env_type} init failed:\n{r.stderr or r.stdout or 'unknown error'}"

    # Write marker
    marker = path / ".venvstudio_env"
    try:
        import sys
        _pyver = ""
        if python:
            try:
                _rv = subprocess.run([python, "--version"], capture_output=True,
                                     text=True, timeout=5, **subprocess_args())
                _pyver = (_rv.stdout.strip() or _rv.stderr.strip()).replace("Python ", "")
            except Exception:
                pass
        if not _pyver:
            _pyver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        with open(str(marker), "w", encoding="utf-8") as f:
            json.dump({
                "type": env_type, "name": name,
                "created": datetime.datetime.now().isoformat(),
                "python": python or "",
                "python_version": _pyver,
            }, f, indent=2)
    except Exception:
        pass

    return True, f"{env_type} environment '{name}' created at {path}"


def _cmd_create(args) -> int:
    _config, vm = _managers()
    if _find_env(vm, args.name):
        print(f"Error: environment '{args.name}' already exists.")
        return 1
    etype = getattr(args, "type", "venv") or "venv"
    if etype == "venv":
        ok, msg = vm.create_venv(
            args.name,
            python_path=args.python,
            with_pip=not args.no_pip,
            system_site_packages=args.system_site_packages,
        )
    else:
        from pathlib import Path
        path = Path(vm.base_dir) / args.name
        if etype == "uv":
            ok, msg = _create_uv_env(args.name, path, args.python)
        elif etype == "poetry":
            ok, msg = _create_poetry_env(args.name, path, args.python)
        elif etype == "conda":
            ok, msg = _create_conda_env(args.name, path, args.python)
        elif etype in ("hatch", "pdm", "pixi"):
            ok, msg = _create_modern_env(args.name, path, etype, args.python)
        else:
            ok, msg = False, f"--type {etype} is not supported yet"
    print(msg)
    return 0 if ok else 1


def _cmd_delete(args) -> int:
    _config, vm = _managers()
    info = _find_env(vm, args.name)
    if not info:
        print(f"Error: environment '{args.name}' not found. Try: vs list")
        return 1
    if not args.yes:
        reply = input(f"Delete environment '{args.name}' at {info.path}? [y/N] ")
        if reply.strip().lower() not in ("y", "yes", "e", "evet"):
            print("Aborted.")
            return 1
    ok, msg = vm.delete_venv(
        args.name,
        env_path=str(info.path),
        env_type=getattr(info, "env_type", "venv") or "venv",
    )
    print(msg)
    return 0 if ok else 1


def _pip_manager_for(info):
    from pathlib import Path
    from src.core.pip_manager import PipManager
    backend_map = {"uv": "uv", "poetry": "pip", "conda": "pip", "pipx": "pip"}
    etype = getattr(info, "env_type", "venv") or "venv"
    return PipManager(Path(info.path), backend=backend_map.get(etype, "pip"))


def _cmd_packages(args) -> int:
    _config, vm = _managers()
    info = _find_env(vm, args.env)
    if not info:
        print(f"Error: environment '{args.env}' not found. Try: vs list")
        return 1
    pm = _pip_manager_for(info)
    pkgs = pm.list_packages()
    if not pkgs:
        print("(no packages)")
        return 0
    for p in pkgs:
        name = p.get("name") if isinstance(p, dict) else getattr(p, "name", str(p))
        ver = p.get("version") if isinstance(p, dict) else getattr(p, "version", "")
        print(f"{name}=={ver}" if ver else name)
    return 0


def _cmd_install(args) -> int:
    return _pkg_op(args, install=True)


def _cmd_uninstall(args) -> int:
    return _pkg_op(args, install=False)


def _pkg_op(args, install: bool) -> int:
    _config, vm = _managers()
    info = _find_env(vm, args.env)
    if not info:
        print(f"Error: environment '{args.env}' not found. Try: vs list")
        return 1

    # B32: this is the line that was missing. Before v1.6.132 the CLI
    # mentioned neither check_static nor check_removal, so the window
    # refused an install that the CLI performed in silence -- the same
    # program answering two ways depending on how it was asked.
    _rc = (_preflight_install(info, args.packages,
                              force=getattr(args, "force", False))
           if install else
           _preflight_removal(info, args.packages,
                              assume_yes=getattr(args, "yes", False),
                              force=getattr(args, "force", False)))
    if _rc:
        return _rc

    pm = _pip_manager_for(info)
    verb = "Installing" if install else "Uninstalling"
    print(f"{verb} in '{args.env}': {' '.join(args.packages)}")
    fn = pm.install_packages if install else pm.uninstall_packages
    ok, output = fn(args.packages)
    if output:
        print(output.strip())
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


def _slugify(name: str) -> str:
    """Turn a preset name like "📊 Data Science Starter" into a
    typeable slug "data-science-starter" -- strips emoji/symbols, keeps
    only alnum + spaces, lowercases, spaces -> hyphens."""
    cleaned = "".join(c for c in name if c.isalnum() or c in " -()")
    cleaned = cleaned.replace("(", "").replace(")", "")
    return "-".join(cleaned.lower().split())


def _preset_lookup(query: str):
    """Resolve a user-typed preset query (slug, or a plain-text
    fragment of the real name) to (real_name, packages). Returns
    (None, None, matches) with a list of close matches if the query is
    ambiguous or not found, so the caller can print a helpful error
    instead of silently picking the wrong preset."""
    from src.utils.constants import PRESETS
    q = query.strip().lower().replace("_", "-")
    q_nospace = q.replace(" ", "").replace("-", "")

    exact = []
    partial = []
    for name, pkgs in PRESETS.items():
        slug = _slugify(name)
        plain = "".join(c for c in name if c.isalnum()).lower()
        if q == slug or q_nospace == slug.replace("-", "") or q_nospace == plain:
            exact.append((name, pkgs))
        elif q_nospace and q_nospace in slug.replace("-", ""):
            partial.append((name, pkgs))

    if len(exact) == 1:
        return exact[0][0], exact[0][1], []
    if not exact and len(partial) == 1:
        return partial[0][0], partial[0][1], []
    # ambiguous or not found -- return candidates for a helpful message
    candidates = exact or partial
    return None, None, [n for n, _ in candidates] or list(PRESETS.keys())[:5]


def _cmd_preset(args) -> int:
    if args.preset_command == "list":
        return _cmd_preset_list(args)
    return _cmd_preset_op(args, install=(args.preset_command == "install"))


def _cmd_preset_list(args) -> int:
    from src.utils.constants import PRESETS, PRESET_DESCRIPTIONS
    for name, pkgs in PRESETS.items():
        slug = _slugify(name)
        desc = PRESET_DESCRIPTIONS.get(name, "").split(". ")[0].strip()
        print(f"{slug}")
        print(f"    {name}")
        if desc:
            print(f"    {desc}")
        print(f"    packages: {', '.join(pkgs)}")
        print()
    return 0


def _cmd_preset_op(args, install: bool) -> int:
    real_name, pkgs, candidates = _preset_lookup(args.preset)
    if real_name is None:
        print(f"Error: preset '{args.preset}' not found or ambiguous.")
        print("Did you mean one of:")
        for c in candidates:
            print(f"  {_slugify(c)}  ({c})")
        print("Try: vs preset list")
        return 1

    _config, vm = _managers()
    info = _find_env(vm, args.env)
    if not info:
        print(f"Error: environment '{args.env}' not found. Try: vs list")
        return 1

    # B32: a preset is a dozen packages at once, so it is the install
    # most worth checking before it runs.
    _rc = (_preflight_install(info, pkgs, force=getattr(args, "force", False))
           if install else
           _preflight_removal(info, pkgs,
                              assume_yes=getattr(args, "yes", False),
                              force=getattr(args, "force", False)))
    if _rc:
        return _rc

    pm = _pip_manager_for(info)
    verb = "Installing" if install else "Removing"
    print(f"{verb} preset '{real_name}' in '{args.env}' ({', '.join(pkgs)})")
    fn = pm.install_packages if install else pm.uninstall_packages
    ok, output = fn(pkgs)
    if output:
        print(output.strip())
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


# ── B187: update ───────────────────────────────────────────────────────────

# B278: the addresses live in src/utils/links.py, written once. These
# names stay, because the rest of this file and its tests use them.
# B203: PYPI_SIMPLE is a second, independently cached view of the same
# releases -- see _latest_version for why one endpoint is not enough.
from src.utils.links import (  # noqa: E402
    PYPI_JSON,
    PYPI_SIMPLE,
    GITHUB_RELEASES_LATEST as RELEASES_URL,
)


def _version_key(v: str):
    """A comparable key for "1.6.107".

    packaging.version when it is there, a digit tuple when it is not.
    NOT string order: 1.6.100 sorts before 1.6.97 as text, which is the
    whole reason the version scheme note exists in the handoff.
    """
    try:
        from packaging.version import Version
        return Version(str(v))
    except Exception:
        _parts = []
        for _p in str(v).split("."):
            _d = "".join(_c for _c in _p if _c.isdigit())
            _parts.append(int(_d) if _d else 0)
        return tuple(_parts + [0, 0, 0])[:4]


def _install_method():
    """How THIS copy was installed: (method, where, how to upgrade it).

    Bayram's rule for isnady, which holds here: a copy is updated WHERE IT
    IS. There may be a system-wide one, a per-user one and several inside
    environments, and updating one must never remove or relocate another.
    So this reports on the copy that is running, and nothing else.
    """
    import os
    import sys as _sys
    from pathlib import Path as _P

    if getattr(_sys, "frozen", False):
        # An AppImage or a .exe. pip cannot upgrade it; a new build has to
        # be downloaded, and replacing a running binary from inside itself
        # is not something to attempt.
        return "frozen", str(_P(_sys.executable)), []

    _mod = _P(__file__).resolve()
    _parts = [p.lower() for p in _mod.parts]

    if "pipx" in _parts:
        return "pipx", str(_mod), ["pipx", "upgrade", "venvstudio"]

    # B201: "is venvstudio installed anywhere?" is the wrong question.
    #
    # This asked importlib.metadata whether a distribution called
    # venvstudio exists, and answered "pip" whenever one did. Anyone who
    # has VenvStudio installed AND runs it from a checkout -- which is
    # every development machine, including Bayram's -- got told their
    # source tree was a pip install, and `vs update` offered to upgrade a
    # copy that was not the one running. Updating a copy WHERE IT IS is
    # the whole rule this function exists to follow.
    #
    # The question is whether THIS FILE is part of the installed
    # distribution, so that is what is asked: locate_file("") gives the
    # directory the distribution's files live under, and a module outside
    # it belongs to something else.
    _dist_root = None
    try:
        import importlib.metadata as _md
        _dist_root = _P(_md.distribution("venvstudio").locate_file("")).resolve()
    except Exception:
        _dist_root = None

    _is_installed_copy = False
    if _dist_root is not None:
        try:
            _mod.relative_to(_dist_root)
            _is_installed_copy = True
        except ValueError:
            _is_installed_copy = False

    if not _is_installed_copy:
        # A source checkout: there is no distribution to upgrade here, and
        # the working tree is the user's own. `git pull` is only the right
        # advice when it IS a git checkout -- a downloaded zip is not, and
        # telling someone to pull in a directory with no remote is the kind
        # of wrong instruction that sends them looking in the wrong place.
        _tree = _mod.parent.parent
        _how = ["git", "pull"] if (_tree / ".git").exists() else []
        return "source", str(_tree), _how

    # B239 (Bayram, 2026-12-04): --no-cache-dir, or pip never sees it.
    #
    # He ran `vs update` minutes after v1.6.119 went up. VenvStudio read
    # 1.6.119 from both PyPI endpoints and ran this command, and pip
    # answered
    #
    #     Requirement already satisfied: venvstudio in
    #     C:\Users\bayram\AppData\Roaming\Python\Python314\site-packages
    #     (1.6.118)
    #
    # with exit code 0. Under --upgrade, "already satisfied" means pip's
    # RESOLVER decided 1.6.118 was the newest candidate -- so pip was
    # looking at an older file list than the one VenvStudio had just read.
    #
    # It was pip's own cache. pip keeps an HTTP cache of every request it
    # makes, the index included, and serves a stored response until it
    # expires (pip docs, "Caching"). B203 already dealt with PyPI's CDN
    # caching on OUR side by asking two independently cached endpoints;
    # this is the same problem one layer further down, in the tool we then
    # hand the work to, and our no-cache headers do nothing about it.
    #
    # pip documents no way to refresh the index cache alone -- `pip cache
    # purge` clears the wheels too, and the cache layout is explicitly an
    # implementation detail. --no-cache-dir is the documented switch. It
    # costs one download of a 300 KB wheel: with pip's default
    # --upgrade-strategy of only-if-needed, PySide6 and the other
    # already-satisfied dependencies are not re-fetched.
    #
    # --disable-pip-version-check keeps pip's own "a new release of pip is
    # available" notice out of an output that is about VenvStudio.
    _cmd = [_sys.executable, "-m", "pip", "install", "--upgrade",
            "--no-cache-dir", "--disable-pip-version-check"]

    # B203: on a PEP 668 system this command does not run. Bayram's own
    # alias carries --break-system-packages because the bare command fails
    # on CachyOS, and `vs update` was printing the bare one -- the
    # instruction VenvStudio gave was one its user had already had to work
    # around by hand. The marker is what pip itself reads, so asking for it
    # is asking the same question pip will, about the same interpreter:
    # _cmd[0] is sys.executable, which is what externally_managed() looks
    # at.
    try:
        from src.utils.platform_utils import externally_managed
        if externally_managed():
            _cmd.append("--break-system-packages")
    except Exception:
        pass

    # B260. The package name goes on LAST, after every flag, and that is
    # the whole point of appending it here rather than in the list above.
    # This command is not only run -- a system-wide install prints it for
    # the user to run under sudo, and
    #
    #     pip install --upgrade ... venvstudio --break-system-packages
    #
    # is what that line looked like on an externally managed system: pip
    # accepts it, but it reads like the flag belongs to something else,
    # and it is not the form anyone would type. It also made the suite
    # environment-dependent -- the test that the package name is last
    # passed on a non-PEP-668 machine and failed on his.
    _cmd.append("venvstudio")

    # A system-wide install needs elevation, and a quiet permission error
    # part-way through an upgrade is worse than being told in advance.
    _writable = os.access(str(_mod.parent), os.W_OK)
    return ("pip" if _writable else "pip-root"), str(_mod), _cmd


def _versions_from_simple(files) -> set:
    """Every version named by a filename on the simple index.

    `venvstudio-1.6.116-py3-none-any.whl` and `venvstudio-1.6.116.tar.gz`
    both carry the version as the second hyphen-separated field; the sdist
    needs its extension taken off afterwards.

    Separate from the request so it can be tested without the network,
    which matters here: what goes wrong with version lists is the
    comparison, and that is pure.
    """
    _out = set()
    for _f in (files or []):
        _name = (_f.get("filename") if isinstance(_f, dict) else str(_f)) or ""
        _parts = _name.split("-")
        if len(_parts) < 2:
            continue
        _v = _parts[1]
        for _suffix in (".tar.gz", ".zip"):
            if _v.endswith(_suffix):
                _v = _v[: -len(_suffix)]
        if _v:
            _out.add(_v)
    return _out


def _pypi_latest_json(timeout: float):
    """(version, age_in_seconds) from the JSON API."""
    import json as _json
    import urllib.request as _ur
    _req = _ur.Request(PYPI_JSON, headers={
        "User-Agent": "VenvStudio",
        "Cache-Control": "no-cache", "Pragma": "no-cache"})
    with _ur.urlopen(_req, timeout=timeout) as _r:
        _age = _r.headers.get("Age") or "0"
        _data = _json.load(_r)
    return str(_data["info"]["version"]), int(_age) if _age.isdigit() else 0


def _pypi_latest_simple(timeout: float):
    """(version, age_in_seconds) from the simple index."""
    import json as _json
    import urllib.request as _ur
    _req = _ur.Request(PYPI_SIMPLE, headers={
        "User-Agent": "VenvStudio",
        "Accept": "application/vnd.pypi.simple.v1+json",
        "Cache-Control": "no-cache", "Pragma": "no-cache"})
    with _ur.urlopen(_req, timeout=timeout) as _r:
        _age = _r.headers.get("Age") or "0"
        _data = _json.load(_r)
    _vers = _versions_from_simple(_data.get("files"))
    if not _vers:
        return None, 0
    return max(_vers, key=_version_key), int(_age) if _age.isdigit() else 0


def _latest_version(timeout: float = 6.0):
    """The newest version PyPI will admit to, and how fresh that answer is.

    Returns (version, age_in_seconds, [(source, version, age), ...]), or
    None when PyPI cannot be reached at all. None means unknown, not "up
    to date" -- the same rule verify() follows. Being told nothing is
    better than being told you are current when the check never happened.

    B203 (Bayram, 2026-11-12). He ran `vs update`, was told he was on the
    latest version, and five minutes later a plain `pip install -U` found
    a newer one.

    It was a cache, but not his. MEASURED against pypi.org:

        /pypi/venvstudio/json   Cache-Control: max-age=900, public
        /simple/venvstudio/     Cache-Control: max-age=600, public

    PyPI asks CDNs to hold those for fifteen and ten minutes, so an answer
    can be a quarter of an hour out of date. Sending Cache-Control:
    no-cache does not reliably change that -- measured, the edge still
    served a hit -- and pip's --no-cache-dir touches only the local wheel
    cache, not this.

    So both endpoints are asked and the newer answer wins. They are cached
    separately and expire at different times, which is the whole point:
    one being stale no longer decides the outcome. The Age header comes
    back with the result so _cmd_update can say how old the answer is
    rather than implying it just looked.
    """
    _best = None
    _best_age = 0
    _sources = []
    for _label, _fn in (("the JSON API", _pypi_latest_json),
                        ("the simple index", _pypi_latest_simple)):
        try:
            _v, _age = _fn(timeout)
        except Exception:
            continue
        if not _v:
            continue
        _sources.append((_label, _v, _age))
        # _version_key, never string order: 1.6.99 sorts after 1.6.116 as
        # text, and that is exactly how a release once believed itself
        # current.
        if _best is None or _version_key(_v) > _version_key(_best):
            _best, _best_age = _v, _age
    if _best is None:
        return None
    return _best, _best_age, _sources


def _elevation_cmd():
    """How to run a command as root here, or None if we should not try.

    B217. POSIX gets sudo, which is how every package manager on the
    machine already asks: `pacman`, `apt` and `npm -g` all prompt in the
    terminal the user is standing in, and nobody finds that surprising.
    doas is accepted too, for the systems that use it.

    Windows gets None. It has no sudo by default -- Sudo for Windows is
    opt-in and recent -- and the alternative, re-launching through
    ShellExecute "runas", opens a SEPARATE elevated console whose output
    the user never sees and whose exit code never comes back. v1.6.58
    removed exactly that pattern from the Toolchain Manager for exactly
    that reason. Printing the command and letting the user run it from an
    elevated terminal is the honest answer there.
    """
    import platform as _plat
    import shutil as _sh
    if _plat.system() == "Windows":
        return None
    for _c in ("sudo", "doas"):
        _p = _sh.which(_c)
        if _p:
            return [_p]
    return None


def _run_upgrade(cmd, elevated=False) -> int:
    """Run the upgrade and say what happened."""
    import subprocess
    _full = (_elevation_cmd() or []) + list(cmd) if elevated else list(cmd)
    print()
    # No subprocess_args() here, deliberately (B251). This is the one call
    # whose output the user is meant to watch: pip's progress and its errors
    # go straight to the terminal `vs update` is already standing in, and
    # sudo needs that terminal to ask for a password in.
    _r = subprocess.run(_full)
    if _r.returncode != 0:
        print("FAILED")
    return _r.returncode


def _python_for(cmd):
    """The interpreter an upgrade command will run, or "" if it is not one.

    The pip commands are built as [sys.executable, "-m", "pip", ...], so
    the first element is the interpreter whose site-packages will change,
    and therefore the one to ask afterwards what is installed. `pipx
    upgrade` is not of that shape and gives "".
    """
    try:
        _first = str(list(cmd)[0])
    except Exception:
        return ""
    return _first if "-m" in list(cmd)[1:2] else ""


def _installed_version(python_exe, timeout: float = 25.0):
    """What `python_exe` says venvstudio's version is, or None.

    B238. Asked in a CHILD process on purpose. This one has venvstudio
    already imported, so its own APP_VERSION is the version that was
    running when it started and will not change no matter what pip just
    did. Only a fresh interpreter can answer the question being asked.
    """
    import subprocess
    if not python_exe:
        return None
    _code = ("import importlib.metadata as _m;"
             "print(_m.version('venvstudio'))")
    try:
        from src.utils.platform_utils import subprocess_args as _sa
    except Exception:
        def _sa(**kw):
            return kw
    try:
        _r = subprocess.run([python_exe, "-c", _code],
                            **_sa(capture_output=True, text=True,
                                  timeout=timeout))
    except Exception:
        return None
    if _r.returncode != 0:
        return None
    _lines = [l.strip() for l in (_r.stdout or "").splitlines() if l.strip()]
    return _lines[-1] if _lines else None


def _install_facts(method, where, cmd) -> dict:
    """Everything `vs update` should be able to say about this copy.

    B244. The old output was one line -- "Installed: pip (<path to
    cli.py>)" -- which names a source file rather than the distribution,
    the interpreter whose site-packages is about to change, or the copy
    the `vs` command will actually run afterwards. When an upgrade goes
    somewhere other than where it was expected, those three are the whole
    answer, and none of them were on screen.
    """
    import os as _os
    import shutil as _sh
    import sys as _sys
    from pathlib import Path as _P

    _py = _python_for(cmd) or _sys.executable
    _facts = {
        "python": _py,
        "python_version": "",
        "dist_version": "",
        "location": "",
        "vs_path": "",
        "shadowed": False,
    }
    try:
        _facts["python_version"] = "%d.%d.%d" % _sys.version_info[:3]
    except Exception:
        pass
    try:
        import importlib.metadata as _md
        _facts["dist_version"] = _md.version("venvstudio")
        _facts["location"] = str(
            _P(_md.distribution("venvstudio").locate_file("")).resolve())
    except Exception:
        pass
    if not _facts["location"]:
        # A source checkout has no distribution; `where` is already the
        # tree, and taking .parent of it named a directory above the one
        # the advice below tells the user to cd into.
        _facts["location"] = str(where) if where else ""

    # B245: which `vs` the shell will run after this. A per-user upgrade
    # that lands behind a system copy on PATH leaves the user upgrading
    # one thing and running another, with nothing on screen saying so.
    try:
        _w = _sh.which("vs") or _sh.which("venvstudio") or ""
        _facts["vs_path"] = _w
        if _w and _facts["location"]:
            _root = _P(_facts["location"]).parent
            try:
                _P(_w).resolve().relative_to(_root)
            except Exception:
                _facts["shadowed"] = True
    except Exception:
        pass
    return _facts


def _report_upgrade(target, before, cmd) -> int:
    """Check what is installed now and say so. Returns the exit code.

    B238 (Bayram, 2026-12-04). This is the defect he hit twice in a row:

        OK -- restart VenvStudio to use v1.6.119.
        PS> vs --version
        VenvStudio v1.6.118

    `vs update` was reporting success on pip's exit code alone. pip had
    exited 0 while printing "Requirement already satisfied" -- it upgraded
    nothing, and said so plainly in its own output -- and VenvStudio
    announced the new version anyway. An exit code says the command ran,
    not that it did the thing.

    So the version is read back, from a fresh interpreter, and the three
    outcomes are reported as three different things.
    """
    _py = _python_for(cmd)
    _now = _installed_version(_py)
    print()
    if _now is None:
        print("  Could not read the installed version back"
              + (f" from {_py}." if _py else "."))
        print("  pip reported success. Check with:  vs --version")
        return 0

    if _version_key(_now) >= _version_key(target):
        if before and _now != before:
            print(f"  Installed now:  v{_now}   (was v{before})")
        else:
            print(f"  Installed now:  v{_now}")
        print(f"  Upgraded. Restart VenvStudio to use v{_now}.")
        return 0

    # pip said nothing went wrong and nothing changed.
    print(f"  Installed now:  v{_now}  --  unchanged.")
    print()
    print("  pip exited without an error and upgraded nothing. The usual")
    print("  reasons, in the order worth checking:")
    print()
    print("   1. pip's own index cache still held the old file list. This")
    print("      command already passes --no-cache-dir, so this should not")
    print("      be it -- but if the command above was run by hand without")
    print("      that flag, that is the reason.")
    print("   2. The release is on PyPI's API but its files have not")
    print(f"      finished propagating. Wait a minute and run `vs update`")
    print("      again.")
    print("   3. Another copy of venvstudio is ahead of this one and pip")
    print("      upgraded that one. Check:")
    print(f"        {_py or 'python'} -m pip show -f venvstudio")
    print()
    print(f"  Nothing is broken -- v{(before or _now)} is still installed and")
    print("  working.")
    return 1


def _cmd_update(args) -> int:
    import subprocess
    from src.utils.constants import APP_VERSION

    _method, _where, _cmd = _install_method()
    _facts = _install_facts(_method, _where, _cmd)

    # B244: the copy, the interpreter and the command the shell resolves,
    # because those three are the answer whenever an upgrade lands
    # somewhere other than where it was expected.
    print(f"VenvStudio v{APP_VERSION}")
    print()
    print("  This copy")
    print(f"    installed by   {_method}")
    if _facts["dist_version"]:
        print(f"    distribution   venvstudio {_facts['dist_version']}")
    if _facts["location"]:
        print(f"    location       {_facts['location']}")
    if _facts["python"]:
        _pv = _facts["python_version"]
        print(f"    interpreter    {_facts['python']}"
              + (f"  (Python {_pv})" if _pv else ""))
    if _facts["vs_path"]:
        print(f"    `vs` runs      {_facts['vs_path']}")
    if _facts["shadowed"]:
        print("    note           that `vs` is NOT this installation -- "
              "another copy is ahead of it on PATH")
    print()

    _found = _latest_version()
    if _found is None:
        print("  Could not reach PyPI. Check your connection and try again.")
        return 1
    _latest, _age, _sources = _found

    # B203: say how old the answer is, per endpoint. PyPI asks CDNs to
    # cache these for up to fifteen minutes, so "Already up to date" on
    # its own can mean "nothing newer existed a quarter of an hour ago" --
    # which is what sent Bayram looking for a cache to clear.
    print("  PyPI")
    print(f"    latest         v{_latest}")
    for _l, _v, _a in _sources:
        _how = "fresh" if not _a else f"cached {_a // 60}m {_a % 60}s"
        print(f"    {_l:<18} v{_v}   {_how}")
    if not _sources:
        print("    (no endpoint answered)")
    if _age:
        print("    PyPI caches these for up to 15 minutes, so a release "
              "made since then may not show yet.")
    if len({_v for _l, _v, _a in _sources}) > 1:
        print("    The two disagree, which means one is stale. Taking the "
              "newer.")
    print()

    if _version_key(_latest) <= _version_key(APP_VERSION):
        print(f"  Already up to date (v{APP_VERSION}).")
        return 0

    print(f"  v{_latest} is available.")
    print()

    if _method == "frozen":
        print("  This is a packaged build, so pip cannot upgrade it.")
        print(f"  Download the new one: {RELEASES_URL}")
        return 0

    if _method == "source":
        print("  This is a source checkout, not an installed copy, so there")
        print("  is nothing here for pip to upgrade.")
        if _cmd:
            print(f"    cd {_where} && {' '.join(_cmd)}")
        else:
            # B201: no .git, so `git pull` would fail in a way that looks
            # like VenvStudio's fault.
            print(f"    {_where} is not a git checkout — update it")
            print("    the way you obtained it.")
        return 0

    _shown = " ".join(_cmd)
    if _method == "pip-root":
        # B217 (Bayram, 2026-12-02): "neden kendim manuel yapmam gerekiyor?"
        #
        # This used to stop here and print the command, on the reasoning
        # that a program the user did not start as root should not ask for
        # a password. That reasoning came from the GUI, where it is right:
        # a sudo prompt needs a terminal to ask in, and a GUI subprocess
        # has none -- v1.6.57 spent five numbered bugs on exactly that.
        #
        # `vs update` is not the GUI. It is already standing in a terminal,
        # which is where sudo asks, and where every other package manager
        # on the machine asks the same way. So it offers, and the user can
        # still say no and run it himself.
        _elev = _elevation_cmd()
        print("  This copy was installed system-wide, so the upgrade needs")
        print("  administrator rights:")
        # Show the bare name -- the user types 'sudo', not its path.
        import os as _os217
        _elev_name = _os217.path.basename(_elev[0]) if _elev else "sudo"
        print(f"    {_elev_name} {_shown}")
        if getattr(args, "check", False):
            return 0
        if _elev is None:
            # Windows, or no sudo/doas on PATH.
            print("\nRun that from an elevated terminal "
                  "(on Windows: 'Run as administrator').")
            return 0
        import sys as _sys217
        if not _sys217.stdin.isatty():
            # Piped or scheduled: nobody is there to type a password, and
            # sudo would either hang or fail confusingly.
            print("\nNot running it: this is not an interactive terminal.")
            return 0
        if not getattr(args, "yes", False):
            _reply = input("\nRun it now? You will be asked for your "
                           "password. [y/N] ")
            if _reply.strip().lower() not in ("y", "yes", "e", "evet"):
                print("Aborted.")
                return 1
        _rc = _run_upgrade(_cmd, elevated=True)
        if _rc != 0:
            return _rc
        # B238: pip's exit code says the command ran, not that it did the
        # thing. Read the version back.
        return _report_upgrade(_latest, _facts.get("dist_version") or APP_VERSION,
                               _cmd)

    print("  Command")
    print(f"    {_shown}")
    print()
    print("    --no-cache-dir because pip keeps its own cache of the index")
    print("    and will otherwise resolve against a file list older than")
    print("    the one just read from PyPI.")
    print()
    if getattr(args, "check", False):
        return 0
    if not getattr(args, "yes", False):
        _reply = input("Run it now? [y/N] ")
        if _reply.strip().lower() not in ("y", "yes", "e", "evet"):
            print("Aborted.")
            return 1

    _rc = _run_upgrade(_cmd)
    if _rc != 0:
        return _rc
    return _report_upgrade(_latest, _facts.get("dist_version") or APP_VERSION,
                           _cmd)


def _cmd_version(args) -> int:
    from src.utils.constants import APP_VERSION
    print(f"VenvStudio v{APP_VERSION}")
    return 0


# ──────────────────────────────────────────────────────────────────────
# B19 / B32 — the CLI catches up with the window
#
# Bayram, 2026-12-13, having asked whether the CLI already did everything:
# "tamam yap o zaman, tum komutlar hatta fazlasi olsun." It did not. It had
# ten commands covering the environment lifecycle, packages and presets --
# roughly a quarter of what the application can do -- and, worse, it went
# round the one safety layer the rest of the program is built on. Measured
# before this version: src/cli.py mentioned check_static and check_removal
# ZERO times, so `vs install tensorflow` into a Python 3.9 environment
# warned about nothing while the same install from the window was blocked.
#
# That is the half of B32 that was still open, and it is fixed first below:
# the conflict check is not a new command, it is something the existing
# commands now do.
#
# Exit codes are part of the interface for a CLI, so they are fixed:
#   0  did what was asked
#   1  the operation failed
#   2  the arguments were wrong (argparse)
#   3  refused by the conflict check -- distinct from 1 so that a script
#      can tell "this would break your environment" from "pip fell over"
# ──────────────────────────────────────────────────────────────────────

EXIT_REFUSED = 3


def _env_or_exit(name: str):
    """(venv_manager, info) for `name`, or print and return (vm, None)."""
    _config, vm = _managers()
    info = _find_env(vm, name)
    if not info:
        print(f"Error: environment '{name}' not found. Try: vs list")
    return vm, info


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


def _preflight_install(info, packages, force: bool = False) -> int:
    """The conflict check in front of every install. 0 to proceed.

    Same three layers the window uses, from the same table, so the two
    cannot disagree about whether a package belongs in an environment.
    A block is a refusal with a non-zero exit code; a warning is printed
    and the install goes ahead, because a warning that stops the command
    is a block under another name.
    """
    # The try covers the CALL and not merely the import. Written round the
    # import alone, the comment below was wrong: a check_static that raised
    # took the whole command down, so a fault in the safety net stopped the
    # install it was supposed to be advising on. A test raises on purpose.
    try:
        from src.core.conflict_resolver import check_static
        report = check_static(
            packages, python_version=_env_python_version(info),
            env_type=getattr(info, "env_type", "venv") or "venv")
    except Exception:
        return 0                      # a broken check must not block work
    if report.empty:
        return 0
    text = report.summary()
    if report.blocks and not force:
        print(text)
        print()
        print("Refused. Pass --force to install anyway.")
        return EXIT_REFUSED
    if report.blocks:
        print(text)
        print()
        print("--force given; installing anyway.")
        return 0
    print(text)
    print()
    return 0


def _preflight_removal(info, packages, assume_yes: bool = False,
                       force: bool = False) -> int:
    """The check in front of every uninstall. 0 to proceed.

    B32's other half. pip removes numpy and leaves pandas importing
    something that is gone; this reads the environment's own metadata and
    says so first. It never refuses on its own -- removing a package
    other things need may be exactly the intention -- but in a script
    (-y) it still prints what it found, so the record is in the log.
    """
    try:
        from src.core.conflict_resolver import check_removal
        report = check_removal(packages,
                               python_exe=_interpreter_path(info))
    except Exception:
        return 0                      # as above: never block on a fault
    if not report.warnings:
        return 0
    for finding in report.warnings:
        deps = finding.get("dependents") or []
        shown = ", ".join(deps[:10])
        if len(deps) > 10:
            shown += f" (+{len(deps) - 10} more)"
        print(f"{finding.get('name')}: {len(deps)} installed package(s) "
              f"need it -- {shown}")
    print()
    if assume_yes or force:
        print("Continuing (-y given).")
        return 0
    if not sys.stdin.isatty():
        print("Refused: nothing confirmed this and stdin is not a terminal.")
        print("Pass -y to remove anyway.")
        return EXIT_REFUSED
    reply = input("Remove anyway? [y/N] ").strip().lower()
    if reply not in ("y", "yes", "e", "evet"):
        print("Aborted.")
        return EXIT_REFUSED
    return 0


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


# ── environments ───────────────────────────────────────────────────────────

def _cmd_info(args) -> int:
    """One environment in detail. --json for scripts.

    The size is measured, not cached: `vs info` is asked for one
    environment on purpose, and a number that might be hours old is
    worse than a second of waiting.
    """
    vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    import os as _os
    total = 0
    try:
        for root, _dirs, files in _os.walk(str(info.path)):
            for f in files:
                try:
                    total += _os.path.getsize(_os.path.join(root, f))
                except OSError:
                    pass
    except Exception:
        total = 0
    exe = _interpreter_path(info)
    pm = _pip_manager_for(info)
    try:
        pkgs = pm.list_packages() or []
    except Exception:
        pkgs = []
    data = {
        "name": info.name,
        "type": getattr(info, "env_type", "venv") or "venv",
        "python": _env_python_version(info) or
                  (getattr(info, "python_version", "") or ""),
        "interpreter": exe,
        "path": str(info.path),
        "packages": len(pkgs),
        "size_bytes": total,
        "interpreter_present": bool(exe) and _os.path.exists(exe),
    }
    if getattr(args, "json", False):
        return _print_json(data)
    from src.core.tool_caches import human
    print(f"Name         {data['name']}")
    print(f"Type         {data['type']}")
    print(f"Python       {data['python'] or '?'}")
    print(f"Interpreter  {data['interpreter'] or '(not found)'}")
    print(f"Path         {data['path']}")
    print(f"Packages     {data['packages']}")
    print(f"Size         {human(total)}")
    if not data["interpreter_present"]:
        print()
        print("The interpreter is missing -- this environment is broken. "
              "Try: vs doctor " + info.name)
    return 0


def _cmd_clone(args) -> int:
    vm, info = _env_or_exit(args.source)
    if not info:
        return 1
    if _find_env(vm, args.target):
        print(f"Error: environment '{args.target}' already exists.")
        return 1
    print(f"Cloning '{args.source}' -> '{args.target}' ...")
    ok, msg = vm.clone_venv(
        args.source, args.target,
        callback=(lambda m: print(f"  {m}")) if args.verbose else None,
        source_path=str(info.path),
        source_type=getattr(info, "env_type", "venv") or "venv",
    )
    print(msg)
    return 0 if ok else 1


def _cmd_rename(args) -> int:
    """Folder rename by default, full rename with --full.

    The window offers both and explains the difference; so does this.
    A folder rename is instant but leaves absolute paths inside the
    environment pointing at the old name, which is fine for a venv whose
    scripts are re-generated and wrong for one with compiled console
    scripts. --full reinstalls everything into a new environment, which
    is slow and always correct.
    """
    vm, info = _env_or_exit(args.old)
    if not info:
        return 1
    if _find_env(vm, args.new):
        print(f"Error: environment '{args.new}' already exists.")
        return 1
    etype = getattr(info, "env_type", "venv") or "venv"
    if args.full:
        print(f"Full rename '{args.old}' -> '{args.new}' "
              f"(reinstalling packages) ...")
        ok, msg = vm.rename_full_venv(
            args.old, args.new,
            callback=(lambda m: print(f"  {m}")) if args.verbose else None,
            old_path=str(info.path), env_type=etype)
    else:
        ok, msg = vm.rename_venv(args.old, args.new,
                                 old_path=str(info.path), env_type=etype)
    print(msg)
    return 0 if ok else 1


def _cmd_path(args) -> int:
    """The environment's directory, and nothing else, for use in scripts."""
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    print(str(info.path))
    return 0


def _cmd_python(args) -> int:
    """The interpreter path, for an editor or a shebang."""
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    exe = _interpreter_path(info)
    if not exe:
        print("Error: no interpreter found in this environment.")
        return 1
    print(exe)
    return 0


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


def _cmd_activate(args) -> int:
    """PRINT the activation command; a child process cannot activate for
    its parent shell.

    This is the one command that deliberately does not do what it says.
    A process cannot change its parent's environment, so `vs activate`
    can only hand back the line to run -- and saying that plainly beats
    appearing to work and leaving the shell untouched. The line is
    printed on its own so it can be evaluated:

        eval "$(vs activate ml)"        bash / zsh
        vs activate ml | source         fish
        vs activate ml -s powershell | Invoke-Expression
    """
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    shell = args.shell or _guess_shell()
    entry = _ACTIVATE.get(shell)
    if not entry:
        print(f"Error: unknown shell '{shell}'. "
              f"One of: {', '.join(sorted(_ACTIVATE))}")
        return 2
    script, template = entry
    import os as _os
    bindir = _os.path.join(str(info.path),
                           "Scripts" if _os.name == "nt" else "bin")
    print(template.format(path=_os.path.join(bindir, script)))
    return 0


def _guess_shell() -> str:
    """The shell this was most likely typed into."""
    import os as _os
    if _os.name == "nt":
        return "powershell" if _os.environ.get("PSModulePath") else "cmd"
    shell = (_os.environ.get("SHELL") or "").rsplit("/", 1)[-1]
    return shell if shell in _ACTIVATE else "bash"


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


def _cmd_run(args) -> int:
    """Run a command inside an environment, exit code and all.

    This is what makes the launcher unnecessary from a terminal:

        vs run ml jupyter lab
        vs run ml python -c "import torch; print(torch.__version__)"
        vs run api uvicorn main:app --reload

    The child's exit code is returned unchanged, so `vs run` works in a
    Makefile or CI step. Output is not captured -- it goes straight to
    the terminal, which is the only way an interactive program (a REPL,
    a server with a reload loop) is usable at all.
    """
    import subprocess
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    cmd = list(args.cmd or [])
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print("Error: no command given. Example: vs run ml python -V")
        return 2
    try:
        return subprocess.call(cmd, env=_env_with_venv(info),
                               cwd=os.getcwd())
    except FileNotFoundError:
        print(f"Error: '{cmd[0]}' not found in environment '{info.name}'.")
        print(f"Try: vs install {info.name} <package>")
        return 127
    except KeyboardInterrupt:
        return 130



def _applications():
    """The launcher's application table, as the window reads it."""
    from src.utils.data_files import load_applications
    return load_applications()


def _find_application(query):
    """One application by name or by the package it installs.

    Matched case-insensitively and by prefix, so `vs launch ml jupyter`
    is enough when only one application starts with it. An ambiguous
    query lists the candidates rather than picking one -- guessing which
    of JupyterLab and Jupyter Notebook was meant is not a thing to guess.
    """
    from src.core.conflict_resolver import normalise
    needle = (query or "").strip().lower()
    if not needle:
        return None, []
    apps = _applications()
    exact = [a for a in apps
             if a["name"].lower() == needle
             or normalise(a.get("package", "")) == normalise(needle)
             or a.get("icon_key", "").lower() == needle]
    if len(exact) == 1:
        return exact[0], []
    partial = [a for a in apps if needle in a["name"].lower()
               or needle in a.get("package", "").lower()]
    if len(partial) == 1:
        return partial[0], []
    return None, exact or partial



def _has_package(info, package) -> bool:
    """Is this distribution installed in the environment?

    Names are compared PEP 503 style, so jupyter_core and jupyter-core
    are the same package -- which is the comparison the conflict rules
    use and the one pip itself means.
    """
    from src.core.conflict_resolver import normalise
    try:
        pm = _pip_manager_for(info)
        installed = pm.list_packages() or []
    except Exception:
        # A listing that fails is not proof of absence. Let the launch go
        # ahead and let the real error speak.
        return True
    wanted = normalise(package)
    for item in installed:
        name = (item.get("name") if isinstance(item, dict)
                else getattr(item, "name", str(item)))
        if normalise(name or "") == wanted:
            return True
    return False

def _cmd_launch(args) -> int:
    """Start a launcher application from the terminal.

        vs launch ml jupyterlab
        vs launch ml orange3
        vs launch --list

    B279. This could not exist until B275: the table of 45 applications
    was an 830-line literal inside _create_launcher_tab() in
    src/gui/launcher_ui.py, and a command-line tool cannot import the
    body of a method that builds Qt widgets. It is applications.json now
    and both sides read it.

    The gates are the window's gates, not a second set written here.
    max_python blocks, min_python asks, env_types decides whether the
    application runs in this kind of environment at all, and the working
    directory comes from src/core/launch_plan.py -- the same function the
    Launch button calls, which is why `vs launch ml jupyterlab` starts in
    the folder the setting says rather than wherever the terminal was.
    """
    import subprocess

    apps = _applications()
    if getattr(args, "list", False) or not args.app:
        wanted = (args.env or "").strip()
        info = None
        if wanted:
            _vm, info = _env_or_exit(wanted)
            if not info:
                return 1
        rows = []
        for app in apps:
            if app.get("system_app"):
                continue
            rows.append((app["name"], app.get("package", ""),
                         ", ".join(app.get("env_types") or [])))
        if getattr(args, "json", False):
            return _print_json([{"name": n, "package": p, "env_types": e.split(", ") if e else []}
                                for n, p, e in rows])
        width = max((len(n) for n, _, _ in rows), default=0)
        for name, package, env_types in rows:
            print(f"  {name:<{width}}  {package}")
        print()
        print(f"{len(rows)} application(s). Start one with: vs launch ENV NAME")
        return 0

    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1

    app, candidates = _find_application(args.app)
    if app is None:
        if candidates:
            print(f"'{args.app}' matches more than one application:")
            for c in candidates:
                print(f"  {c['name']}")
            print("Use the full name.")
            return 2
        print(f"Error: no application called '{args.app}'.")
        print("See them all with: vs launch --list")
        return 2

    if app.get("system_app"):
        print(f"{app['name']} is not installed with pip; VenvStudio only "
              f"finds it on your system.")
        url = app.get("download_url")
        if url:
            print(f"Get it from {url}")
        return 1

    # The same three gates the card applies, in the same order.
    env_types = [e.lower() for e in (app.get("env_types") or [])]
    kind = (getattr(info, "env_type", "") or "venv").lower()
    if env_types and kind not in env_types:
        print(f"{app['name']} does not run in a {kind} environment "
              f"(it wants: {', '.join(env_types)}).")
        return EXIT_REFUSED

    from src.core.conflict_resolver import _py_tuple
    version = _env_python_version(info)
    ceiling = app.get("max_python")
    if version and ceiling and _py_tuple(version) > _py_tuple(ceiling):
        print(f"{app['name']} needs Python {ceiling} or older; "
              f"'{info.name}' is {version}.")
        return EXIT_REFUSED

    floor = app.get("min_python")
    if version and floor and _py_tuple(version) < _py_tuple(floor):
        # B274: a floor asks, it does not refuse. pip resolves to an
        # older release, which usually works and sometimes does not.
        print(f"{app['name']} wants Python {floor} or newer; "
              f"'{info.name}' is {version}.")
        if not getattr(args, "yes", False):
            if not sys.stdin.isatty():
                # The rule the removal path uses: an empty stdin is not a
                # yes, and taking it for one is how a script starts
                # something its user would have declined.
                print("Refusing without a terminal to ask at. Pass -y to go ahead.")
                return EXIT_REFUSED
            if input("Start it anyway? [y/N] ").strip().lower() not in ("y", "yes"):
                return EXIT_REFUSED

    # Say it plainly rather than letting the interpreter say it. Without
    # this the user gets "No module named jupyter" from Python itself,
    # which is true, unhelpful, and not what the card says when the same
    # application is not installed.
    package = app.get("package", "")
    if package and not _has_package(info, package):
        print(f"{app['name']} is not installed in '{info.name}'.")
        print(f"Install it with: vs install {info.name} {package}")
        return 1

    from src.core.launch_plan import resolve_launch_workdir
    from src.core.config_manager import ConfigManager
    try:
        settings = ConfigManager().config
    except Exception:
        settings = {}
    workdir, app = resolve_launch_workdir(settings, info.path, app,
                                          no_browser=False)

    cmd = [_interpreter_path(info)] + [str(c) for c in app.get("command") or []]
    if not app.get("command"):
        print(f"Error: {app['name']} declares no command to run.")
        return 1

    print(f"{app['name']}  --  {' '.join(cmd[1:])}")
    if workdir:
        print(f"working directory: {workdir}")
    try:
        return subprocess.call(cmd, env=_env_with_venv(info),
                               cwd=workdir or os.getcwd())
    except FileNotFoundError:
        print(f"Error: {app['name']} is not installed in '{info.name}'.")
        print(f"Install it with: vs install {info.name} {app.get('package', '')}")
        return 127
    except KeyboardInterrupt:
        return 130


# ── packages ───────────────────────────────────────────────────────────────

def _cmd_outdated(args) -> int:
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    pm = _pip_manager_for(info)
    rows = pm.list_outdated() or []
    data = []
    for p in rows:
        name = p.get("name") if isinstance(p, dict) else getattr(p, "name", "")
        cur = (p.get("version") if isinstance(p, dict)
               else getattr(p, "version", "")) or ""
        latest = (p.get("latest_version") if isinstance(p, dict)
                  else getattr(p, "latest_version", "")) or ""
        data.append({"name": name, "version": cur, "latest": latest})
    if getattr(args, "json", False):
        return _print_json(data)
    if not data:
        print("Everything is up to date.")
        return 0
    w = max(len(r["name"]) for r in data) + 2
    print(f"{'PACKAGE':<{w}}{'INSTALLED':<14}LATEST")
    for r in data:
        print(f"{r['name']:<{w}}{r['version']:<14}{r['latest']}")
    print()
    print(f"{len(data)} package(s) can be upgraded. "
          f"Try: vs upgrade {info.name} --all")
    return 0


def _cmd_upgrade(args) -> int:
    """Upgrade named packages, or every outdated one with --all."""
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    pm = _pip_manager_for(info)
    targets = list(args.packages or [])
    if args.all:
        rows = pm.list_outdated() or []
        targets = [(p.get("name") if isinstance(p, dict)
                    else getattr(p, "name", "")) for p in rows]
        targets = [t for t in targets if t]
        if not targets:
            print("Everything is up to date.")
            return 0
    if not targets:
        print("Error: name a package, or pass --all.")
        return 2

    rc = _preflight_install(info, targets, force=args.force)
    if rc:
        return rc
    print(f"Upgrading in '{info.name}': {' '.join(targets)}")
    ok, output = pm.install_packages(targets, upgrade=True)
    if output:
        print(output.strip())
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


def _cmd_freeze(args) -> int:
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    text = _pip_manager_for(info).freeze() or ""
    if not args.output:
        print(text.strip())
        return 0
    try:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text.strip() + "\n")
    except OSError as exc:
        print(f"Error: {exc}")
        return 1
    print(f"Wrote {args.output}")
    return 0


def _cmd_export(args) -> int:
    """Every format the window exports, from the same text generators.

    src/core/env_export_text.py holds the text; the window adds a file
    dialog and this adds a path. Two formats write more than one file --
    a Dockerfile needs its requirements.txt beside it -- so what will be
    written is printed before it is.
    """
    from pathlib import Path
    from src.core import env_export_text as ex

    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    pm = _pip_manager_for(info)
    freeze = pm.freeze() or ""
    if not freeze.strip() and args.format != "json":
        print(f"'{info.name}' has no packages installed; nothing to export.")
        return 1
    py_ver = _env_python_version(info) or "3.12"

    text = ex.render(args.format, info.name, freeze, py_ver)
    if not args.output:
        print(text, end="")
        return 0

    out = Path(args.output)
    if out.is_dir():
        out = out / ex.DEFAULT_NAME[args.format]
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        written = [str(out)]
        for extra in ex.EXTRA_FILES.get(args.format, ()):
            side = out.parent / extra
            side.write_text(ex.render_extra(args.format, extra, freeze, py_ver),
                            encoding="utf-8")
            written.append(str(side))
    except OSError as exc:
        print(f"Error: {exc}")
        return 1
    for path in written:
        print(f"Wrote {path}")
    if args.format == "dockerfile":
        print()
        print(f"Build it with: docker build -t {info.name} {out.parent}")
    return 0


def _cmd_import(args) -> int:
    """Install from a requirements file. B35's first half, from the CLI.

    The conflict check runs over the file's contents first, so a
    requirements.txt that cannot work in this environment is refused
    before pip spends five minutes finding out.
    """
    from pathlib import Path
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: no such file: {args.file}")
        return 1
    wanted = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "-")):
            wanted.append(line)
    if not wanted:
        print("Nothing to install: the file lists no packages.")
        return 0
    print(f"{len(wanted)} package(s) from {path}")
    rc = _preflight_install(info, wanted, force=args.force)
    if rc:
        return rc
    ok, msg = _pip_manager_for(info).import_requirements(
        path, callback=(lambda m: print(f"  {m}")) if args.verbose else None)
    print(msg)
    return 0 if ok else 1


def _cmd_check(args) -> int:
    """Run the Conflict Manager without installing anything.

    With package names it answers "would these work here"; with none it
    checks what is already installed, which is how a problem that
    arrived with a newer Python gets found.
    """
    from src.core.conflict_resolver import check_static
    _vm, info = _env_or_exit(args.env)
    if not info:
        return 1
    names = list(args.packages or [])
    source = "requested"
    if not names:
        source = "installed"
        for p in (_pip_manager_for(info).list_packages() or []):
            name = (p.get("name") if isinstance(p, dict)
                    else getattr(p, "name", ""))
            if name:
                names.append(name)
    if not names:
        print("Nothing to check.")
        return 0
    py_ver = _env_python_version(info)
    report = check_static(names, python_version=py_ver,
                          env_type=getattr(info, "env_type", "venv") or "venv")
    if getattr(args, "json", False):
        return _print_json({
            "environment": info.name, "python": py_ver, "checked": source,
            "count": len(names),
            "blocks": report.blocks, "warnings": report.warnings,
        })
    print(f"{len(names)} {source} package(s), Python {py_ver or '?'}, "
          f"{getattr(info, 'env_type', 'venv') or 'venv'}")
    if report.empty:
        print("No conflicts found.")
        return 0
    print()
    print(report.summary())
    return EXIT_REFUSED if report.blocks else 0


# ── the catalogue ──────────────────────────────────────────────────────────

def _catalog_rows():
    """[(category, package, description)] over the whole catalogue.

    PACKAGE_CATALOG is {category: {"icon": str, "packages": [{"name",
    "desc"}, ...]}} -- read once here so that three commands do not each
    make their own assumption about the shape and two of them get it
    wrong. The category name carries its own emoji, which is why the
    "icon" key is not used for display.
    """
    from src.utils.constants import PACKAGE_CATALOG
    rows = []
    for category, entry in PACKAGE_CATALOG.items():
        for pkg in (entry or {}).get("packages", []) or []:
            rows.append((category, pkg.get("name", ""),
                         pkg.get("desc", "")))
    return [r for r in rows if r[1]]


def _catalog_counts():
    """{category: package count}, in the catalogue's own order."""
    from src.utils.constants import PACKAGE_CATALOG
    return {category: len((entry or {}).get("packages", []) or [])
            for category, entry in PACKAGE_CATALOG.items()}


def _cmd_search(args) -> int:
    """Search the catalogue by name, description or category.

    Not PyPI: this is the 535-package catalogue the window shows, which
    is curated and has a description per package. `vs show` falls back to
    PyPI for anything outside it.
    """
    query = (args.query or "").strip().lower()
    if not query:
        print("Error: nothing to search for.")
        return 2
    hits = [(c, n, d) for c, n, d in _catalog_rows()
            if query in n.lower() or query in (d or "").lower()
            or query in c.lower()]
    if getattr(args, "json", False):
        return _print_json([{"category": c, "name": n, "description": d}
                            for c, n, d in hits])
    if not hits:
        print(f"Nothing in the catalogue matches '{args.query}'.")
        return 1
    width = max(len(n) for _c, n, _d in hits) + 2
    for category, name, desc in sorted(hits, key=lambda r: (r[1], r[0])):
        print(f"{name:<{width}}{(desc or '')[:60]}")
        print(f"{'':<{width}}{category}")
    print()
    print(f"{len(hits)} match(es).")
    return 0


def _cmd_catalog(args) -> int:
    """Browse the catalogue: categories, or one category's packages."""
    counts = _catalog_counts()
    if args.categories:
        if getattr(args, "json", False):
            return _print_json(counts)
        for category, total in counts.items():
            print(f"{total:>4}  {category}")
        print()
        print(f"{len(counts)} categories, {sum(counts.values())} packages.")
        return 0

    if args.category:
        wanted = args.category.strip().lower()
        rows = [r for r in _catalog_rows() if wanted in r[0].lower()]
        if not rows:
            print(f"No category matches '{args.category}'. "
                  f"Try: vs catalog --categories")
            return 1
        shown = None
        for category, name, desc in rows:
            if category != shown:
                if shown is not None:
                    print()
                print(category)
                shown = category
            print(f"    {name:<24}{(desc or '')[:50]}")
        return 0

    rows = _catalog_rows()
    if getattr(args, "json", False):
        return _print_json([{"category": c, "name": n, "description": d}
                            for c, n, d in rows])
    for category, name, desc in rows:
        print(f"{name:<24}{(desc or '')[:50]}")
    print()
    print(f"{len(rows)} packages. Narrow it down with: "
          f"vs catalog --category NAME")
    return 0


def _cmd_show(args) -> int:
    """What is known about one package: the catalogue, the rules, and
    where it is installed.

    The three answers a person actually wants before installing
    something, in one place -- and the conflict rule is the one the
    window would apply, not a guess.
    """
    name = args.package.strip()
    key = name.lower().replace("_", "-")
    catalog = [(c, n, d) for c, n, d in _catalog_rows()
               if n.lower().replace("_", "-") == key]

    from src.utils.constants import CONFLICT_RULES, CONFLICT_RULES_ALIASES
    rule_key = CONFLICT_RULES_ALIASES.get(key, key)
    rule = CONFLICT_RULES.get(rule_key)

    _config, vm = _managers()
    installed = []
    for info in vm.list_venvs_fast(skip_calc=True):
        try:
            for p in (_pip_manager_for(info).list_packages() or []):
                pname = (p.get("name") if isinstance(p, dict)
                         else getattr(p, "name", ""))
                if (pname or "").lower().replace("_", "-") == key:
                    ver = (p.get("version") if isinstance(p, dict)
                           else getattr(p, "version", "")) or ""
                    installed.append({"env": info.name, "version": ver})
                    break
        except Exception:
            continue

    if getattr(args, "json", False):
        return _print_json({
            "name": name,
            "catalog": [{"category": c, "description": d}
                        for c, _n, d in catalog],
            "rule": rule,
            "installed": installed,
        })

    print(name)
    if catalog:
        for category, _n, desc in catalog:
            print(f"  category     {category}")
            if desc:
                print(f"  description  {desc}")
    else:
        print("  (not in the VenvStudio catalogue)")
    if rule:
        print(f"  rule         {rule.get('category', '')}")
        for field in ("min_python", "max_python", "latest_python"):
            if rule.get(field):
                print(f"  {field:<12} {rule[field]}")
        if rule.get("blocked_envs"):
            print(f"  blocked in   {', '.join(rule['blocked_envs'])}")
        if rule.get("alternative"):
            print(f"  instead use  {rule['alternative']}")
        if rule.get("note"):
            print(f"  note         {rule['note']}")
    if installed:
        print("  installed in")
        for row in installed:
            print(f"      {row['env']:<20}{row['version']}")
    else:
        print("  installed in (none of your environments)")
    return 0


# ── the machine this runs on ───────────────────────────────────────────────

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


def _cmd_tools(args) -> int:
    """Which environment tools are installed, where, and what version."""
    import shutil
    import subprocess
    rows = []
    for tool in MANAGED_TOOLS:
        path = shutil.which(tool) or ""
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


def _json_text(value) -> str:
    import json
    return json.dumps(value, indent=2, ensure_ascii=False, default=str)


def _cmd_gui(args) -> int:
    """Start the window from the CLI.

    `vs` with no arguments already does this; `vs gui` exists so that a
    shortcut, a .desktop file or a script can be explicit about it
    instead of relying on the absence of arguments.
    """
    import subprocess
    exe = sys.executable
    if getattr(sys, "frozen", False):
        cmd = [exe]
    else:
        cmd = [exe, "-m", "src.main"]
    try:
        if args.wait:
            return subprocess.call(cmd)
        subprocess.Popen(cmd, **subprocess_args())
        print("VenvStudio is starting.")
        return 0
    except Exception as exc:
        print(f"Error: could not start the GUI: {exc}")
        return 1


# ──────────────────────────────────────────────────────────────────────
# F54 (completion half): `vs completion <shell>`
# ──────────────────────────────────────────────────────────────────────

PRESET_SUB = ("list", "install", "remove")
CONFIG_SUB = ("list", "get", "set")
GLOBAL_FLAGS = ("--help", "--version", "--verbose", "--quiet")
EXPORT_FORMATS = ("requirements", "dockerfile", "compose", "pyproject",
                  "conda", "json")

COMPLETION_SHELLS = ("bash", "zsh", "fish")


def completion_script(shell: str) -> str:
    """The completion script for `shell`, as text.

    Hand-written rather than argcomplete, because argcomplete is a runtime
    dependency that would be installed for every user to serve the few who
    wire up completion -- and it has to be activated per shell anyway, so
    it buys no convenience here.

    Scope is deliberately the command tree and the global flags: those are
    fixed and can be completed with no work at all. Environment names are
    NOT completed. Doing that means running VenvStudio on every Tab, and a
    shell that pauses to scan ~/.cache/pypoetry before drawing the next
    character is worse than one that completes a little less. The help text
    says so rather than leaving the gap to be discovered.
    """
    _cmds = " ".join(COMMANDS)
    _flags = " ".join(GLOBAL_FLAGS)
    _pre = " ".join(PRESET_SUB)
    _cfg = " ".join(CONFIG_SUB)
    _fmts = " ".join(EXPORT_FORMATS)

    if shell == "bash":
        return f"""# VenvStudio completion for bash.
# Install:  vs completion bash > ~/.local/share/bash-completion/completions/vs
_venvstudio_complete() {{
    local cur prev
    cur="${{COMP_WORDS[COMP_CWORD]}}"
    prev="${{COMP_WORDS[COMP_CWORD-1]}}"
    if [ "$prev" = "preset" ]; then
        COMPREPLY=( $(compgen -W "{_pre}" -- "$cur") )
        return
    fi
    if [ "$prev" = "config" ]; then
        COMPREPLY=( $(compgen -W "{_cfg}" -- "$cur") )
        return
    fi
    if [ "$prev" = "-f" ] || [ "$prev" = "--format" ]; then
        COMPREPLY=( $(compgen -W "{_fmts}" -- "$cur") )
        return
    fi
    if [ "$COMP_CWORD" -eq 1 ]; then
        COMPREPLY=( $(compgen -W "{_cmds} {_flags}" -- "$cur") )
        return
    fi
    COMPREPLY=( $(compgen -W "{_flags}" -- "$cur") )
}}
complete -F _venvstudio_complete vs
complete -F _venvstudio_complete venvstudio
"""

    if shell == "zsh":
        return f"""#compdef vs venvstudio
# VenvStudio completion for zsh.
# Install:  vs completion zsh > ~/.zfunc/_vs    (with ~/.zfunc on $fpath)
_venvstudio() {{
    local -a cmds
    cmds=({_cmds})
    if (( CURRENT == 2 )); then
        _describe 'command' cmds
        _arguments '*:flag:({_flags})'
        return
    fi
    if [[ "${{words[2]}}" == "preset" ]] && (( CURRENT == 3 )); then
        local -a sub
        sub=({_pre})
        _describe 'preset command' sub
        return
    fi
    if [[ "${{words[2]}}" == "config" ]] && (( CURRENT == 3 )); then
        local -a sub
        sub=({_cfg})
        _describe 'config command' sub
        return
    fi
    if [[ "${{words[CURRENT-1]}}" == "-f" || "${{words[CURRENT-1]}}" == "--format" ]]; then
        local -a fmts
        fmts=({_fmts})
        _describe 'format' fmts
        return
    fi
    _arguments '*:flag:({_flags})'
}}
compdef _venvstudio vs
compdef _venvstudio venvstudio
"""

    if shell == "fish":
        _lines = ["# VenvStudio completion for fish.",
                  "# Install:  vs completion fish > ~/.config/fish/completions/vs.fish"]
        for _bin in ("vs", "venvstudio"):
            _lines.append(f"complete -c {_bin} -f")
            for _c in COMMANDS:
                _lines.append(
                    f"complete -c {_bin} -n '__fish_use_subcommand' "
                    f"-a '{_c}'")
            for _p in PRESET_SUB:
                _lines.append(
                    f"complete -c {_bin} -n '__fish_seen_subcommand_from "
                    f"preset' -a '{_p}'")
            for _c in CONFIG_SUB:
                _lines.append(
                    f"complete -c {_bin} -n '__fish_seen_subcommand_from "
                    f"config' -a '{_c}'")
            _lines.append(
                f"complete -c {_bin} -n '__fish_seen_subcommand_from export' "
                f"-s f -l format -a '{' '.join(EXPORT_FORMATS)}'")
            for _f in GLOBAL_FLAGS:
                _lines.append(
                    f"complete -c {_bin} -l '{_f.lstrip(chr(45))}'")
        return "\n".join(_lines) + "\n"

    raise ValueError(f"unknown shell: {shell}")


def _cmd_completion(args) -> int:
    try:
        print(completion_script(args.shell), end="")
    except ValueError as _e:
        print(str(_e), file=sys.stderr)
        return 2
    return 0


def run_cli(argv=None) -> int:
    """Parse arguments and run the requested subcommand. Returns exit code."""
    # B280. On Windows, Python encodes stdout with the console code page --
    # cp1252 on the GitHub runners and on most machines in Turkey and western
    # Europe. The catalogue's 39 category names are emoji and 21 application
    # descriptions are non-ASCII, so `vs catalog --json`, `vs catalog
    # --categories`, `vs search`, `vs search --json`, `vs show` and
    # `vs show --json` all died outright:
    #
    #     UnicodeEncodeError: 'charmap' codec can't encode character
    #     '\U0001f52c' in position 25: character maps to <undefined>
    #
    # Six ordinary commands, a crash rather than a garbled line, for every
    # Windows user and not only in CI. It never showed on Linux or macOS
    # because the same code path is UTF-8 there, and it never showed in the
    # Windows job either until B277 started comparing `catalog --json`
    # instead of `check` alone. The red job was the messenger.
    #
    # What a command-line tool writes is UTF-8 whatever the console happens
    # to be set to: a pipe then receives correct bytes, and a terminal that
    # cannot draw an emoji is the terminal's problem, not a reason to abort
    # halfway through valid JSON. errors stays strict on purpose -- quietly
    # replacing characters would hide exactly this class of fault.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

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
            "THIS MACHINE\n"
            "  vs pythons                        Interpreters found\n"
            "  vs tools                          uv, poetry, pdm, hatch, pixi,\n"
            "                                     micromamba, pipx, conda\n"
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

    sub.add_parser("list", help="List all environments").set_defaults(func=_cmd_list)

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

    # F54: shell completion. The command tree and the global flags only --
    # see completion_script for why environment names are left out.
    p = sub.add_parser("completion",
                       help="Print a shell completion script (bash/zsh/fish)")
    p.add_argument("shell", choices=list(COMPLETION_SHELLS))
    p.set_defaults(func=_cmd_completion)

    # An unrecognised argument used to produce argparse's terse two-line
    # error. Bayram asked for the command list in that case, so the user can
    # see what IS available instead of having to run `vs -h` as a second step.
    #
    # B227 (Bayram, 2026-12-04): and for the SUBCOMMANDS too.
    #
    # Setting parser.error replaced the method on the top-level parser only.
    # Every subcommand is its own ArgumentParser with its own error method,
    # so `vs install` with the arguments missing still answered
    #
    #     usage: vs install [-h] env packages [packages ...]
    #     vs install: error: the following arguments are required: env, packages
    #
    # while `vs blah` printed the full help. Same program, same kind of
    # mistake, two different answers -- and the terse one does not say what
    # `env` is or give an example to copy.
    #
    # Each parser prints ITS OWN help, which is the useful one: the help for
    # `vs install` is about installing, not a list of every command.
    def _make_error(_p):
        def _error(message, _p=_p):
            _prog = getattr(_p, "prog", "vs")
            sys.stderr.write(f"{_prog}: error: {message}\n\n")
            _p.print_help(sys.stderr)
            sys.exit(2)
        return _error

    def _apply_error(_p):
        _p.error = _make_error(_p)
        for _act in getattr(_p, "_actions", []):
            # A subparsers action holds the parser for each command, and a
            # command with sub-commands of its own (`vs preset install`)
            # nests one more level -- hence the recursion.
            # `choices` is on every action: None on most, a LIST on an
            # argument with a fixed set of values (`-t/--type`), and a dict
            # of name -> parser only on a subparsers action. The dict check
            # is what tells those three apart.
            _choices = getattr(_act, "choices", None)
            if not isinstance(_choices, dict):
                continue
            for _sub in _choices.values():
                if hasattr(_sub, "print_help"):
                    _apply_error(_sub)

    _apply_error(parser)

    _argv = _normalize_argv(list(argv or sys.argv))
    args = parser.parse_args(_argv[1:])

    # F135. The logger decides what the console gets by reading these when it
    # configures itself, so they have to be in the environment BEFORE the
    # command runs and not merely parsed. Setting the same variables the
    # environment already understands means one rule, not two: a flag and an
    # exported variable cannot now disagree about what verbose means.
    if getattr(args, "verbose", False):
        os.environ["VENVSTUDIO_DEBUG"] = "1"
        os.environ.pop("VENVSTUDIO_QUIET", None)
    elif getattr(args, "quiet", False):
        os.environ["VENVSTUDIO_QUIET"] = "1"
        os.environ.pop("VENVSTUDIO_DEBUG", None)

    def _silence_stdout():
        """Point stdout at the void so nothing else tries to write to a
        pipe nobody is reading."""
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except Exception:
            pass
        try:
            sys.stdout.flush()
        except Exception:
            pass

    try:
        code = args.func(args)
    except KeyboardInterrupt:
        print("\nAborted.")
        return 130
    except BrokenPipeError:
        _silence_stdout()
        return 0

    # B277. `vs catalog --json | head` closes the pipe once head has its
    # ten lines, and this printed a BrokenPipeError traceback on the way
    # out for doing something completely ordinary.
    #
    # Catching it around the command is not enough, and that is the whole
    # point of this flush. print() writes into a buffer, so on Python 3.14
    # the write often succeeds and the pipe is only found to be closed
    # when the INTERPRETER flushes stdout during shutdown -- reported as
    # "Exception ignored while flushing sys.stdout", from a place no
    # except clause can reach. Flushing here moves that failure somewhere
    # it can be caught, and pointing stdout at the void afterwards leaves
    # the interpreter's own flush with nothing to fail on.
    try:
        sys.stdout.flush()
    except BrokenPipeError:
        _silence_stdout()
        return 0
    except Exception:
        pass
    return code
