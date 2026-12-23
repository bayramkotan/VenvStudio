"""What a project is: its tool, its environment, its commands. No Qt.

Moved out of src/gui/projects_page.py, where `vs project` could not reach it.
The Projects page and the command line are both readers of this module.
"""

import os
from pathlib import Path

from src.utils.logger import get_logger

_log = get_logger("venvstudio.projects")

# Where to look when scanning. Deliberately shallow: a full-disk walk would
# take minutes and turn up every vendored dependency on the machine.
_SCAN_DEPTH = 3


def detect_tool(project_dir) -> str:
    """Which tool manages this project, read from its own files.

    Returns "uv", "poetry", "hatch", "pdm", "pixi" or "" when the directory
    holds a pyproject.toml that names none of them (a plain setuptools project,
    say -- still a project, just not one of ours to drive).
    """
    d = Path(project_dir)
    if (d / "pixi.toml").is_file():
        return "pixi"

    pp = d / "pyproject.toml"
    if not pp.is_file():
        return ""
    try:
        text = pp.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""

    # Order matters: a [tool.poetry] section is decisive, while [tool.uv] can
    # appear alongside others, so the more specific markers are tested first.
    for marker, tool in (
        ("[tool.poetry]", "poetry"),
        ("[tool.pdm", "pdm"),
        ("[tool.hatch", "hatch"),
        ("[tool.pixi", "pixi"),
        ("[tool.uv", "uv"),
    ):
        if marker in text:
            return tool

    # uv leaves no [tool.uv] section, so it needs its own test -- and the
    # marker depends on HOW the project was created.
    #
    # `uv init --package` / `--lib` write a build backend:
    #
    #     [build-system]
    #     requires = ["uv_build>=0.12.5,<0.13.0"]
    #     build-backend = "uv_build"
    #
    # `uv init --app` writes NONE of that. Bayram's test-uv project is the
    # whole file, and there is not one occurrence of the word uv in it:
    #
    #     [project]
    #     name = "test-uv"
    #     version = "0.1.0"
    #     requires-python = ">=3.14"
    #     dependencies = []
    #
    # So the build backend alone was not enough, and such projects showed an
    # empty Tool column -- the second time this detection has been wrong about
    # a freshly created uv project.
    #
    # What uv DOES always leave is `.python-version`, in every mode, from the
    # first command. poetry, pdm and hatch do not write it. `uv.lock` is not a
    # marker either: it only appears after `uv sync`.
    if "uv_build" in text or 'requires = ["uv' in text:
        return "uv"
    if (d / ".python-version").is_file():
        return "uv"
    return ""


def env_location_of(project_dir, env_path: str) -> str:
    """The directory a project's environment should be COUNTED under.

    B64 (Bayram, 2026-09-04). The summary grouped projects by tool, which
    cannot answer the question he actually asked -- where is all this disk
    going? On his machine the answer is three places, and only one of them is
    where the projects are:

        ~/Documents/vs_projects              57 MB
        ~/.cache/pypoetry/virtualenvs       807 MB
        ~/.local/share/hatch/env/virtual    686 MB

    env_list.py already builds these chips for the Environments page, but its
    grouping key is the environment's immediate PARENT, and that key is wrong
    here for two of the five tools:

        poetry  .../virtualenvs/pppp-InEhWoJ9-py3.14  -> .../virtualenvs   ok
        hatch   .../virtual/test/CcJYPC5j/test        -> .../CcJYPC5j      no
        uv      <project>/.venv                       -> <project>         no

    Hatch buries the environment two levels below its root and the in-project
    tools put it inside the project, so the parent gives one chip per project
    instead of one per place. The rule here instead:

        environment inside the project  ->  the project's PARENT directory
        environment outside it          ->  the tool's own environment root

    The roots are not hardcoded -- they are asked for the same way
    find_project_env asks, so a poetry configured to put its virtualenvs
    somewhere else stays correct.
    """
    _proj = Path(project_dir)
    if not env_path:
        return str(_proj.parent)
    _env = Path(env_path)
    try:
        _env.relative_to(_proj)
        # Inside the project: group by where the PROJECTS live, not by each
        # project, or every project becomes its own location.
        return str(_proj.parent)
    except ValueError:
        pass

    # Outside. Walk up to whichever known root contains it; falling back to
    # the parent means an unrecognised layout still gets a truthful chip
    # rather than being dropped from the total.
    for _root in env_roots():
        try:
            _env.relative_to(_root)
            return str(_root)
        except ValueError:
            continue
    return str(_env.parent)


