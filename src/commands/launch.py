"""`vs launch`: the launcher's applications from a terminal (B279)."""

import os
import sys
from src.commands.common import (
    EXIT_REFUSED, _env_or_exit, _env_python_version, _env_with_venv,
    _interpreter_path, _pip_manager_for, _print_json)

# Split out of src/cli.py (B17), which imports and re-exports everything here:
# `from src.cli import ...` keeps working and there is one place to look.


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
