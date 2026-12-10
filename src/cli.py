"""VenvStudio - Command Line Interface

Qt-free CLI over the same core the GUI uses (VenvManager / PipManager).
Dispatched from src.main:main when subcommand arguments are present, so it
works identically for `pip install venvstudio` and frozen builds
(AppImage / .exe launched with arguments). Both `vs` and `venvstudio`
install as entry points and behave identically -- `vs` is just shorter.

Usage examples:
    vs list
    vs create ml
    vs create fast --python /usr/bin/python3.12
    vs create web --type uv
    vs create api --type poetry --python /usr/bin/python3.12
    vs create cnd --type conda --python 3.13
    vs packages ml
    vs install ml numpy pandas
    vs uninstall ml numpy
    vs preset list
    vs preset install data-science-starter ml
    vs preset remove llm-app-starter ml
    vs delete ml -y
    vs update
    vs update --check
    vs version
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

COMMANDS = ("list", "create", "delete", "packages", "install", "uninstall",
            "preset", "update", "version")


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

PYPI_JSON = "https://pypi.org/pypi/venvstudio/json"
# B203: a second, independently cached view of the same releases. See
# _latest_version for why one endpoint is not enough.
PYPI_SIMPLE = "https://pypi.org/simple/venvstudio/"
RELEASES_URL = "https://github.com/bayramkotan/VenvStudio/releases/latest"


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
# F54 (completion half): `vs completion <shell>`
# ──────────────────────────────────────────────────────────────────────

COMMANDS = ("list", "create", "delete", "packages", "install", "uninstall",
            "preset", "update", "version", "completion")
PRESET_SUB = ("list", "install", "remove")
GLOBAL_FLAGS = ("--help", "--version", "--verbose", "--quiet")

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
    from src.utils.constants import APP_VERSION
    parser = argparse.ArgumentParser(
        prog="vs",
        description="VenvStudio CLI — manage Python environments without the GUI.",
        epilog=(
            "Examples:\n"
            "  vs                                Launch GUI\n"
            "  vs list                           List all environments\n"
            "  vs create NAME                    Create a plain venv\n"
            "  vs create NAME -t uv              Create a uv-managed venv\n"
            "  vs create NAME -t poetry --python PATH\n"
            "                                     Create a Poetry-managed venv\n"
            "  vs create NAME -t conda --python 3.13\n"
            "                                     Create a conda-managed venv\n"
            "  vs delete NAME [-y]               Delete an environment\n"
            "  vs packages ENV                   List packages in an environment\n"
            "  vs install ENV PKG [PKG ...]      Install packages\n"
            "  vs uninstall ENV PKG [PKG ...]    Uninstall packages\n"
            "  vs preset list                    List all presets\n"
            "  vs preset install NAME ENV        Install a preset into ENV\n"
            "  vs preset remove NAME ENV         Remove a preset from ENV\n"
            "  vs update                         Check for a newer version and install it\n"
            "  vs update --check                 Only report what is available\n"
            "  vs version                        Show version\n"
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
    p.set_defaults(func=_cmd_install)

    p = sub.add_parser("uninstall", help="Uninstall packages from an environment")
    p.add_argument("env")
    p.add_argument("packages", nargs="+")
    p.set_defaults(func=_cmd_uninstall)

    p = sub.add_parser("preset", help="List, install, or remove a preset (works with any env type)")
    preset_sub = p.add_subparsers(dest="preset_command", required=True)
    preset_sub.add_parser("list", help="List all available presets")
    pp = preset_sub.add_parser("install", help="Install a preset's packages into an environment")
    pp.add_argument("preset", help="Preset name or slug, e.g. data-science-starter")
    pp.add_argument("env")
    pp = preset_sub.add_parser("remove", help="Uninstall a preset's packages from an environment")
    pp.add_argument("preset", help="Preset name or slug, e.g. data-science-starter")
    pp.add_argument("env")
    p.set_defaults(func=_cmd_preset)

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

    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\nAborted.")
        return 130