def env_roots():
    """The directories the tools keep out-of-project environments in (B64)."""
    _roots = []
    try:
        from src.utils.platform_utils import get_default_poetry_venvs_path
        _roots.append(Path(get_default_poetry_venvs_path()))
    except Exception:
        _roots.append(Path.home() / ".cache" / "pypoetry" / "virtualenvs")
    if os.name == "nt":
        _la = os.environ.get("LOCALAPPDATA")
        if _la:
            _roots.append(Path(_la) / "hatch" / "env" / "virtual")
    else:
        _roots.append(Path.home() / ".local" / "share" / "hatch"
                      / "env" / "virtual")
        _roots.append(Path.home() / "Library" / "Application Support"
                      / "hatch" / "env" / "virtual")
    return _roots


# B147: set by find_project_env when it saw a directory but no interpreter in
# it. A module-level slot rather than a changed return type, because
# find_project_env has several callers and all but one only want the path.
_LAST_HOLLOW_ENV = ""


def find_project_env(project_dir, tool: str = "") -> str:
    """Where this project's virtual environment actually lives, or "".

    B43 stage 4. Each tool answers this differently, and until it is answered
    the Projects page can show that a project exists but nothing about what is
    installed in it -- which is most of what anyone wants to know.

      uv, pdm    <project>/.venv
      pixi       <project>/.pixi/envs/default
      hatch      <project>/.venv, else the shared hatch env directory
      poetry     ~/.cache/pypoetry/virtualenvs/<name>-<hash>-py<ver>

    Poetry is the hard one: the hash is poetry's own, derived from the absolute
    project path, so it cannot be recomputed here. `poetry env info -p` would
    answer exactly, but it is a subprocess per project on every refresh, which
    is the cost this page was careful to avoid. Instead the directory is
    matched by the `<name>-` prefix, and where several match -- one project
    having been built under two Python versions -- the newest wins, because
    that is the one poetry itself would use.
    """
    d = Path(project_dir)

    # B147: remember a directory that IS there but holds no interpreter, so
    # the caller can tell "no environment" from "a broken one". Measured on
    # Bayram's firstProject: .venv existed, bin/ and lib/ present, bin/ empty,
    # no pyvenv.cfg. uv refuses it in the same words -- "not a valid Python
    # environment (no Python executable was found)" -- while VenvStudio showed
    # a dash, which reads as "never made one".
    global _LAST_HOLLOW_ENV
    _LAST_HOLLOW_ENV = ""
    _hollow = ""

    # The in-project layouts, which are also poetry's when in-project venvs
    # are configured, so they are tried first regardless of tool.
    for candidate in (d / ".venv", d / ".pixi" / "envs" / "default"):
        # B57 (Bayram, 2026-09-04): a conda environment puts python at its
        # ROOT on Windows, not under Scripts. pixi builds conda environments,
        # so `pixi install` succeeded, the tree existed, and this test still
        # said no:
        #
        #   .pixi\envs\default\python.exe      <- pixi (conda layout)
        #   .venv\Scripts\python.exe            <- venv layout
        #
        # Four candidates rather than two, and conda-meta as a last resort
        # for an environment whose interpreter is named something else.
        for _exe in ("bin/python", "Scripts/python.exe",
                     "python.exe", "bin/python3"):
            if (candidate / _exe).is_file():
                return str(candidate)
        if (candidate / "conda-meta").is_dir():
            return str(candidate)
        try:
            if not _hollow and candidate.is_dir():
                _hollow = str(candidate)
        except OSError:
            pass

    # pdm can be configured for PEP 582, where there is no virtualenv at all:
    # packages go into __pypackages__/<x.y>/lib and are found through
    # PYTHONPATH. `pdm install` then succeeds while creating no .venv, which
    # is why it reported success and VenvStudio found nothing.
    #
    # There is no interpreter to point at here, so the directory itself is
    # returned; count_installed reads its site-packages layout, and the
    # package panel is told about it rather than left guessing.
    _pyp = d / "__pypackages__"
    if _pyp.is_dir():
        try:
            _vers = sorted((x for x in _pyp.iterdir() if x.is_dir()),
                           reverse=True)
            if _vers:
                return str(_vers[0])
        except OSError:
            pass

    if tool == "poetry":
        try:
            from src.utils.platform_utils import get_default_poetry_venvs_path
            _root = Path(get_default_poetry_venvs_path())
        except Exception:
            _root = Path.home() / ".cache" / "pypoetry" / "virtualenvs"
        if _root.is_dir():
            # Poetry slugs the project name: underscores become hyphens.
            _slug = read_project_meta_name(d).replace("_", "-").lower()
            _hits = []
            try:
                for _e in _root.iterdir():
                    if _e.is_dir() and _e.name.lower().startswith(_slug + "-"):
                        _hits.append(_e)
            except OSError:
                pass
            if _hits:
                _hits.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                return str(_hits[0])

    if tool == "hatch":
        # B56 (Bayram, 2026-09-04): hatch stores environments per platform, and
        # only the Linux path was here -- so on Windows every hatch project
        # showed an empty Env Size while its packages were counted from a
        # cached path, which is the contradiction he spotted.
        #
        # The real layout, from his machine:
        #
        #   %LOCALAPPDATA%\hatch\env\virtual\project-hatch\RayatZqp\project-hatch
        #                                       ^project        ^hash    ^env
        #
        # The hash is hatch's own, so the tree is walked rather than composed.
        _roots = []
        if os.name == "nt":
            _la = os.environ.get("LOCALAPPDATA")
            if _la:
                _roots.append(Path(_la) / "hatch" / "env" / "virtual")
        else:
            _roots.append(Path.home() / ".local" / "share" / "hatch" / "env" / "virtual")
            # macOS
            _roots.append(Path.home() / "Library" / "Application Support"
                          / "hatch" / "env" / "virtual")

        _slug = read_project_meta_name(d).replace("_", "-").lower()
        for _root in _roots:
            try:
                if not _root.is_dir():
                    continue
                for _e in _root.iterdir():
                    if _e.is_dir() and _e.name.lower() == _slug:
                        for _sub in _e.rglob("pyvenv.cfg"):
                            return str(_sub.parent)
            except OSError:
                continue

    # Nothing usable. Record the hollow directory, if there was one, so the
    # caller can report WHY instead of showing the same dash it shows for a
    # project that never had an environment.
    _LAST_HOLLOW_ENV = _hollow
    return ""


