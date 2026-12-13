"""Where a launcher application runs, and what its command becomes.

B279. This was `resolve_launch_workdir` in src/gui/launcher_run.py, whose
own docstring ends "Adding a third caller later gets the behaviour for
free, which is the point." `vs launch` is the third caller, and it cannot
import that module: launcher_run imports QFileDialog and QMessageBox at
the top, so reaching this function from the command line would have
pulled in Qt.

The body never needed Qt. It is here now, src/gui/launcher_run.py imports
it from here, and both the window and the terminal get the same answer --
which is the whole reason the function was written once instead of twice
in the first place.
"""

import os

def resolve_launch_workdir(config, venv_path, app_def, no_browser=True):
    """Where a launcher app should run, and its command with the flags added.

    Returns ``(workdir_or_None, app_def)``. `app_def` comes back unchanged
    unless the app takes ``--notebook-dir``, in which case a COPY is returned
    with that flag applied.

    ``no_browser`` MUST be False for a desktop shortcut, and True when the
    application launches the app itself. VenvStudio reads the server URL out
    of the process output and opens the browser with open_url(), so it passes
    ``--no-browser`` to stop Jupyter opening a second one. **A shortcut has
    nobody to do that**: with ``--no-browser`` it starts a server and shows
    the user nothing at all, which is exactly what happened when this
    function was first shared between the two paths (Bayram, 2026-09-06:
    "kisayol calismiyor ki! Bozdun!"). The flag is not a property of the app;
    it is a property of who is launching it.

    B77 (Bayram, 2026-09-06: "Launcher lar uzerindeki create shortcut dan
    olusturdum bir kisayol ve oradan calistirdim ve calismadi! Yani home ya da
    baska bir dizin olmadi"). This decision used to live INSIDE _launch_app,
    so the Create Shortcut path never saw it: launcher_shortcuts.py took
    ``app_def["command"]`` raw -- no ``--notebook-dir``, no ``--no-browser``
    -- and hardcoded the shortcut's working directory to the environment
    folder on all three platforms. The setting was honoured when you pressed
    Launch and ignored by the shortcut you made from the same card.

    One function now, called from both. Adding a third caller later gets the
    behaviour for free, which is the point.
    """
    # N50: apps declare whether they honour a working directory, rather than
    # the command being sniffed for the string "jupyter" -- Voila's command is
    # ["-m", "voila", "--no-browser"] with no "jupyter" in it, so sniffing
    # silently skipped it.
    #     "flag" -> pass --notebook-dir explicitly (JupyterLab, Notebook)
    #     "cwd"  -> just serve the process's working directory (Voila)
    mode = app_def.get("workdir")
    if mode is None and any(
            "jupyter" in str(c).lower() for c in app_def.get("command", [])):
        mode = "flag"          # safety net for entries not yet declaring it
    if not mode:
        return None, app_def

    jwd = config.get("jupyter_workdir", "home") if config else "home"
    jwd_custom = config.get("jupyter_workdir_custom", "") if config else ""
    if jwd == "custom" and jwd_custom and os.path.isdir(jwd_custom):
        workdir = jwd_custom
    elif jwd == "env":
        workdir = str(venv_path)
    else:
        workdir = os.path.expanduser("~")

    if mode == "flag":
        app_def = dict(app_def)
        cmd = list(app_def["command"])
        # MUST be idempotent: the post-install retry path re-enters with an
        # already-flagged app_def, and a plain concat produced
        #   --notebook-dir X --no-browser --notebook-dir X --no-browser
        # which Jupyter refuses with "ServerApp.root_dir only accepts one
        # value, got 2" (reproduced on Linux under v1.6.50).
        if "--notebook-dir" not in cmd:
            cmd += ["--notebook-dir", workdir]
        if no_browser and "--no-browser" not in cmd:
            cmd += ["--no-browser"]
        app_def["command"] = cmd
    return workdir, app_def
