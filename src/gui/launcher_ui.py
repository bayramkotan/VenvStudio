"""VenvStudio - Package Panel: Launcher UI Mixin
Launcher tab construction and card rendering (moved from package_panel.py):
_create_launcher_tab, _create_app_card, _update_launcher_status, _update_quick_sidebar.
"""
import os
from src.gui.flow_layout import CardGrid
from src.gui.styles import themed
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
from src.utils.data_files import load_applications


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

        # B262: as many equal columns as the window has room for.
        # B275: this was an 830-line literal, and having it inside a
        # method that builds Qt widgets is why `vs launch` could not
        # exist -- the CLI cannot import a GUI method body. It is
        # applications.json now, which both this window and the command
        # line read. Nothing else in this file changes: the cards are
        # still built from self.app_definitions exactly as before.
        self.app_definitions = load_applications()

        self.launcher_cards = {}
        # B107: cards whose button only opens a download page moved to
        # Tools -> External Apps. The definitions stay in this ONE list and
        # the dialog reads them from here.
        self.launcher_grid_apps = [a for a in self.app_definitions
                                   if not a.get("download_url")]
        for app in self.launcher_grid_apps:
            self.launcher_cards[app["name"]] = self._create_app_card(app)
        self.launcher_grid = CardGrid()
        self.launcher_grid.set_cards(list(self.launcher_cards.values()))
        self._launcher_container_layout = layout  # keep ref for rebuild
        layout.addWidget(self.launcher_grid)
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
        card.setMinimumHeight(172)
        card.setMaximumHeight(280)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(2, 0, 2, 0)
        layout.setSpacing(7)

        # Educational: Build tooltip from LAUNCHER_TOOLTIPS
        tooltip_text = trd(LAUNCHER_TOOLTIPS, "launch", app_def.get("icon_key", ""), app_def["desc"])

        # Icon + Name
        header = QHBoxLayout()
        icon_label = QLabel(app_def["icon"])
        icon_label.setStyleSheet(f"font-size: 19px; color: {self._c()['accent']};")
        icon_label.setToolTip(tooltip_text)
        header.addWidget(icon_label)

        name_label = QLabel(app_def["name"])
        name_label.setStyleSheet("font-size: 15px; font-weight: bold;")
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
                            f"QPushButton {{ background: transparent; color: {themed(_color)}; "
                            f"border: none; font-size: 11px; padding: 0 3px; }}"
                            f"QPushButton:hover {{ text-decoration: underline; }}"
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
                f"QPushButton:hover {{ text-decoration: underline; }}")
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
            "QPushButton { font-size: 15px; padding: 0px; }"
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
                            with open(_marker, encoding="utf-8") as _mf:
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
                    status.setStyleSheet(themed(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_tiny']}px;"))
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
                status.setStyleSheet(themed(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_tiny']}px;"))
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

        self._show_card_states()

        # Update quick sidebar
        self._update_quick_sidebar()

    def _show_card_states(self):
        """Say on each card what its button will do (F63).

        Every card had the same filled "Launch" button, on an application
        that is there and on one that is not, with a red line above it to
        explain that Launch means install. Now an application that is there
        has the coloured Launch, and one that is not has a quiet Install.
        What is there comes first.
        """
        for name, card in self.launcher_cards.items():
            text = card._status_label.text()
            there = text.startswith("✅")
            card._launch_btn.setObjectName("primary" if there else "secondary")
            card._launch_btn.setText(
                "▶️ " + tr("launch").format(name=name) if there
                else "📥 " + tr("install"))
            card._launch_btn.style().unpolish(card._launch_btn)
            card._launch_btn.style().polish(card._launch_btn)
            if text.startswith("❌"):
                card._status_label.setText(tr("not_installed"))
                card._status_label.setStyleSheet(
                    f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
            card._is_there = there
        self._order_cards()

    def _order_cards(self):
        """Put the installed applications first, among those this kind of
        environment can have.

        The one place that fills the grid. When the choice of cards and
        their order were made in two places, each undid the other.
        """
        if getattr(self, "launcher_grid", None) is None:
            return
        cards = getattr(self, "_cards_here", None)
        if cards is None:
            cards = list(self.launcher_cards.values())
        cards = sorted(cards, key=lambda c: not getattr(c, "_is_there", False))
        if cards != self.launcher_grid.cards():
            self.launcher_grid.set_cards(cards)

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