def ask_tool_for_env(project_dir, tool: str) -> str:
    """Ask the tool itself where its environment is. Slow, and definitive.

    The guesses above cover the common layouts, but a guess is not good enough
    for someone who has to install packages into the thing: poetry hashes the
    project's absolute path into its directory name, and no amount of matching
    on the project's name will find it when the name and the folder differ, or
    when two projects share a name.

    Each tool will simply say, given the chance:

        poetry env info --path
        pdm venv --path in-project
        hatch env find
        pixi info --json

    This runs a subprocess, which is why it is not on the refresh path -- it
    is called once, when a project's environment could not be found, and the
    answer is cached so it never runs for that project again.
    """
    import subprocess

    # Verified against each tool's --help on 2026-09-01:
    #   poetry env info -p/--path   "Only display the environment's path."
    #   pdm venv --path PATH        "Show the path to the given virtualenv"
    #   hatch env find [ENV_NAME]   "Locate environments."
    _cmds = {
        "poetry": ["poetry", "env", "info", "--path"],
        "pdm":    ["pdm", "venv", "--path", "in-project"],
        "hatch":  ["hatch", "env", "find"],
    }
    argv = _cmds.get(tool)
    if not argv:
        return ""

    # Never by bare name -- three separate bugs in this codebase came from it.
    try:
        from src.core.tool_registry import ToolRegistry
        _exe = ToolRegistry.find(argv[0])
        if _exe:
            argv = [str(_exe)] + argv[1:]
    except Exception:
        pass

    try:
        from src.utils.platform_utils import subprocess_args
        _kw = subprocess_args()
    except Exception:
        _kw = {}

    try:
        _log.info(f"[Projects] asking {tool} for its env: {' '.join(argv)}")
        r = subprocess.run(argv, cwd=str(project_dir), capture_output=True,
                           text=True, timeout=30,
                           encoding="utf-8", errors="replace", **_kw)
        _out = (r.stdout or "").strip().splitlines()
        for line in _out:
            line = line.strip()
            if line and os.path.isdir(line):
                _log.info(f"[Projects]   -> {line}")
                return line
    except subprocess.TimeoutExpired:
        _log.warning(f"[Projects] {tool} did not answer within 30s")
    except Exception as e:
        _log.warning(f"[Projects] asking {tool} failed: {e!r}")
    return ""


