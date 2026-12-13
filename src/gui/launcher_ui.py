"""VenvStudio - Package Panel: Launcher UI Mixin
Launcher tab construction and card rendering (moved from package_panel.py):
_create_launcher_tab, _create_app_card, _update_launcher_status, _update_quick_sidebar.
"""
import os
import sys
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QGridLayout, QSizePolicy,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from src.utils.i18n import tr, trd
from src.utils.platform_utils import get_platform, get_python_executable, subprocess_args
from src.utils.constants import LAUNCHER_TOOLTIPS


class LauncherUIMixin:
    def _open_learn_topic(self, topic_title: str):
        """Show the Learn page at the topic covering this app (N46).

        This mixin lives on PackagePanel, which has no reference to the Learn
        page or to the page switcher -- both belong to the main window. Rather
        than thread a signal through for one button, ask Qt for the top-level
        window and use its public surface, failing loudly if the shape is not
        what we expect. A silent no-op here would be indistinguishable from a
        broken mapping, and this session has spent enough time on buttons that
        appear to do nothing.
        """
        import logging as _lg
        _log46 = _lg.getLogger("venvstudio.gui.launcher")
        try:
            _win = self.window()
            if not hasattr(_win, "_switch_page"):
                _log46.warning(
                    "[Launcher] Learn link: main window has no _switch_page "
                    "\u2014 cannot navigate")
                return

            # N83: switch FIRST, then read the page. Since v1.6.69 the Learn
            # page is built on its first visit, so `learn_page` is None until
            # _switch_page(3) has run -- reading it beforehand would find
            # nothing and the button would do nothing at all.
            _win._switch_page(3)
            _page = getattr(_win, "learn_page", None)
            if _page is None:
                _log46.warning(
                    "[Launcher] Learn link: the Learn page did not build")
                return
            if not _page.open_topic(topic_title):
                _log46.warning(
                    f"[Launcher] Learn link: no topic titled {topic_title!r}")
        except Exception as e:
            _log46.warning(f"[Launcher] Learn link failed: {e!r}")

    """Mixin for PackagePanel: Launcher tab UI construction."""

    # ── Tab Builders ──

    def _create_launcher_tab(self) -> QWidget:
        """App Launcher tab — launch Orange, JupyterLab, Notebook from the env."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        info = QLabel(
            tr("launch_applications_installed_in_the_selected")
        )
        info.setWordWrap(True)
        info.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        layout.addWidget(info)

        # App cards grid
        self.launcher_grid = QGridLayout()
        self.launcher_grid.setSpacing(16)
        self.launcher_grid.setAlignment(Qt.AlignTop)
        # Equal column widths. Without this every column sizes to its own
        # content, so the leftmost one came out visibly narrower than the
        # other two on both Windows and Linux (Bayram, 2026-08-18).
        for _col in range(3):
            self.launcher_grid.setColumnStretch(_col, 1)

        self.app_definitions = [
            {
                "name": "JupyterLab",
                "icon": "🔬",
                "icon_key": "jupyterlab",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "jupyterlab",
                "min_python": "3.10",
                # N50: declare workdir handling explicitly instead of
                # letting launcher_run.py sniff for "jupyter" in the command.
                "workdir": "flag",
                "command": ["-m", "jupyter", "lab"],
                "desc": "Next-generation notebook interface for interactive computing",
                "needs_console": True,
                # Bayram (2026-08-14): "Launch" appeared to do nothing --
                # unlike every other server-style app here (Streamlit,
                # Gradio, Dash...), JupyterLab/Notebook never had an
                # open_browser entry, so the browser-auto-open code in
                # launcher_run.py never fired. Console window (needs_
                # console) shows the real token-bearing URL if this
                # default port/path guess doesn't match.
                "open_browser": "http://localhost:8888/lab",
                            },
            {
                "name": "Jupyter Notebook",
                "icon": "📓",
                "icon_key": "jupyter_notebook",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "notebook",
                "min_python": "3.10",
                # N50: declare workdir handling explicitly instead of
                # letting launcher_run.py sniff for "jupyter" in the command.
                "workdir": "flag",
                "command": ["-m", "jupyter", "notebook"],
                "desc": "Classic Jupyter Notebook — simple, document-centric interface",
                "needs_console": True,
                # Same missing-open_browser issue as JupyterLab above.
                "open_browser": "http://localhost:8888/tree",
                            },
            {
                "name": "Orange Data Mining",
                "icon": "🍊",
                "icon_key": "orange3",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "orange3",
                "min_python": "3.11",
                # B263: the "max_python": "3.13" ceiling that used to sit
                # here is GONE, and this is the second half of the story the
                # old comment told.
                #
                # It was set on 2026-08-18 against orange-canvas-core 0.2.9,
                # which died building the widget registry on Python 3.14:
                # package_dirname() read a widget package's __file__, got
                # None, and raised "TypeError: expected str, bytes or
                # os.PathLike object, not NoneType". The window flashed open
                # and shut. That was upstream's bug, not ours, and it was
                # right to cap it.
                #
                # Upstream fixed it. Re-measured 2026-12-13 on a clean
                # Python 3.14.6 environment with orange3 3.41.0, PyQt5
                # 5.15.11 and orange-canvas-core 0.2.10: the registry built
                # with no error and the canvas stayed up for 90 seconds.
                # orange3 3.41 publishes wheels through cp315.
                #
                # The lesson is about the cap, not about Orange: a ceiling
                # written against a broken dependency keeps blocking long
                # after the dependency is fixed, and nothing in the code
                # ever goes back to look. tools/audit_conflict_rules.py is
                # what goes back to look now.
                "command": ["-m", "Orange.canvas"],
                "desc": "Visual programming for data mining and machine learning",
                "note": "Installs PyQt5 + PyQtWebEngine + orange3.",
                            },
            {
                "name": "Spyder IDE",
                "icon": "🕷️",
                "icon_key": "spyder",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "spyder",
                "min_python": "3.9",
                "command": ["-m", "spyder.app.start"],
                "desc": "Scientific Python development environment",
                            },
            {
                "name": "IPython",
                "icon": "🐍",
                "icon_key": "ipython",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "ipython",
                "min_python": "3.11",
                "command": ["-m", "IPython"],
                "desc": "Enhanced interactive Python shell",
                "needs_console": True,
                            },
            {
                "name": "Streamlit",
                "icon": "🎈",
                "icon_key": "streamlit",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "streamlit",
                "min_python": "3.11",
                "command": ["-m", "streamlit", "hello", "--server.headless", "true"],
                "desc": "Build data apps in minutes — launches demo app",
                "needs_console": True,
                "open_browser": "http://localhost:8501",
                "browser_delay": 3,
                            },
            {
                "name": "Gradio",
                "icon": "🤗",
                "icon_key": "gradio",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "gradio",
                "min_python": "3.10",
                "command": ["-c", "import gradio as gr; gr.Interface(lambda x: x, 'text', 'text', title='Gradio Demo').launch()"],
                "desc": "Build ML model demos & web apps",
                "needs_console": True,
                "open_browser": "http://localhost:7860",
                "browser_delay": 4,
                            },
            {
                "name": "Dash",
                "icon": "📊",
                "icon_key": "dash",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "dash",
                "min_python": "3.10",
                "command": ["-c", "import dash; from dash import html; app=dash.Dash(); app.layout=html.H1('Dash is running!'); app.run(debug=False)"],
                "desc": "Interactive dashboards by Plotly",
                "needs_console": True,
                "open_browser": "http://localhost:8050",
                "browser_delay": 3,
                            },
            {
                "name": "Panel",
                "icon": "🔲",
                "icon_key": "panel",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "panel",
                "min_python": "3.12",
                "command": ["-m", "panel", "serve", "--show"],
                "desc": "HoloViz dashboards & data apps",
                "needs_console": True,
                            },
            {
                "name": "Voilà",
                "icon": "📓",
                "icon_key": "voila",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "voila",
                "min_python": "3.10",
                # "cwd", not "flag": Voila serves its working directory by
                # default, so the setting is honoured without inventing a
                # command-line flag for it. Before this, Voila silently
                # ignored jupyter_workdir entirely (Bayram, 2026-08-19).
                "workdir": "cwd",
                "command": ["-m", "voila", "--no-browser"],
                "desc": "Turn notebooks into standalone web apps",
                "needs_console": True,
                "open_browser": "http://localhost:8866",
                "browser_delay": 3,
                            },
            {
                "name": "MLflow UI",
                "icon": "🧪",
                "icon_key": "mlflow",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "mlflow",
                "min_python": "3.10",
                "command": ["-m", "mlflow", "ui"],
                "desc": "ML experiment tracking & model registry",
                "needs_console": True,
                "open_browser": "http://localhost:5000",
                "browser_delay": 3,
                            },
            {
                "name": "TensorBoard",
                "script_launcher": True,
                "icon": "📈",
                "icon_key": "tensorboard",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "tensorboard",
                "min_python": "3.9",
                "command": ["-m", "tensorboard.main", "--logdir", "."],
                "desc": "Visualize training metrics — pick a log directory",
                "needs_console": True,
                "open_browser": "http://localhost:6006",
                "browser_delay": 6,
                "pick_logdir": True,
                            },
            {
                "name": "FastAPI",
                "icon": "⚡",
                "icon_key": "fastapi",
                "package": "fastapi",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "min_python": "3.11",
                "install_packages": ["fastapi", "uvicorn"],
                "command": ["-c", "import uvicorn; from fastapi import FastAPI; app=FastAPI(); uvicorn.run(app, host='127.0.0.1', port=8000)"],
                "desc": "Modern fast web API framework — launches demo",
                "needs_console": True,
                "open_browser": "http://localhost:8000/docs",
                "browser_delay": 3,
                            },
            {
                "name": "Datasette",
                "icon": "🗄️",
                "icon_key": "datasette",
                "package": "datasette",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "min_python": "3.10",
                "command": ["-m", "datasette"], # headless: VenvStudio opens the browser itself via "open_browser"; without this the app opens one too (Bayram, 2026-08-18)
                "desc": "Explore & publish SQLite databases",
                "needs_console": True,
                "open_browser": "http://localhost:8001",
                "browser_delay": 3,
                            },
            # B108: three cards added 2026-09-09, each one RUN before it was
            # written. Eighteen candidates became three, because the test was
            # "does it start with no arguments" and most do not: netron wants
            # a model file, optuna-dashboard a storage URL, dagster-webserver
            # a [tool.dagster] block, `aim up` asks an interactive question,
            # label-studio/open-webui/pgadmin4/superset ship 70-139 MB wheels,
            # napari and fiftyone are desktop apps, and langflow, solara,
            # voici, kedro-viz and thonny carry no console_scripts at all.
            {
                "name": "Prefect",
                "icon": "\U0001f30a",
                "icon_key": "prefect",
                "package": "prefect",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "min_python": "3.11",
                "max_python": "3.15",
                "command": ["-c", "import sys; sys.argv=['prefect','server','start']; from prefect.cli import app; app()"],
                "desc": "Workflow orchestration \u2014 runs the Prefect server UI",
                "needs_console": True,
                "open_browser": "http://127.0.0.1:4200",
                "browser_delay": 6,
                            },
            {
                "name": "Evidently",
                "icon": "\U0001f4c9",
                "icon_key": "evidently",
                "package": "evidently",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "min_python": "3.10",
                "command": ["-c", "import sys; sys.argv=['evidently','ui']; from evidently.cli import app; app()"],
                "desc": "Data & model monitoring \u2014 drift, quality, performance",
                "needs_console": True,
                "open_browser": "http://127.0.0.1:8000",
                "browser_delay": 5,
                            },
            {
                "name": "Notebook (classic)",
                "icon": "\U0001f4d3",
                "icon_key": "nbclassic",
                "package": "nbclassic",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "min_python": "3.9",
                "command": ["-m", "nbclassic", "--no-browser"],
                "desc": "The classic Jupyter Notebook interface on modern Jupyter Server",
                "needs_console": True,
                "open_browser": "http://localhost:8888",
                "browser_delay": 4,
                            },
            # B110: conda-forge apps. Each package was checked with
            # micromamba 2.9.0 on 2026-09-09 (--dry-run against
            # conda-forge) and the download size in each note is that
            # run's own figure, not an estimate.
            {
                "name": "napari",
                "icon": "🔬",
                "icon_key": "napari",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["napari"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["napari.exe"],
                    "linux":   ["napari"],
                    "macos":   ["napari"],
                },
                "desc": "n-dimensional image viewer for scientific data",
                "note": "conda-forge install: 149 MB, 175 packages.",
                            },
            {
                "name": "Glue",
                "icon": "🔗",
                "icon_key": "glueviz",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["glueviz"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["glue.exe"],
                    "linux":   ["glue"],
                    "macos":   ["glue"],
                },
                "desc": "Linked-view exploration of related datasets",
                "note": "conda-forge install: 340 MB, 265 packages.",
                            },
            {
                "name": "Veusz",
                "icon": "📐",
                "icon_key": "veusz",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["veusz"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["veusz.exe"],
                    "linux":   ["veusz"],
                    "macos":   ["veusz"],
                },
                "desc": "Scientific plotting and graphing",
                "note": "conda-forge install: 148 MB, 17 packages.",
                            },
            {
                "name": "OpenRefine",
                "icon": "🧹",
                "icon_key": "openrefine",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["openrefine"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["refine.exe"],
                    "linux":   ["refine"],
                    "macos":   ["refine"],
                },
                "desc": "Clean and transform messy data",
                "note": "conda-forge install: 328 MB, 3 packages.",
                            },
            {
                "name": "ParaView",
                "icon": "🌐",
                "icon_key": "paraview",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["paraview"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["paraview.exe"],
                    "linux":   ["paraview"],
                    "macos":   ["paraview"],
                },
                "desc": "Large-scale scientific visualisation",
                "note": "conda-forge install: 272 MB, 102 packages.",
                            },
            {
                "name": "JupyterHub",
                "icon": "🎛️",
                "icon_key": "jupyterhub",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["jupyterhub"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["jupyterhub.exe"],
                    "linux":   ["jupyterhub"],
                    "macos":   ["jupyterhub"],
                },
                "desc": "Multi-user Jupyter server",
                "note": "conda-forge install: 55 MB, 78 packages.",
                            },
            {
                "name": "MinIO",
                "icon": "🪣",
                "icon_key": "minio-server",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["minio-server"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["minio.exe"],
                    "linux":   ["minio"],
                    "macos":   ["minio"],
                },
                "desc": "S3-compatible object storage server",
                "note": "conda-forge install: 33 MB, 1 package.",
                            },
            # ── pip-based: Marimo ─────────────────────────────────────────────
            {
                "name": "Marimo",
                "icon": "🌊",
                "icon_key": "marimo",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "marimo",
                "min_python": "3.11",
                "command": ["-m", "marimo", "edit", "--headless"], # headless: VenvStudio opens the browser itself via "open_browser"; without this the app opens one too (Bayram, 2026-08-18)
                "desc": "Reactive notebook — next-gen Jupyter alternative",
                "needs_console": True,
                "open_browser": "http://localhost:2718",
                "browser_delay": 3,
                            },
            # ── System-level apps (detect & launch, no pip install) ───────────
            {
                "name": "R Console",
                "icon": "📐",
                "icon_key": "r_console",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "conda_packages": ["r-base"],
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["R.exe", "--no-save"],
                    "linux":   ["R", "--no-save"],
                    "macos":   ["R", "--no-save"],
                },
                "system_search_paths": {
                    "windows": [
                        r"C:\Program Files\R",
                        r"C:\Program Files (x86)\R",
                    ],
                },
                "system_exe_glob": {
                    "windows": r"R-*\bin\R.exe",
                },
                "desc": "R statistical computing language — open R console",
                "needs_console": True,
                            },
            # B116 (Bayram's list, 2026-09-10). Every one of these was
            # checked before it was written here: micromamba against
            # conda-forge, and PyPI directly. Only `git` turned out to be
            # installable at all, and it still belongs here -- see its note.
            #
            # THREE OF THEM HAVE A PyPI PACKAGE OF THE SAME NAME THAT IS NOT
            # THE APPLICATION: weka and knime are wrappers around Java
            # software, gpt4all is the bindings rather than the desktop app.
            # A card that pip-installed those would leave the user pressing
            # Launch on a library.
            {
                "name": "Visual Studio Code",
                "icon": "💠",
                "icon_key": "vscode",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["code.exe"],
                    "linux":   ["code"],
                    "macos":   ["code"],
                },
                "download_url": "https://code.visualstudio.com/download",
                "install_note": "Not in any conda channel (checked conda-forge on 2026-09-10). The pip name `code` is something else entirely.",
                "desc": "Code editor — extensions, debugger, integrated terminal",
                            },
            {
                "name": "Antigravity",
                "icon": "🪐",
                "icon_key": "antigravity",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["antigravity.exe"],
                    "linux":   ["antigravity"],
                    "macos":   ["antigravity"],
                },
                "download_url": "https://antigravity.google/product/antigravity-ide",
                "install_note": "Not in any conda channel. NOTE: `antigravity` on PyPI is Python's own joke module, not this.",
                "desc": "Google's agent-first IDE",
                            },
            {
                "name": "Weka",
                "icon": "🦜",
                "icon_key": "weka",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["weka.exe"],
                    "linux":   ["weka"],
                    "macos":   ["weka"],
                },
                "download_url": "https://ml.cms.waikato.ac.nz/weka/downloading.html",
                "install_note": "The PyPI package `weka` is a Python WRAPPER around the Java library, not the workbench itself. Installing it would give you an import, not an application.",
                "desc": "Machine learning workbench — classifiers, clustering, visualisation",
                            },
            {
                "name": "KNIME",
                "icon": "🧩",
                "icon_key": "knime",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["knime.exe"],
                    "linux":   ["knime"],
                    "macos":   ["knime"],
                },
                "download_url": "https://www.knime.com/downloads",
                "install_note": "The PyPI package `knime` reads and executes workflows; it is not the Analytics Platform.",
                "desc": "Visual data pipelines — drag-and-drop analytics",
                            },
            {
                "name": "Git",
                "icon": "🌿",
                "icon_key": "git",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["git.exe"],
                    "linux":   ["git"],
                    "macos":   ["git"],
                },
                "download_url": "https://git-scm.com/downloads",
                "install_note": "conda-forge DOES carry git, but installing it into a Python environment gives you a copy that exists only inside that environment. Git is a system tool; install it once, system-wide.",
                "desc": "Version control — the tool VenvStudio's own commands assume",
                            },
            {
                "name": "Code::Blocks",
                "icon": "🧱",
                "icon_key": "codeblocks",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["codeblocks.exe"],
                    "linux":   ["codeblocks"],
                    "macos":   ["codeblocks"],
                },
                "download_url": "https://www.codeblocks.org/downloads/",
                "install_note": "Not in any conda channel.",
                "desc": "C/C++ IDE — the real one, with compiler integration",
                            },
            {
                "name": "GPT4All",
                "icon": "🧠",
                "icon_key": "gpt4all",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["gpt4all.exe"],
                    "linux":   ["gpt4all"],
                    "macos":   ["gpt4all"],
                },
                "download_url": "https://www.nomic.ai/gpt4all",
                "install_note": "The PyPI package `gpt4all` is the Python BINDINGS. The desktop application is a separate download.",
                "desc": "Run language models locally — desktop chat application",
                            },
            {
                "name": "Jan",
                "icon": "🌐",
                "icon_key": "jan",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["jan.exe"],
                    "linux":   ["jan"],
                    "macos":   ["jan"],
                },
                "download_url": "https://jan.ai/",
                "install_note": "Not on PyPI or in any conda channel.",
                "desc": "Offline ChatGPT alternative — runs models on your machine",
                            },
            {
                "name": "OpenCode",
                "icon": "⌨️",
                "icon_key": "opencode",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry", "conda"],
                "package": "__system__",
                "system_app": True,
                "system_commands": {
                    "windows": ["opencode.exe"],
                    "linux":   ["opencode"],
                    "macos":   ["opencode"],
                },
                "download_url": "https://opencode.ai/",
                "install_note": "Not on PyPI or in any conda channel.",
                "desc": "Terminal-based coding agent",
                            },
            {
                "name": "RStudio",
                "icon": "🎯",
                "icon_key": "rstudio",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                # conda-forge package is "rstudio-desktop" (not "rstudio");
                # list r-base first so the R interpreter RStudio needs is
                # present in the same env.
                "download_url": "https://posit.co/download/rstudio-desktop/",
                "install_note": "rstudio-desktop exists in no channel. Plain rstudio exists ONLY in the Anaconda defaults channel, which requires a licence for commercial use. R itself IS installable and the R Console card does that, from conda-forge r-base.",
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["rstudio.exe"],
                    "linux":   ["rstudio"],
                    "macos":   ["open", "-a", "RStudio"],
                },
                "system_search_paths": {
                    "windows": [
                        r"C:\Program Files\RStudio\bin",
                        r"C:\Program Files (x86)\RStudio\bin",
                    ],
                    "linux": [
                        "/usr/lib/rstudio/bin",
                        "/usr/local/lib/rstudio/bin",
                        "/opt/rstudio/bin",
                    ],
                },
                "desc": "RStudio IDE — full R development environment",
                            },
            {
                "name": "Ollama",
                "icon": "🦙",
                "icon_key": "ollama",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                # B111 (Bayram): the conda-forge package resolves but the
                # install does not give a working Ollama here, so this
                # card sends people to the official installer instead of
                # pretending. Moved to Tools -> External Apps.
                "download_url": "https://ollama.com/download",
                "install_note": "The conda-forge package did not give a working install, so VenvStudio points at the official installer rather than leaving you with something half-installed.",
                "system_commands": {
                    "windows": ["ollama.exe", "serve"],
                    "linux":   ["ollama", "serve"],
                    "macos":   ["ollama", "serve"],
                },
                "desc": "Run local LLMs (Llama, Mistral, Gemma…) — starts Ollama server",
                "needs_console": True,
                "open_browser": "http://localhost:11434",
                "browser_delay": 3,
                            },
            {
                "name": "DBeaver",
                "icon": "🦫",
                "icon_key": "dbeaver",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "download_url": "https://dbeaver.io/download/",
                "install_note": "Neither dbeaver-ce nor plain dbeaver exists in any conda channel (same check).",
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["dbeaver.exe"],
                    "linux":   ["dbeaver"],
                    "macos":   ["open", "-a", "DBeaver"],
                },
                "system_search_paths": {
                    "windows": [
                        r"C:\Program Files\DBeaver",
                        r"C:\Program Files (x86)\DBeaver",
                    ],
                    "linux": [
                        "/usr/share/dbeaver",
                        "/opt/dbeaver",
                        "/snap/bin",
                    ],
                },
                "desc": "Universal database manager — explore SQLite, PostgreSQL, MySQL…",
                            },
            {
                "name": "Quarto",
                "icon": "📝",
                "icon_key": "quarto",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "quarto-cli",
                "command": ["-m", "quarto_cli.quarto", "preview"],
                "desc": "Publish documents, reports & dashboards from Python/R notebooks",
                "needs_console": True,
                "note": "Installs Quarto binary inside the environment (~100MB). No system install needed.",
                            },
            {
                "name": "jamovi",
                "icon": "🧩",
                "icon_key": "jamovi",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "download_url": "https://www.jamovi.org/download.html",
                "install_note": "Not in ANY conda channel. Checked with micromamba 2.9.0 on 2026-09-09 against conda-forge, bioconda, defaults, r and anaconda: jamovi exists in none of them.",
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["jamovi.exe"],
                    "linux":   ["jamovi"],
                    "macos":   ["open", "-a", "jamovi"],
                },
                "desc": "Point-and-click statistics — SPSS alternative, free & open source",
                            },
            {
                "name": "JASP",
                "icon": "📊",
                "icon_key": "jasp",
                "env_types": ["conda"],
                "package": "__system__",
                "system_app": True,
                "download_url": "https://jasp-stats.org/download/",
                "install_note": "Not in any conda channel -- same check as jamovi, same result.",
                "conda_channels": ["conda-forge"],
                "system_commands": {
                    "windows": ["JASP.exe"],
                    "linux":   ["JASP"],
                    "macos":   ["open", "-a", "JASP"],
                },
                "desc": "Bayesian & frequentist statistics — beautiful, free, open source",
                            },
            {
                "name": "Shiny",
                "icon": "✨",
                "icon_key": "shiny",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "shiny",
                "min_python": "3.11",
                # `shiny run` needs an app file; launch an inline demo app via
                # uvicorn instead (same pattern as Gradio/Dash), so the button
                # works with no project on disk.
                "command": ["-c", "from shiny import App, ui; import uvicorn; app=App(ui.page_fluid(ui.h1('Shiny is running!')), lambda i,o,s: None); uvicorn.run(app, host='127.0.0.1', port=8012)"],
                "desc": "Reactive web apps in pure Python (Posit Shiny)",
                "needs_console": True,
                "open_browser": "http://localhost:8012",
                "browser_delay": 3,
                            },
            {
                "name": "NiceGUI",
                "icon": "🎯",
                "icon_key": "nicegui",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "nicegui",
                "min_python": "3.11",
                "command": ["-c", "from nicegui import ui; ui.label('NiceGUI is running!'); ui.run(port=8080)"],
                "desc": "Web-based UI with Python — buttons, charts, 3D & more",
                "needs_console": True,
                "open_browser": "http://localhost:8080",
                "browser_delay": 3,
                            },
            {
                "name": "Bokeh",
                "icon": "🌈",
                "icon_key": "bokeh",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "bokeh",
                "min_python": "3.12",
                "command": ["-m", "bokeh", "serve", "--show"],
                "desc": "Interactive visualization server for modern browsers",
                "needs_console": True,
                "open_browser": "http://localhost:5006",
                "browser_delay": 3,
                            },
            {
                "name": "Chainlit",
                "icon": "💬",
                "icon_key": "chainlit",
                "env_types": ["venv", "uv", "hatch", "pdm", "poetry"],
                "package": "chainlit",
                "min_python": "3.10",
                "max_python": "3.13",
                "command": ["-m", "chainlit", "hello", "-h"], # headless: VenvStudio opens the browser itself via "open_browser"; without this the app opens one too (Bayram, 2026-08-18)
                "desc": "Build conversational LLM/chat UIs quickly",
                "needs_console": True,
                "open_browser": "http://localhost:8000",
                "browser_delay": 4,
                            },
        ]

        self.launcher_cards = {}
        self.launcher_grid_widget = QWidget()
        self.launcher_grid_widget.setLayout(self.launcher_grid)
        # B107: cards whose button only opens a download page moved to
        # Tools -> External Apps. The definitions stay in this ONE list and
        # the dialog reads them from here.
        self.launcher_grid_apps = [a for a in self.app_definitions
                                   if not a.get("download_url")]
        for i, app in enumerate(self.launcher_grid_apps):
            card = self._create_app_card(app)
            self.launcher_grid.addWidget(card, i // 3, i % 3)
            self.launcher_cards[app["name"]] = card
        self._launcher_container_layout = layout  # keep ref for rebuild
        layout.addWidget(self.launcher_grid_widget)
        layout.addStretch()

        scroll.setWidget(container)
        # B109 (Bayram: "launcher da gorunmuyor"). The tab opened showing the
        # LAST cards -- DBeaver, jamovi, JASP, Bokeh, Chainlit -- with the
        # first eighteen above the fold and no obvious sign the view was
        # scrolled. Measured: 25 cards in the grid, all visible, container
        # 1964px tall in a ~900px viewport, so nothing was missing; the
        # scrollbar simply started at the bottom.
        #
        # Qt puts a fresh QScrollArea at the top, but this one is filled after
        # the widget is set and inside a tab that is built before it is shown,
        # and the position ends up at the end. Keeping a reference and pinning
        # it to 0 is the whole fix -- and the reference is what _update_...
        # needs anyway if the view should ever return to the top after a
        # rebuild.
        self.launcher_scroll = scroll
        scroll.verticalScrollBar().setValue(0)
        return scroll

    def _create_app_card(self, app_def: dict) -> QFrame:
        """Create a single app launcher card."""
        card = QFrame()
        card.setObjectName("card")
        card.setMinimumHeight(200)
        card.setMaximumHeight(280)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        card.setStyleSheet("""
            QFrame#card {
                background-color: rgba(137, 180, 250, 0.05);
                border: 1px solid #313244;
                border-radius: 12px;
                padding: 12px;
            }
            QFrame#card:hover {
                border: 1px solid #89b4fa;
                background-color: rgba(137, 180, 250, 0.1);
            }
        """)

        layout = QVBoxLayout(card)
        layout.setSpacing(8)

        # Educational: Build tooltip from LAUNCHER_TOOLTIPS
        tooltip_text = trd(LAUNCHER_TOOLTIPS, "launch", app_def.get("icon_key", ""), app_def["desc"])

        # Icon + Name
        header = QHBoxLayout()
        icon_label = QLabel(app_def["icon"])
        icon_label.setFont(QFont("Segoe UI", 28))
        icon_label.setToolTip(tooltip_text)
        header.addWidget(icon_label)

        name_label = QLabel(app_def["name"])
        name_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        name_label.setToolTip(tooltip_text)
        header.addWidget(name_label, 1)
        layout.addLayout(header)

        # Description
        desc = QLabel(trd({}, "app", app_def.get("icon_key", ""),
                          app_def["desc"]))
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        desc.setToolTip(tooltip_text)
        layout.addWidget(desc)

        # ── N46 (Bayram, 2026-08-27): Learn link ──────────────────────────
        #
        # N45 took the reader from a Learn snippet into an editor; this is the
        # other direction. Someone looking at the JupyterLab card and wondering
        # what it is has the answer one tab away, and no way to get there.
        #
        # The mapping is written out by hand below rather than matched on the
        # app's name. Name matching has misfired twice in this session alone
        # (pixi resolving to an unrelated program, the "jupyter" substring
        # guard missing Voila), and here it would fail quietly: a renamed app
        # would simply stop offering the link, with nothing to notice.
        #
        # Only apps with a genuine topic appear. An app with no entry gets no
        # button -- better than a link that lands on something unrelated.
        _LEARN_FOR_APP = {
            # Fourteen of these have a topic written for them by name — the
            # "— How to Use" series. Those are exact, not guesses.
            "JupyterLab":         "JupyterLab — How to Use",
            "Spyder IDE":         "Spyder IDE — How to Use",
            "Streamlit":          "Streamlit — How to Use",
            "Gradio":             "Gradio — How to Use",
            "MLflow UI":          "MLflow — How to Use",
            "TensorBoard":        "TensorBoard — How to Use",
            "Marimo":             "Marimo — How to Use",
            "Datasette":          "Datasette — How to Use",
            "Ollama":             "Ollama — How to Use",
            "Quarto":             "Quarto — How to Use",
            "Shiny":              "Shiny — How to Use",
            "NiceGUI":            "NiceGUI — How to Use",
            "Bokeh":              "Bokeh — How to Use",
            "Chainlit":           "Chainlit — How to Use",
            "Dash":               "Dash — How to Use",
            "Panel":              "Panel — How to Use",
            "Voilà":            "Voilà — How to Use",

            # The rest have no page of their own, so they point at the topic
            # that actually covers them. Each of these titles was read out of
            # learn_content.py, never invented.
            "Jupyter Notebook":   "Jupyter Notebooks",
            "IPython":            "Jupyter Notebooks",
            "FastAPI":            "FastAPI — Modern Async APIs",
            "Orange Data Mining": "Scikit-learn — Classical ML",

            # Dash, Panel and Voilà had no page either, until Bayram pointed
            # out that the answer was to WRITE one rather than to link
            # sideways. Their topics now exist in learn_content.py.
            #
            # Still absent: R Console, RStudio, jamovi, JASP, DBeaver — none
            # of them is a Python package, and Learn has nothing about them
            # yet. A button landing on a loosely related page is worse than
            # no button: the reader clicks expecting THIS app explained.
        }

        _learn_topic = _LEARN_FOR_APP.get(app_def["name"], "")

        # Links toggle — lazy load from JSON only on first click
        _app_name_for_links = app_def["name"]
        _link_defs = [
            ("site",     "🌐 Site",    "#a6e3a1"),
            ("docs",     "📖 Docs",    "#89b4fa"),
            ("youtube",  "▶ YouTube",  "#f38ba8"),
            ("github",   "🐙 GitHub",  "#cba6f7"),
            ("twitter",  "𝕏",          "#74c7ec"),
            ("linkedin", "in",         "#89dceb"),
            ("discord",  "💬 Discord", "#b4befe"),
            ("pypi",     "📦 PyPI",    "#fab387"),
        ]
        _links_container = QWidget()
        _links_container.setVisible(False)
        _lc_layout = QHBoxLayout(_links_container)
        _lc_layout.setContentsMargins(0, 2, 0, 0)
        _lc_layout.setSpacing(3)
        _lc_layout.addStretch()  # placeholder until loaded

        _toggle_row = QHBoxLayout()
        _toggle_row.setContentsMargins(0, 0, 0, 0)
        _toggle_btn = QPushButton("🔗 " + tr("links"))
        _toggle_btn.setFixedHeight(18)
        _toggle_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {self._c()['fg_muted']}; "
            f"border: none; font-size: 11px; padding: 0; }}"
            f"QPushButton:hover {{ color: {self._c()['fg']}; }}"
        )
        _toggle_btn.setCursor(Qt.PointingHandCursor)

        def _make_lazy_toggle(btn, container, app_name, defs):
            _loaded = [False]
            def _toggle():
                _vis = not container.isVisible()
                # Lazy load: only read JSON on first open
                if _vis and not _loaded[0]:
                    _loaded[0] = True
                    try:
                        import json as _j, os as _o, sys as _s
                        _p = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)),
                                          "launcher_links.json")
                        if not _o.path.exists(_p) and getattr(_s, "_MEIPASS", None):
                            # Frozen builds (PyInstaller): data lives under _MEIPASS
                            _p = _o.path.join(_s._MEIPASS, "src", "gui",
                                              "launcher_links.json")
                        with open(_p, "r", encoding="utf-8") as _f:
                            _all = _j.load(_f)
                        _links = _all.get(app_name, {})
                    except Exception as _e:
                        # Do NOT fail silently: this exact silence hid the
                        # missing-JSON-in-AppImage bug for a long time.
                        import logging as _lg
                        _lg.getLogger("venvstudio.gui.launcher").warning(
                            f"⚠️ [Launcher] links JSON load failed ({_e}) — "
                            f"tried: {_p}"
                        )
                        _links = {}
                    # Clear placeholder stretch
                    while container.layout().count():
                        _item = container.layout().takeAt(0)
                        if _item.widget():
                            _item.widget().deleteLater()
                    # Add link buttons
                    _has_any = False
                    for _key, _label, _color in defs:
                        _url = _links.get(_key)
                        if not _url:
                            continue
                        _has_any = True
                        _lb = QPushButton(_label)
                        _lb.setFixedHeight(19)
                        _lb.setStyleSheet(
                            f"QPushButton {{ background: transparent; color: {_color}; "
                            f"border: none; font-size: 11px; padding: 0 3px; }}"
                            f"QPushButton:hover {{ text-decoration: underline; color: white; }}"
                        )
                        _lb.setCursor(Qt.PointingHandCursor)
                        _lb.clicked.connect(lambda _, u=_url: __import__('src.utils.platform_utils', fromlist=['open_url']).open_url(u))
                        container.layout().addWidget(_lb)
                    container.layout().addStretch()
                    if not _has_any:
                        # No links for this app — hide toggle button
                        btn.setVisible(False)
                        return
                container.setVisible(_vis)
                btn.setText("🔗 " + tr("links_2")
                            + (" ∨" if _vis else " ›"))
            return _toggle

        _toggle_btn.clicked.connect(
            _make_lazy_toggle(_toggle_btn, _links_container, _app_name_for_links, _link_defs)
        )

        # The Learn button sits beside the Links toggle rather than inside it:
        # everything in that container opens a browser, this one stays in the
        # application, and it should be visible without a click.
        if _learn_topic:
            _learn_btn = QPushButton("📖 " + tr("nav_learn"))
            _learn_btn.setFixedHeight(19)
            _learn_btn.setStyleSheet(
                f"QPushButton {{ background: transparent; "
                f"color: {self._c()['accent']}; border: none; font-size: 11px; "
                f"padding: 0 6px; }}"
                f"QPushButton:hover {{ text-decoration: underline; color: white; }}")
            _learn_btn.setCursor(Qt.PointingHandCursor)
            _learn_btn.setToolTip(
                tr("open_the_learn_topic_covering").format(p0=app_def['name']))
            _learn_btn.clicked.connect(
                lambda _=None, t=_learn_topic: self._open_learn_topic(t))
        _toggle_row.addWidget(_toggle_btn)
        if _learn_topic:
            _toggle_row.addWidget(_learn_btn)
        _toggle_row.addStretch()
        layout.addLayout(_toggle_row)
        layout.addWidget(_links_container)

        # Set card-level tooltip too
        card.setToolTip(tooltip_text)

        # Status label
        status = QLabel("")
        status.setObjectName(f"status_{app_def['name']}")
        # Must wrap: the longest status text ("Latest version needs Python
        # 3.11-3.13 - pip will use an older compatible release") otherwise
        # forces a huge minimum width on whichever grid column holds it,
        # squeezing the columns whose cards only carry short text.
        status.setWordWrap(True)
        status.setStyleSheet(f"font-size: {self._c()['fs_tiny']}px;")
        layout.addWidget(status)

        layout.addStretch()

        # Buttons row 1: Launch + Copy Command
        btn_layout = QHBoxLayout()

        launch_btn = QPushButton(f"▶ {tr('launch_app').format(app=app_def['name'])}"
                                 if '{app}' in tr('launch_app') else f"▶ Launch")
        launch_btn.setObjectName("success")
        launch_btn.clicked.connect(lambda checked, a=app_def: self._launch_app(a))
        btn_layout.addWidget(launch_btn)

        # "Open Script" button for framework apps (Dash, Gradio, FastAPI etc.)
        if app_def.get("script_launcher", False):
            script_btn = QPushButton("📂 " + tr("open_script"))
            script_btn.setObjectName("secondary")
            script_btn.setToolTip(tr("select_a_py_file_to_run"))
            script_btn.clicked.connect(lambda checked, a=app_def: self._launch_script(a))
            btn_layout.addWidget(script_btn)

        # Educational: Copy Command button — compact, visible icon button
        copy_cmd_btn = QPushButton("📋")
        copy_cmd_btn.setFixedWidth(38)
        copy_cmd_btn.setFixedHeight(32)
        copy_cmd_btn.setStyleSheet(
            "QPushButton { background-color: #313244; border: 1px solid #45475a; "
            "border-radius: 6px; font-size: 16px; padding: 0px; }"
            "QPushButton:hover { background-color: #45475a; border-color: #89b4fa; }"
        )

        # Build install + run commands (env-type aware)
        pkg_name = app_def["package"]
        _env_type = getattr(self, "_current_env_type", "venv")
        is_system_app = app_def.get("system_app", False)

        if is_system_app:
            # System apps: show system-level commands, not pip
            from src.utils.platform_utils import get_platform as _gp
            _plat = _gp()
            _sys_cmds = app_def.get("system_commands", {})
            _cmd_list = _sys_cmds.get(_plat, _sys_cmds.get("linux", []))
            _conda_pkgs = app_def.get("conda_packages", [])

            if _conda_pkgs and _env_type == "conda":
                _channels = app_def.get("conda_channels", ["conda-forge"])
                _ch_flag = " ".join(f"-c {c}" for c in _channels)
                install_cmd = f"conda install {_ch_flag} {' '.join(_conda_pkgs)}"
            elif _conda_pkgs:
                _channels = app_def.get("conda_channels", ["conda-forge"])
                _ch_flag = " ".join(f"-c {c}" for c in _channels)
                install_cmd = f"conda install {_ch_flag} {' '.join(_conda_pkgs)}"
            else:
                install_cmd = f"Install {app_def['name']} from official website"

            run_cmd = " ".join(_cmd_list) if _cmd_list else app_def["name"].lower()
        else:
            _install_prefixes = {
                "venv": "pip install", "uv": "uv pip install",
                "poetry": "poetry add",
                "conda": "conda install", "pipx": "pipx install",
            }
            install_cmd = f"{_install_prefixes.get(_env_type, 'pip install')} {pkg_name}"
            run_parts = app_def.get("command", [])
            if run_parts:
                run_cmd = "python " + " ".join(run_parts)
            else:
                run_cmd = f"python -m {pkg_name}"

        copy_cmd_btn.setToolTip(
            tr("p_style_font_size_13px_font").format(p0=app_def['name'], install_cmd=install_cmd, run_cmd=run_cmd)
        )
        copy_cmd_btn.clicked.connect(
            lambda checked, ic=install_cmd, rc=run_cmd, nm=app_def["name"]: self._copy_launcher_commands(ic, rc, nm)
        )
        btn_layout.addWidget(copy_cmd_btn)

        layout.addLayout(btn_layout)

        # Buttons row 2: Uninstall + Shortcut
        btn_layout2 = QHBoxLayout()

        uninstall_btn = QPushButton(f"🗑 {tr('uninstall')}")
        uninstall_btn.setObjectName("danger")
        uninstall_btn.setVisible(False)
        uninstall_btn.clicked.connect(lambda checked, a=app_def: self._uninstall_app(a))
        btn_layout2.addWidget(uninstall_btn)

        shortcut_btn = QPushButton(f"📌 {tr('create_shortcut') if tr('create_shortcut') != 'create_shortcut' else 'Shortcut'}")
        shortcut_btn.setObjectName("secondary")
        shortcut_btn.setVisible(False)
        shortcut_btn.clicked.connect(lambda checked, a=app_def: self._create_desktop_shortcut(a))
        btn_layout2.addWidget(shortcut_btn)

        layout.addLayout(btn_layout2)

        # Store refs
        card._app_def = app_def
        card._status_label = status
        card._launch_btn = launch_btn
        card._uninstall_btn = uninstall_btn
        card._shortcut_btn = shortcut_btn
        card._copy_cmd_btn = copy_cmd_btn

        return card

    def _update_launcher_status(self):
        """Update launcher cards to show installed/not-installed status."""
        # Drop any per-env conda "installed" caches so status reflects the
        # CURRENT disk state. Without this, deleting + recreating an env at
        # the same path kept showing stale "Installed (conda-forge)" (e.g.
        # R appeared installed in a fresh conda1 until VS restarted).
        for _attr in [a for a in list(vars(self))
                      if a.startswith("_conda_installed_cache_")]:
            delattr(self, _attr)
        # Get current env Python version — use cache to avoid subprocess on every call
        env_py_version = None
        if self.pip_manager:
            venv_key = str(self.pip_manager.venv_path)
            if venv_key in self._launcher_py_version_cache:
                env_py_version = self._launcher_py_version_cache[venv_key]
            else:
                _env_type = getattr(self, "_current_env_type", "venv")
                # N7: Hatch/PDM/Pixi don't have /bin/python — read from marker
                if _env_type in ("hatch", "pdm", "pixi"):
                    try:
                        import json as _json
                        _marker = self.pip_manager.venv_path / ".venvstudio_env"
                        if _marker.exists():
                            with open(_marker) as _mf:
                                _mdata = _json.load(_mf)
                            _ver_str = _mdata.get("python_version", "")
                            if _ver_str:
                                env_py_version = tuple(int(x) for x in _ver_str.split(".")[:2])
                    except Exception:
                        pass
                    if env_py_version is None:
                        import sys
                        env_py_version = (sys.version_info.major, sys.version_info.minor)
                    self._launcher_py_version_cache[venv_key] = env_py_version
                else:
                    try:
                        python_exe = get_python_executable(self.pip_manager.venv_path)
                        from src.utils.platform_utils import subprocess_args
                        result = subprocess.run(
                            [str(python_exe), "--version"],
                            **subprocess_args(capture_output=True, text=True, timeout=5)
                        )
                        ver_str = (result.stdout.strip() or result.stderr.strip()).replace("Python ", "")
                        env_py_version = tuple(int(x) for x in ver_str.split(".")[:2])
                        self._launcher_py_version_cache[venv_key] = env_py_version
                    except Exception:
                        pass

        for name, card in self.launcher_cards.items():
            app_def = card._app_def
            pkg = app_def["package"].lower()
            is_system_app = app_def.get("system_app", False)

            # Update copy command tooltip for current env type
            _env_type = getattr(self, "_current_env_type", "venv")
            if hasattr(card, "_copy_cmd_btn"):
                _pkg_name = app_def["package"]
                if is_system_app:
                    from src.utils.platform_utils import get_platform as _gp_upd
                    _plat_upd = _gp_upd()
                    _sys_cmds_upd = app_def.get("system_commands", {})
                    _cmd_list_upd = _sys_cmds_upd.get(_plat_upd, _sys_cmds_upd.get("linux", []))
                    _conda_pkgs_upd = app_def.get("conda_packages", [])
                    if _conda_pkgs_upd:
                        _channels_upd = app_def.get("conda_channels", ["conda-forge"])
                        _ch_flag_upd = " ".join(f"-c {c}" for c in _channels_upd)
                        _ic = f"conda install {_ch_flag_upd} {' '.join(_conda_pkgs_upd)}"
                    else:
                        _ic = f"Install {app_def['name']} from official website"
                    _rc = " ".join(_cmd_list_upd) if _cmd_list_upd else app_def["name"].lower()
                else:
                    _ip = {
                        "venv": "pip install", "uv": "uv pip install",
                        "poetry": "poetry add",
                        "conda": "conda install", "pipx": "pipx install",
                    }
                    _ic = f"{_ip.get(_env_type, 'pip install')} {_pkg_name}"
                    _rp = app_def.get("command", [])
                    _rc = ("python " + " ".join(_rp)) if _rp else f"python -m {_pkg_name}"
                card._copy_cmd_btn.setToolTip(
                    tr("p_style_font_size_13px_font_2").format(p0=app_def['name'], ic=_ic, rc=_rc)
                )
                # Update click handler with new commands
                try:
                    card._copy_cmd_btn.clicked.disconnect()
                except Exception:
                    pass
                card._copy_cmd_btn.clicked.connect(
                    lambda checked, ic=_ic, rc=_rc, nm=app_def["name"]: self._copy_launcher_commands(ic, rc, nm)
                )

            # System apps: detect via installer's get_exe_path (more thorough than shutil.which)
            if is_system_app:
                # ── Conda env: check conda packages ──────────────────────
                _env_type = getattr(self, "_current_env_type", "venv")
                _env_path = (self.pip_manager.venv_path
                             if self.pip_manager else None)
                if _env_type == "conda" and _env_path:
                    from src.core.micromamba_installer import list_conda_packages
                    _conda_pkgs = app_def.get("conda_packages", [])
                    if _conda_pkgs:
                        # Use cached set to avoid repeated subprocess per card
                        _cache_key = f"_conda_installed_cache_{_env_path}"
                        if not hasattr(self, _cache_key):
                            setattr(self, _cache_key,
                                    {p.get("name", "").lower()
                                     for p in list_conda_packages(_env_path)})
                        _installed = getattr(self, _cache_key)
                        _found = _conda_pkgs[-1].lower() in _installed
                        status = card._status_label
                        card._launch_btn.setEnabled(True)
                        card._launch_btn.setStyleSheet("")
                        # Both buttons were hidden unconditionally here, so
                        # a conda-installed app (R Console via r-base) offered
                        # no way to remove it and no desktop shortcut, unlike
                        # every other installed card. _uninstall_app now routes
                        # system apps to micromamba remove, and
                        # _create_desktop_shortcut targets the executable the
                        # conda package installed inside the env.
                        card._uninstall_btn.setVisible(bool(_found))
                        card._shortcut_btn.setVisible(bool(_found))
                        if _found:
                            status.setText("✅ " + tr("installed_conda_forge"))
                            status.setStyleSheet(
                                f"color: {self._c()['success']};"
                                f" font-size: {self._c()['fs_tiny']}px;")
                        else:
                            status.setText("❌ " + tr("not_installed_click_launch_to_install_2"))
                            status.setStyleSheet(
                                f"color: {self._c()['danger']};"
                                f" font-size: {self._c()['fs_tiny']}px;")
                        continue
                    else:
                        # No conda package defined — check if available on system
                        _env_name = self.env_selector.currentText()
                        import shutil as _shutil
                        from src.utils.platform_utils import get_platform as _gp
                        _sys_cmds = app_def.get("system_commands", {})
                        _exe = (_sys_cmds.get(_gp()) or _sys_cmds.get("linux", [""]))[0]
                        _sys_found = bool(_shutil.which(_exe)) if _exe else False
                        status = card._status_label
                        if _sys_found:
                            status.setText("✅ " + tr("detected_on_system_not_in_env").format(env_name=_env_name))
                            status.setStyleSheet(
                                f"color: {self._c()['success']};"
                                f" font-size: {self._c()['fs_tiny']}px;")
                            card._launch_btn.setEnabled(True)
                        else:
                            status.setText("❌ " + tr("not_installed_click_launch_to_install_2"))
                            status.setStyleSheet(
                                f"color: {self._c()['danger']};"
                                f" font-size: {self._c()['fs_tiny']}px;")
                            card._launch_btn.setEnabled(True)
                        continue
                # ─────────────────────────────────────────────────────────

                from src.core.system_tools_installer import get_installer as _get_installer
                _icon_key = app_def.get("icon_key", "")
                # Use cache to avoid shutil.which on every status update
                if _icon_key and _icon_key in self._system_tool_cache:
                    system_found = self._system_tool_cache[_icon_key]
                else:
                    _installer = _get_installer(_icon_key)
                    if _installer:
                        system_found = _installer.is_installed()
                    else:
                        import shutil as _shutil
                        from src.utils.platform_utils import get_platform as _gp
                        _sys_cmds = app_def.get("system_commands", {})
                        _exe = (_sys_cmds.get(_gp()) or _sys_cmds.get("linux", [""]))[0]
                        system_found = bool(_shutil.which(_exe))
                    if _icon_key:
                        self._system_tool_cache[_icon_key] = system_found

                status = card._status_label
                card._launch_btn.setEnabled(True)
                card._launch_btn.setStyleSheet("")
                card._uninstall_btn.setVisible(False)
                card._shortcut_btn.setVisible(False)
                _env_name = self.env_selector.currentText()
                if system_found:
                    status.setText("✅ " + tr("detected_on_system_not_in_env").format(env_name=_env_name))
                    status.setStyleSheet(f"color: {self._c()['success']}; font-size: {self._c()['fs_tiny']}px;")
                else:
                    status.setText("⚠️ " + tr("not_found_on_system_install_separately"))
                    status.setStyleSheet(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_tiny']}px;")
                continue

            pkg_alt = pkg.replace("-", "_") if "-" in pkg else pkg.replace("_", "-")
            is_installed = pkg in self.installed_package_names or pkg_alt in self.installed_package_names

            # Check Python version compatibility
            py_incompatible = False
            if env_py_version:
                max_py = app_def.get("max_python")
                min_py = app_def.get("min_python")
                if max_py:
                    max_parts = tuple(int(x) for x in max_py.split(".")[:2])
                    if env_py_version > max_parts:
                        py_incompatible = True
                if min_py:
                    min_parts = tuple(int(x) for x in min_py.split(".")[:2])
                    if env_py_version < min_parts:
                        py_incompatible = True

            status = card._status_label
            if py_incompatible and not is_installed:
                py_range = ""
                if min_py and max_py:
                    py_range = f"Python {min_py}–{max_py}"
                elif max_py:
                    py_range = f"Python ≤{max_py}"
                elif min_py:
                    py_range = f"Python ≥{min_py}"
                # min_python/max_python here reflect the LATEST PyPI
                # release only -- pip's own resolver is perfectly able
                # to fall back to an OLDER, still-compatible release on
                # its own (e.g. IPython 9.x needs 3.11+, but IPython 8.x
                # works fine on 3.10 and pip picks it automatically with
                # a plain 'pip install ipython'). Hard-disabling the
                # button here blocked installs that would have actually
                # succeeded (Bayram, 2026-08-13). Warn, don't block --
                # same philosophy as N9's "Install Anyway" dialog.
                status.setText(tr("latest_version_needs_pip_will_use").format(py_range=py_range))
                status.setStyleSheet(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_tiny']}px;")
                card._launch_btn.setEnabled(True)
                card._launch_btn.setStyleSheet("")
                card._uninstall_btn.setVisible(False)
                card._shortcut_btn.setVisible(False)
            elif is_installed:
                status.setText("✅ " + tr("installed"))
                status.setStyleSheet(f"color: {self._c()['success']}; font-size: {self._c()['fs_tiny']}px;")
                card._launch_btn.setEnabled(True)
                card._launch_btn.setStyleSheet("")
                card._uninstall_btn.setVisible(True)
                card._shortcut_btn.setVisible(True)
            else:
                status.setText("❌ " + tr("not_installed_click_launch_to_install"))
                status.setStyleSheet(f"color: {self._c()['danger']}; font-size: {self._c()['fs_tiny']}px;")
                card._launch_btn.setEnabled(True)  # Will prompt install
                card._launch_btn.setStyleSheet("")
                card._uninstall_btn.setVisible(False)
                card._shortcut_btn.setVisible(False)

        # Update quick sidebar
        self._update_quick_sidebar()

    def _update_quick_sidebar(self):
        """Update sidebar buttons — show only installed apps."""
        if not hasattr(self, "_sidebar_buttons"):
            return
        # Remove old buttons
        for btn in self._sidebar_buttons.values():
            self._sidebar_layout.removeWidget(btn)
            btn.deleteLater()
        self._sidebar_buttons = {}

        for name, card in self.launcher_cards.items():
            app_def = card._app_def
            pkg = app_def["package"].lower()
            # System apps: show in sidebar if detected on system
            if app_def.get("system_app"):
                from src.core.system_tools_installer import get_installer as _get_installer
                from src.utils.platform_utils import get_platform as _gp
                import shutil as _shutil
                from pathlib import Path as _P

                _sys_cmds = app_def.get("system_commands", {})
                _exe = (_sys_cmds.get(_gp()) or _sys_cmds.get("linux", [""]))[0]

                def _in_current_conda_env(exe: str) -> bool:
                    """conda-forge installs (e.g. r-base) live INSIDE the env,
                    not on system PATH — previously such apps never appeared
                    in Quick Launch even when installed."""
                    # Use the SAME source launcher_run uses to find the env
                    # (pip_manager.venv_path) — _current_venv_path does not
                    # exist on this object, which silently skipped every app.
                    envp = None
                    _pm = getattr(self, "pip_manager", None)
                    if _pm is not None:
                        envp = getattr(_pm, "venv_path", None)
                    if not envp:
                        envp = getattr(self, "_current_venv_path", None)
                    if not envp or not exe:
                        return False
                    # NOTE: no env-type gate — the path probe alone is safe
                    # (venv Scripts never contains R.exe etc.) and the type
                    # attribute is not guaranteed on this object.
                    base = _P(envp)
                    for sub in (base / "Scripts", base / "bin",
                                base / "Library" / "bin"):
                        if (sub / exe).exists() or (sub / (exe + ".exe")).exists():
                            return True
                    return False

                _installer = _get_installer(app_def.get("icon_key", ""))
                import logging as _lg
                _qlog = _lg.getLogger("venvstudio.gui.launcher")
                _env_hit = _in_current_conda_env(_exe)
                _inst_hit = None
                if _env_hit:
                    _found = True
                elif _installer:
                    _inst_hit = _installer.is_installed()  # SINGLE call — the
                    _found = _inst_hit                     # doubled call caused
                else:                                      # visible slowdown
                    _found = bool(_shutil.which(_exe)) if _exe else False
                _qlog.debug(
                    f"[QuickLaunch] {name!r}: exe={_exe!r} env_hit={_env_hit} "
                    f"found={_found} env_path="
                    f"{getattr(getattr(self, 'pip_manager', None), 'venv_path', None)!r}"
                )
                if not _found:
                    continue  # not found — skip sidebar
            elif pkg not in self.installed_package_names:
                continue
            btn = QPushButton(app_def["icon"])
            btn.setFixedSize(48, 48)
            btn.setToolTip(tr("launch").format(name=name))
            # B183: was hardcoded Catppuccin Mocha #1e1e2e/#313244/#89b4fa
            # which kept these tiles dark even on a light theme. Use
            # palette colours so they follow the active theme.
            _c = self._c()
            _bg = _c.get("input_bg", "#1e1e2e")
            _border = _c.get("border", "#313244")
            _hover_bg = _c.get("active", _c.get("secondary", "#313244"))
            _hover_border = _c.get("accent", "#89b4fa")
            _pressed_bg = _c.get("muted", "#45475a")
            btn.setStyleSheet(
                f"QPushButton {{"
                f"  font-size: 22px;"
                f"  background-color: {_bg};"
                f"  border: 1px solid {_border};"
                f"  border-radius: 8px;"
                f"}}"
                f"QPushButton:hover {{"
                f"  background-color: {_hover_bg};"
                f"  border-color: {_hover_border};"
                f"}}"
                f"QPushButton:pressed {{"
                f"  background-color: {_pressed_bg};"
                f"}}"
            )
            btn.clicked.connect(lambda checked, a=app_def: self._launch_app(a))
            self._sidebar_layout.addWidget(btn)
            self._sidebar_buttons[name] = btn

        # Show/hide sidebar based on installed count
        self.quick_sidebar.setVisible(len(self._sidebar_buttons) > 0)