def read_project_meta_name(project_dir) -> str:
    """The project's declared name, or the folder name if it declares none."""
    d = Path(project_dir)
    pp = d / "pyproject.toml"
    if pp.is_file():
        try:
            for line in pp.read_text(encoding="utf-8", errors="replace").splitlines():
                _l = line.strip()
                if _l.startswith("name ="):
                    return _l.split("=", 1)[1].strip().strip('"\'')
        except Exception:
            pass
    return d.name


def dir_size(path, cap_seconds: float = 2.0, skip_caches: bool = True) -> int:
    """Bytes under `path`, giving up rather than blocking the interface.

    B46 (Bayram, 2026-09-03): the Environments page shows a size per row and a
    total in its header; Projects showed neither.

    Two things make this different from the environments case. First, walking
    a tree is slow, and this runs for every project on every refresh -- so it
    stops after `cap_seconds` and returns what it has, which is better than a
    frozen table. Second, `.venv` directories are enormous next to the source
    beside them, so the two are measured separately and shown in their own
    columns; adding them together would answer neither "how big is my code"
    nor "how much do my dependencies cost".

    B66 (Bayram, 2026-09-05: "boyutlarin dogrulugunu kontrol etmeyecek
    misin?"). Two bugs, both found by measuring against du rather than by
    reading the code, and the numbers are from his machine:

      SYMLINKS. os.path.getsize follows a symlink and returns the size of its
      TARGET. A uv environment has three of them and they made a 54 MB
      environment report 386 MB, because .venv/bin/python points at the
      interpreter and the whole interpreter got counted. Pixi is worse in
      count -- 1163 symlinks, conda-style, linking packages in from its own
      store -- and reported 533 MB for 237 MB. os.lstat measures the link
      itself, which is what du does and what "how much space is this using"
      means. pdm and hatch have no symlinks to speak of, which is exactly why
      those two rows already agreed with du and hid the bug.

      THE SKIP LIST. It was applied to BOTH measurements, but it describes
      the source tree: __pycache__ next to your code is derived clutter,
      __pycache__ inside an environment is part of what the environment
      occupies. His hatch environment reported 5.5 MB where du says 9.9 MB;
      the missing 4.4 MB was compiled bytecode, 1.2 MB of it under pip's
      vendored rich alone. So skip_caches is now the CALLER's decision.

    Hardlinks were suspected first and measured to be innocent: every one of
    the four environments reported nlink == 1 throughout. Recording that so
    the theory is not resurrected.
    """
    import time
    if not path or not os.path.isdir(path):
        return 0
    _deadline = time.monotonic() + cap_seconds
    _skip = {".venv", "venv", "__pycache__", ".git", ".mypy_cache",
             ".pytest_cache", ".ruff_cache", ".tox", ".nox", "__pypackages__",
             ".pixi"} if skip_caches else set()
    total = 0
    try:
        for root, dirs, files in os.walk(path):
            if _skip:
                dirs[:] = [d for d in dirs if d not in _skip]
            for f in files:
                try:
                    total += os.lstat(os.path.join(root, f)).st_size
                except OSError:
                    pass
            if time.monotonic() > _deadline:
                break
    except OSError:
        pass
    return total


def fmt_size(n: float) -> str:
    """Bytes as something a person reads, matching the environments page."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return "?"


def count_installed(env_path) -> int:
    """How many packages are installed in this environment.

    Counts `*.dist-info` directories in site-packages rather than running pip:
    this is called for every project on every refresh, and a subprocess each
    time would make the page as slow as the startup we just finished fixing.
    """
    if not env_path:
        return 0
    base = Path(env_path)

    # B57: a conda environment records every package in conda-meta, one JSON
    # per package, and that is the honest count for pixi -- its site-packages
    # holds only the pip-installed subset, so numpy from conda-forge would not
    # have appeared there.
    _cm = base / "conda-meta"
    if _cm.is_dir():
        try:
            _n = sum(1 for x in _cm.iterdir() if x.suffix == ".json")
            if _n:
                return _n
        except OSError:
            pass

    # `lib` (no python*/ level) is pdm's PEP 582 layout:
    # __pypackages__/3.14/lib/<package>
    for site in (base.glob("lib/python*/site-packages"),
                 [base / "Lib" / "site-packages"],
                 [base / "lib"]):
        for sp in site:
            if sp.is_dir():
                try:
                    _n = sum(1 for x in sp.iterdir()
                             if x.name.endswith(".dist-info"))
                    if _n:
                        return _n
                    # pdm's PEP 582 tree may hold the packages without their
                    # .dist-info directories, so fall back to counting the
                    # importable entries: real directories and modules, minus
                    # the bookkeeping ones.
                    _skip = {"__pycache__", "bin", "Scripts", "_distutils_hack"}
                    return sum(
                        1 for x in sp.iterdir()
                        if x.name not in _skip
                        and not x.name.startswith((".", "_"))
                        and (x.is_dir() or x.suffix == ".py"))
                except OSError:
                    return 0
    return 0


_PROJ_CACHE = None          # {path: {"src_mtime", "env_mtime", "src_bytes", "env_bytes"}}


def _proj_cache_file():
    """Where the size cache lives, beside env_cache.json."""
    from src.utils.platform_utils import get_config_dir
    return Path(get_config_dir()) / "projects_cache.json"


def load_project_cache() -> dict:
    """Sizes remembered from last time, keyed by project path.

    B103 (Bayram: "Bu json olarak tutulmuyor mu?"). It was not. Environments
    have had env_cache.json for a long time; projects had nothing, so every
    visit to the tab walked every project's source tree AND its environment
    from scratch. Measured on his machine: 1.85 seconds per visit, five
    projects, one of them 845 MB.

    Freshness is the directory's own mtime. That is not perfect -- a file
    changed deep inside a tree does not touch the top -- but the sizes here
    are informational, the Refresh and Scan buttons force a re-read, and an
    approximate number shown instantly beats an exact one that freezes the
    tab. The same trade the dependency count above already makes.
    """
    global _PROJ_CACHE
    if _PROJ_CACHE is not None:
        return _PROJ_CACHE
    try:
        import json as _j
        _PROJ_CACHE = _j.loads(_proj_cache_file().read_text(encoding="utf-8"))
        if not isinstance(_PROJ_CACHE, dict):
            _PROJ_CACHE = {}
    except Exception:
        _PROJ_CACHE = {}
    return _PROJ_CACHE


def save_project_cache() -> None:
    """Write the cache out. Failure is not worth reporting -- it is a cache."""
    if _PROJ_CACHE is None:
        return
    try:
        import json as _j
        _f = _proj_cache_file()
        _f.parent.mkdir(parents=True, exist_ok=True)
        _f.write_text(_j.dumps(_PROJ_CACHE), encoding="utf-8")
    except Exception:
        pass


def _dir_mtime(path) -> float:
    try:
        return Path(path).stat().st_mtime
    except OSError:
        return -1.0


def declared_dependencies(text: str):
    """What a pyproject.toml declares, or None when it has no such section.

    B289. This counted quotation marks between the first word "dependencies"
    in the file and the first "]" after it. `"uvicorn[standard]", "httpx"`
    was therefore no dependency at all -- the bracket belongs to the extra --
    and a description that contained the word was read as the list. The
    window then said "this project declares no dependencies" and disabled
    the button that would have installed them.

    Read by hand because tomllib is not in Python 3.10 and this runs for
    every project on every refresh. Both spellings are understood: the
    standard array, and the table poetry and pixi use.
    """
    import re
    found = None
    match = re.search(r"^[ \t]*dependencies[ \t]*=[ \t]*\[", text, re.M)
    if match:
        # Strings are skipped whole, so a bracket inside one ends nothing.
        token = re.compile(r"""#[^\n]*|"([^"\n]*)"|'([^'\n]*)'|\]""")
        found = []
        for part in token.finditer(text, match.end()):
            if part.group(0) == "]":
                break
            if not part.group(0).startswith("#"):
                found.append(part.group(1) or part.group(2) or "")
    table = re.search(
        r"^\[(?:tool\.(?:poetry|pixi)\.)?dependencies\][ \t]*(?:#.*)?$"
        r"(.*?)(?=^\[|\Z)", text, re.M | re.S)
    if table:
        found = found or []
        found += [n for n in re.findall(
            r"""^[ \t]*["']?([A-Za-z0-9._-]+)["']?[ \t]*=""",
            table.group(1), re.M) if n.lower() != "python"]
    return None if found is None else [n for n in found if n]


def read_project_meta(project_dir) -> dict:
    """Name, tool, python and dependency count for one project directory."""
    d = Path(project_dir)
    meta = {
        "name": d.name,
        "path": str(d),
        "tool": detect_tool(d),
        "python": "",
        "deps": 0,
        "has_deps_key": False,
        "has_env": False,
    }

    pp = d / "pyproject.toml"
    if pp.is_file():
        try:
            text = pp.read_text(encoding="utf-8", errors="replace")
            for line in text.splitlines():
                _l = line.strip()
                if _l.startswith("name =") and meta["name"] == d.name:
                    meta["name"] = _l.split("=", 1)[1].strip().strip('"\'')
                elif _l.startswith("requires-python"):
                    meta["python"] = _l.split("=", 1)[1].strip().strip('"\'')
            _names = declared_dependencies(text)
            meta["has_deps_key"] = _names is not None
            meta["deps"] = len(_names or [])
        except Exception:
            pass

    # An environment inside the project is the common layout for uv and pdm.
    # Poetry keeps its own elsewhere -- finding that is stage 4.
    # B43 stage 4: the environment, wherever the tool decided to put it.
    meta["env_path"] = find_project_env(d, meta["tool"])
    meta["has_env"] = bool(meta["env_path"])
    # B147: a directory that is there but has no interpreter in it. Not the
    # same as having none at all, and the difference matters: `uv sync` and
    # `pdm install` REFUSE to build over one, so the fix is to remove it
    # first, and nothing said that.
    meta["env_broken"] = "" if meta["env_path"] else _LAST_HOLLOW_ENV
    meta["installed"] = count_installed(meta["env_path"])

    # B46: the two sizes, measured apart. Source excludes .venv and the
    # caches; the environment is whatever the tool built, wherever it put it.
    # B103: the two walks below are the whole cost of this function --
    # everything above is reading one small file. They are skipped when the
    # cache has an entry whose recorded mtimes still match.
    _cache = load_project_cache()
    _key = str(d)
    _src_m = _dir_mtime(d)
    _env_m = _dir_mtime(meta["env_path"]) if meta["env_path"] else 0.0
    _hit = _cache.get(_key)
    if (_hit and _hit.get("src_mtime") == _src_m
            and _hit.get("env_mtime") == _env_m):
        meta["src_bytes"] = _hit.get("src_bytes", 0)
        meta["env_bytes"] = _hit.get("env_bytes", 0)
        return meta

    meta["src_bytes"] = dir_size(d)
    # B66: an environment is measured WHOLE -- no skip list. Source keeps it.
    meta["env_bytes"] = (dir_size(meta["env_path"], skip_caches=False)
                         if meta["env_path"] else 0)
    _cache[_key] = {"src_mtime": _src_m, "env_mtime": _env_m,
                    "src_bytes": meta["src_bytes"],
                    "env_bytes": meta["env_bytes"]}
    return meta


def apply_cached_env(meta, cached_path):
    """Fill in an environment the guess missed but the cache remembers.

    B56: the table filled `installed` from a cached path while leaving
    `env_bytes` at zero, so a hatch project read "2 installed, — size". One
    place now does both, and the two cannot disagree again.
    """
    if not cached_path or not os.path.isdir(cached_path):
        return meta
    meta["env_path"] = cached_path
    meta["has_env"] = True
    meta["installed"] = count_installed(cached_path)
    meta["env_bytes"] = dir_size(cached_path, skip_caches=False)
    return meta


def scan_for_projects(roots, depth: int = _SCAN_DEPTH) -> list:
    """Find project directories under `roots`, breadth-first to `depth`.

    Skips the directories that are always noise -- virtualenvs, caches, VCS
    metadata, node_modules -- both because they never contain a project the
    user means and because descending into them is most of the cost.
    """
    _skip = {".git", ".venv", "venv", "__pycache__", "node_modules",
             ".mypy_cache", ".pytest_cache", ".ruff_cache", "site-packages",
             ".tox", ".nox", "dist", "build", ".cache"}
    found, seen = [], set()

    for root in roots:
        root = Path(os.path.expanduser(str(root)))
        if not root.is_dir():
            continue
        queue = [(root, 0)]
        while queue:
            d, lvl = queue.pop(0)
            try:
                key = os.path.normcase(str(d.resolve()))
                if key in seen:
                    continue
                seen.add(key)
                if (d / "pyproject.toml").is_file() or (d / "pixi.toml").is_file():
                    found.append(str(d))
                    continue        # do not descend into a project
                if lvl >= depth:
                    continue
                for child in d.iterdir():
                    if child.is_dir() and child.name not in _skip \
                            and not child.name.startswith("."):
                        queue.append((child, lvl + 1))
            except (PermissionError, OSError):
                continue
    return found


# B46: why a tool is missing from a table, in the user's words rather than
# the solver's. Measured on 2026-09-04 against the real tools.
UPDATE_NOTES = {}

BUILD_NOTES = {
    "pixi": (
        "pixi has no build command that belongs here.\n\n"
        "`pixi build` is deprecated -- it says so itself: \"will be removed "
        "in a future release, use `pixi publish`\" -- and it produces a "
        "CONDA package, not a wheel or a source distribution.\n\n"
        "Putting it behind the same button as uv, Poetry, PDM and Hatch "
        "would suggest the five do the same thing. They do not."),
}


SYNC_CMD = {
    # B69 (2026-09-05): there used to be a SECOND table, _ENV_CREATE,
    # holding these same five entries. Nothing had broken only because
    # the two copies happened to be equal -- the Sync button read one and
    # the right-click Create Environment entry read the other, so B68's
    # queued poetry fix would have landed in one and missed the other.
    #
    # They are the same job, and _create_project_env's docstring already
    # said so: B46 merged the ask, the run and the look-afterwards into
    # _run_project_command, merging the BEHAVIOUR while leaving the DATA
    # duplicated. Only the label differed ("Sync" vs "Create
    # environment"), which is not a reason to keep a second table.
    # A repo-wide grep confirmed nothing outside this file read the name,
    # so it is gone rather than aliased.
    #
    # Every command below was RUN against a real scaffolded project on
    # 2026-09-05 -- uv 0.11.7, poetry 2.4.2, pdm 2.29.0, hatch 1.18.0,
    # pixi 0.79.0 -- not read off a help page. The deleted table claimed
    # to be "verified against documentation and --help output", which is
    # exactly the method that produced `poetry lock --check` and
    # `hatch add`, neither of which exists.
    # "Install what this project declares, from its lockfile."
    # Verified against --help on 2026-09-01:
    #   uv sync          "Update the project's environment"
    #   poetry install   "Installs the project dependencies."
    #   pdm install      "Install dependencies from lock file"
    #   pixi install     resolves and installs the workspace
    #   hatch env create builds the environment for the project
    "uv":     ["uv", "sync"],
    "poetry": ["poetry", "install"],
    "pdm":    ["pdm", "install"],
    "pixi":   ["pixi", "install"],
    "hatch":  ["hatch", "env", "create"],
}

# B46. Every command here was RUN against a real scaffolded project on
# 2026-09-04 -- hatch 1.18.0, pdm 2.29.0, poetry 2.4.2, uv 0.11.7,
# pixi 0.79.0 -- not read off a --help page. Four of them came back
# different from what had been written before that session, which is why
# the measurement is worth more than the guess.
# B46. `uv run`, `poetry run`, `pdm run`, `hatch run` and `pixi run` all
# take a command and execute it inside the project's environment. What
# differs is nothing -- which is why this is a table and not a branch.
# B46. Which file records the resolved versions, per tool.
LOCK_FILE = {
    "uv":     "uv.lock",
    "poetry": "poetry.lock",
    "pdm":    "pdm.lock",
    "pixi":   "pixi.lock",
    # hatch has no lock file unless the environment is configured with
    # locked = true, and then it is hatch.lock. Absent by default, so
    # absence here means "nothing to compare", not "out of date".
}

RUN_CMD = {
    "uv":     ["uv", "run"],
    "poetry": ["poetry", "run"],
    "pdm":    ["pdm", "run"],
    "hatch":  ["hatch", "run"],
    "pixi":   ["pixi", "run"],
}

UPDATE_CMD = {
    "uv":     ["uv", "lock", "--upgrade"],
    "poetry": ["poetry", "update"],
    "pdm":    ["pdm", "update"],
    # hatch refuses unless the environment is configured with
    # locked = true: "Environment `default` is not configured with
    # `locked = true`". The button stays enabled and the message says so,
    # because the fix is one line in pyproject.toml and the user should
    # learn that rather than wonder why a button is grey.
    "hatch":  ["hatch", "lock", "-U"],
    # NOT `pixi upgrade`. update stays inside the declared ranges;
    # upgrade loosens the manifest and REWRITES pixi.toml, which is a
    # different act than what this button offers everywhere else.
    "pixi":   ["pixi", "update"],
}

BUILD_CMD = {
    "uv":     ["uv", "build"],
    "poetry": ["poetry", "build"],
    # pdm refuses on the default scaffold: "tool.pdm.distribution must be
    # `true` to be built" -- `pdm init -n` makes an application, not a
    # package. Kept, with the reason surfaced.
    "pdm":    ["pdm", "build"],
    "hatch":  ["hatch", "build"],
    # pixi is DELIBERATELY absent. `pixi build` is deprecated ("will be
    # removed in a future release, use `pixi publish`") and it produces a
    # CONDA package, not a wheel -- putting it behind the same button as
    # the other four would tell the user they are the same thing. 5th
    # pillar: do not offer what does not do what it appears to do.
}

ADD_CMD = {
    # Each tool's own way of adding a dependency: it edits pyproject.toml
    # and installs in one step. `pip install` into the environment would
    # do half the job and leave the project unable to describe itself.
    "uv":     ["uv", "add"],
    "poetry": ["poetry", "add"],
    "pdm":    ["pdm", "add"],
    "pixi":   ["pixi", "add"],
    # B65 (Bayram, 2026-09-05): hatch is ABSENT on purpose. `hatch add`
    # was in this table and hatch has no such command -- pressing Add
    # Package on a hatch project produced "Error: No such command 'add'".
    # Its full command list is build/check/clean/config/dep/env/fmt/lock/
    # new/project/publish/python/run/self/shell/status/test/version, and
    # `hatch dep` only does hash/lock/show/sync. Nothing adds.
    #
    # Verified against hatch 1.18.0: a dependency written by hand into
    # [project] dependencies IS picked up -- the next `hatch run` prints
    # "Checking dependencies" and installs it. So the answer for hatch is
    # to edit the manifest, which is what the disabled button now says.
}


def lock_state(project_dir, tool: str) -> tuple:
    """(state, explanation) for the project's lock file.

    B46. Running the tool's own check costs a subprocess per project and
    the table redraws often, so this compares modification times instead:
    a lock file older than the manifest did not see the manifest's last
    edit.

    MEASURED on 2026-09-04, which is what makes the comparison safe:
    writing a dependency leaves the lock NEWER than pyproject by a margin
    that is small but never negative -- uv add +4 ms, pdm add +1 ms,
    poetry add 0 ms. So "older" really does mean stale, and equal
    timestamps are treated as fresh.

    States: "ok", "stale", "missing", "n/a".
    """
    _name = LOCK_FILE.get(tool)
    if not _name:
        return ("n/a", f"{tool or 'This tool'} keeps no lock file.")
    _proj = Path(project_dir) / "pyproject.toml"
    if not _proj.is_file():
        _proj = Path(project_dir) / "pixi.toml"
    _lock = Path(project_dir) / _name
    if not _lock.is_file():
        return ("missing",
                f"No {_name}. Sync writes one, and until it exists the "
                f"versions this project installs are whatever resolves "
                f"today.")
    try:
        _lm, _pm = _lock.stat().st_mtime, _proj.stat().st_mtime
    except OSError:
        return ("n/a", "")
    if _lm + 0.001 < _pm:
        return ("stale",
                f"{_name} is older than pyproject.toml \u2014 the "
                f"manifest changed after the versions were resolved. "
                f"Sync brings them back in step.")
    return ("ok", f"{_name} is up to date with pyproject.toml.")


def new_project_command(tool: str, path: str, name: str, layout: str = "",
                        git: bool = True) -> list:
    """The tool's own command for starting a project.

    `layout` is the tool's variant: app/lib for uv, src/flat for poetry, cli
    for hatch, a build backend for pdm, a manifest format for pixi.
    """
    path = str(path)
    if tool == "uv":
        return (["uv", "init", path, "--name", name]
                + (["--app"] if layout in ("", "app") else ["--lib"])
                + ["--vcs", "git" if git else "none"])
    if tool == "poetry":
        return (["poetry", "new", path, "--name", name]
                + (["--src"] if layout in ("", "src") else ["--flat"]))
    if tool == "hatch":
        # NAME first, LOCATION second -- the odd one out.
        return ["hatch", "new", name, path] + (
            ["--cli"] if layout == "cli" else [])
    if tool == "pdm":
        # -n is not optional: without it pdm asks questions, and a program
        # that started it has no one to answer them.
        return (["pdm", "init", "-p", path, "--name", name, "-n",
                 "--backend", layout or "pdm-backend"]
                + ([] if git else ["--no-git"]))
    if tool == "pixi":
        return ["pixi", "init", path, "--format", layout or "pyproject"]
    raise ValueError(f"no project command for {tool!r}")
