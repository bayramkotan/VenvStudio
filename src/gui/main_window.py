"""
VenvStudio - Main Application Window
Modern sidebar-based layout with environment management and package panel

UI construction, env list/CRUD/export, quick launch, theming, menu bar, and
Linux-specific fixes live in the corresponding mixin files
(env_list.py, env_operations.py, env_export.py, quicklaunch.py,
window_theme.py, window_menu.py, linux_fixes.py); this file holds __init__,
core UI setup, page switching, and top-level window lifecycle.
"""

from src.utils.platform_utils import (  # B149
    env_context as _ectx, panel_env_label as _plbl)
import sys
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QDialog,
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog,
    QStackedWidget, QInputDialog, QApplication, QProgressDialog,
    QMenu, QComboBox, QStyledItemDelegate, QScrollArea,
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QAction, QColor

from src.core.venv_manager import VenvManager
from src.core.config_manager import ConfigManager
from src.gui.palette import PaletteMixin
from src.gui.flow_layout import FlowLayout
from src.gui.styles import alpha, get_theme
from src.gui.workers import (
    CloneWorker, EnvDetailWorker, DeleteWorker,
    RenameOnlyWorker, RenameFullWorker,
)
# Heavy GUI modules imported lazily in _setup_ui to speed up startup
from src.utils.platform_utils import (
    get_activate_command, open_terminal_at, get_platform,
)
from src.utils.constants import APP_NAME, APP_VERSION, UI_TOOLTIPS
from src.utils import links
from src.utils.i18n import tr, trd, ui_text

from .widgets import PathElideMiddleDelegate, SidebarButton
from .env_list import EnvListMixin
from .env_operations import EnvOperationsMixin
from .env_export import EnvExportMixin
from .quicklaunch import QuickLaunchMixin
from .window_theme import WindowThemeMixin
from .window_menu import WindowMenuMixin
from .linux_fixes import LinuxFixesMixin


# Threads that outlived closeEvent. Holding a reference here keeps Python
# from collecting a still-running QThread during interpreter teardown --
# see the note in MainWindow.closeEvent.
_ORPHANED_WORKERS = []


from src.gui.projects_page import ProjectsPageMixin
from src.utils.platform_utils import fit_table_columns as _fit_cols
from src.utils.platform_utils import host_python
from src.gui.icon_font import plain


class MainWindow(EnvListMixin, EnvOperationsMixin, EnvExportMixin, QuickLaunchMixin,
                  WindowThemeMixin, WindowMenuMixin, LinuxFixesMixin,
                  ProjectsPageMixin, PaletteMixin, QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        from src.gui import icon_font
        icon_font.install()
        # ── Logger — must be first so all subsequent calls are covered ──
        from src.utils.logger import get_logger
        self._log = get_logger("venvstudio.main_window")
        self._log.info("MainWindow.__init__ started")

        self.config = ConfigManager()
        # B184 v2: legacy "light" config values get auto-upgraded to a real
        # theme id. Older builds saved bare "light" which the styles module
        # silently treated as dark.
        try:
            _t = self.config.get("theme", "")
            if _t == "light":
                self.config.set("theme", "light-latte")
                self._log.info("migrated config theme: 'light' → 'light-latte'")
        except Exception as _e:
            self._log.debug(f"theme migration skipped: {_e}")
        self.venv_manager = VenvManager(self.config.get_venv_base_dir())
        self.selected_env = None
        self._applying_theme = False  # Guard against re-entrant / screen-change crashes

        # N78 (Bayram, 2026-08-30): time each startup step.
        #
        # On his other machines the window takes far longer to appear than here,
        # and one log showed a 27-second gap with nothing written between the
        # last tab being built and the environment list refreshing. Six calls
        # sit in that gap and any of them could be the one; sync_cache_with_disk
        # and ensure_pipx_env both touch the filesystem, and the pipx directory
        # on that machine is 279 MB.
        #
        # Naming the slow step is the whole job here -- the earlier attempt at
        # this measured tab construction, found it costs ~350 ms, and therefore
        # ruled out the wrong suspect.
        import time as _t78
        _log78 = get_logger("venvstudio.startup")
        _t_prev = _t78.perf_counter()

        def _step(name):
            nonlocal _t_prev
            _now = _t78.perf_counter()
            _log78.info(f"[Startup] {name}: {(_now - _t_prev) * 1000:.0f} ms")
            _t_prev = _now

        self._setup_window();       _step("_setup_window")
        self._setup_menubar();      _step("_setup_menubar")
        self._setup_ui();           _step("_setup_ui")
        self._apply_theme();        _step("_apply_theme")

        # ── Screen change safety: re-apply theme when moving between monitors ──
        self._connect_screen_changed(); _step("_connect_screen_changed")

        self.venv_manager.sync_cache_with_disk(); _step("sync_cache_with_disk")
        self._apply_linux_emoji_fix();            _step("_apply_linux_emoji_fix")
        self._refresh_env_list();                 _step("_refresh_env_list")

        from PySide6.QtCore import QTimer
        QTimer.singleShot(300, self._open_default_env)

        # B202: ensure_pipx_env and _check_linux_venv_module used to run
        # here, between sync_cache_with_disk and _refresh_env_list, which
        # means they ran before the window existed. MEASURED from Bayram's
        # own log on 2026-11-11, v1.6.111:
        #
        #     ensure_pipx_env           572 ms
        #     _check_linux_venv_module   74 ms
        #     __init__ total           ~2470 ms
        #
        # Neither answers a question the first frame depends on. See
        # _deferred_startup_checks for what each one is and why the pipx
        # one needs a refresh behind it.
        QTimer.singleShot(600, self._deferred_startup_checks)

        # N84 (Bayram, 2026-08-31): build the deferred pages while nobody is
        # waiting.
        #
        # Making Settings and Learn lazy took startup from 5.9s to 0.2s, but it
        # did not remove their cost -- it moved it to the first click, where it
        # is arguably worse: the window is up, you press a button, and nothing
        # responds for three seconds. Bayram also saw brief console windows
        # during that pause, which is the giveaway: the settings page runs
        # `python --version` for every interpreter it finds, and that is where
        # its two seconds go.
        #
        # So build them here instead, a moment after the window appears, while
        # the user is still reading the environment list. Qt widgets must be
        # constructed on the GUI thread, so this cannot go to a worker; a timer
        # is the honest way to do it. Startup stays fast because __init__ has
        # already returned and the window is painted before this runs.
        # 2500ms, not 1200: refreshing the environment list takes about
        # 2.2s of its own, and starting the pre-build on top of that put
        # two slow things on the same thread at once.
        QTimer.singleShot(2500, self._preload_deferred_pages)

        # B319: what the Settings page asks other programs is asked now, on a
        # thread, so building the page waits for nobody.
        import threading as _th319
        from src.core.cli_tools_manager import warm_up
        from src.gui.off_ui import StallWatch
        self._warm = _th319.Thread(target=warm_up, name="warm-up", daemon=True)
        self._warm.start()
        self._stall_watch = StallWatch(self)

        if self.config.get("check_updates", False):
            # B186 — keep timer as a member so closeEvent can stop() pending
            # fires. Plain QTimer.singleShot() can't be cancelled, and if the
            # user closes the window before the 3s elapse the callback may
            # still fire during teardown and start an orphaned QThread.
            self._check_update_timer = QTimer(self)
            self._check_update_timer.setSingleShot(True)
            self._check_update_timer.timeout.connect(self._auto_check_update)
            self._check_update_timer.start(3000)

        self._log.info("MainWindow.__init__ complete")


    def _deferred_startup_checks(self):
        """Startup work that does not have to finish before the window shows.

        B202. Two calls, 646 ms between them on Bayram's machine, both
        sitting in __init__ ahead of the first paint:

        ensure_pipx_env writes a marker file into the pipx home so the
        pipx row appears in the environment table. It is slow because
        finding pipx means looking for it -- and the answer does not
        change while the window is being drawn.

        _check_linux_venv_module asks whether python3-venv is installed.
        That matters when someone presses New Environment, not when the
        application opens, and it may put a dialog on screen -- which is
        exactly the B197 trap, where a modal question asked before
        window.show() left the AppImage catalog test looking at an empty
        frame.

        600 ms rather than 0: _open_default_env fires at 300 ms and
        _refresh_env_list has usually just finished, so this waits for the
        window to be painted and responsive instead of stealing the first
        half-second of it.

        The pipx marker is the one with a visible consequence -- without
        it there is no pipx row -- so its absence is noted BEFORE the call
        and the list is refreshed afterwards if one got written. That
        happens on a first run and never again.
        """
        _marker_missing = False
        try:
            from pathlib import Path as _P202
            from src.utils.platform_utils import get_pipx_home as _gph202
            _home = _gph202() or ""
            _marker_missing = bool(_home) and not (
                _P202(_home) / ".venvstudio_env").exists()
        except Exception:
            _marker_missing = False

        try:
            self.venv_manager.ensure_pipx_env()
        except Exception as _e:
            self._log.warning(f"[B202] ensure_pipx_env failed: {_e}")

        try:
            self._check_linux_venv_module()
        except Exception as _e:
            self._log.warning(f"[B202] _check_linux_venv_module failed: {_e}")

        if _marker_missing:
            self._log.info(
                "[B202] pipx marker was just created — refreshing the list "
                "so the row appears")
            try:
                self.venv_manager.invalidate_memory_cache()
                self._refresh_env_list()
            except Exception as _e:
                self._log.warning(f"[B202] refresh after pipx marker: {_e}")

    def _auto_check_update(self):
        """Silently check for updates on startup — runs in background thread."""
        class _UpdateWorker(QThread):
            update_found = Signal(dict)
            def run(self):
                try:
                    from src.core.updater import check_for_update
                    result = check_for_update()
                    if result.get("update_available"):
                        self.update_found.emit(result)
                except Exception:
                    pass

        # B186 — pass parent=self so the worker becomes a QObject child of
        # MainWindow. Without this, findChildren(QThread) in closeEvent can't
        # see it, and Python interpreter teardown destroys the QThread C++
        # object while the network call is still running ("QThread: Destroyed
        # while thread '' is still running" FATAL).
        self._update_worker = _UpdateWorker(self)
        self._update_worker.update_found.connect(self._on_update_found)
        self._update_worker.start()

    def _on_update_found(self, result: dict):
        """Called on main thread when an update is available."""
        reply = QMessageBox.information(
            self, "🆕 " + tr("update_available"),
            tr("venvstudio_v_is_available_you_have").format(p0=result['latest_version'], p1=result['current_version']),
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from src.utils.platform_utils import open_url
            open_url(result["release_url"])

    def _find_pipx_exe(self):
        """Same lookup order as env_dialog.py’s _find_pipx: PATH, then the
        Scripts/bin dir next to the running interpreter, then user site.
        Kept as a small standalone check here since this button doesn’t
        need the rest of that dialog’s machinery.
        """
        import shutil, os
        # B232: ask the shared lookup first. This method was a third copy of
        # the same search and the shortest of them, so the button offering to
        # install pipx stayed on screen for a user who already had it --
        # installed by pipx's own bootstrap into ~/.local/bin, which nothing
        # here looked at.
        try:
            from src.core.tool_registry import find_tool as _find_tool
            _shared = _find_tool("pipx")
            if _shared:
                return _shared
        except Exception:
            pass
        found = shutil.which("pipx") or shutil.which("pipx.exe")
        if found:
            return found
        scripts = os.path.join(os.path.dirname(sys.executable),
                                "Scripts" if sys.platform == "win32" else "bin")
        for name_ in ("pipx", "pipx.exe"):
            cand = os.path.join(scripts, name_)
            if os.path.isfile(cand):
                return cand
        try:
            import site
            user_scripts = os.path.join(
                site.getusersitepackages(), "..", "..",
                "Scripts" if sys.platform == "win32" else "bin")
            for name_ in ("pipx", "pipx.exe"):
                cand = os.path.normpath(os.path.join(user_scripts, name_))
                if os.path.isfile(cand):
                    return cand
        except Exception:
            pass
        return None

    def _update_install_pipx_visibility(self):
        """Show the button only when pipx genuinely isn’t on the system --
        hidden once found, so it doesn’t sit next to a pipx row that’s
        already there."""
        btn = getattr(self, "install_pipx_btn", None)
        if btn is None:
            return
        btn.setVisible(self._find_pipx_exe() is None)

    def _install_pipx(self):
        """Install pipx system-wide via pip, then let the normal env-list
        refresh auto-detect it -- no name, no location, no marker folder,
        matching how an already-installed pipx already shows up on its own."""
        class _PipxInstallWorker(QThread):
            finished_ok = Signal(bool, str)
            def run(self):
                import subprocess
                try:
                    from src.utils.platform_utils import subprocess_args
                    r = subprocess.run(
                        [host_python(), "-m", "pip", "install", "--user", "pipx", "-q"],
                        capture_output=True, timeout=120,
                        **subprocess_args(text=True)
                    )
                    if r.returncode == 0:
                        self.finished_ok.emit(True, "pipx installed")
                    else:
                        self.finished_ok.emit(False, (r.stderr or r.stdout or "pip install failed").strip()[:400])
                except Exception as e:
                    self.finished_ok.emit(False, str(e))

        self.install_pipx_btn.setEnabled(False)
        self.install_pipx_btn.setText(f"⏳ {tr('installing_pipx')}")
        # B186 pattern (see _auto_check_update above): parent=self so
        # closeEvent’s findChildren(QThread) can find and wait for it.
        self._pipx_install_worker = _PipxInstallWorker(self)
        self._pipx_install_worker.finished_ok.connect(self._on_pipx_install_finished)
        self._pipx_install_worker.start()

    def _on_pipx_install_finished(self, success: bool, message: str):
        self.install_pipx_btn.setEnabled(True)
        self.install_pipx_btn.setText(f"📦 {tr('install_pipx')}")
        if success:
            self._update_install_pipx_visibility()
            self._refresh_env_list(force=True)
        else:
            QMessageBox.warning(
                self, tr("could_not_install_pipx"),
                message + "\n\n" + ui_text("You can also install it yourself:")
                + "\n  pip install --user pipx"
            )

    def _c(self) -> dict:
        """Return current theme color palette with font hierarchy."""
        from src.gui.styles import get_colors
        return get_colors(
            self.config.get("theme", "dark"),
            self.config.get("font_secondary_size", 13) or self.config.get("font_size", 13),
            self.config.get("font_primary_size", 22),
            self.config.get("font_tertiary_size", 11),
        )

    def _setup_window(self):
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(900, 600)

        width  = self.config.get("window_width",  1100)
        height = self.config.get("window_height", 700)
        saved_x = self.config.get("window_x", None)
        saved_y = self.config.get("window_y", None)

        # Find the screen that contains the saved position, fallback to primary
        target_screen = None
        if saved_x is not None and saved_y is not None:
            for scr in QApplication.screens():
                if scr.geometry().contains(saved_x + width // 2, saved_y + height // 2):
                    target_screen = scr
                    break

        if target_screen is None:
            target_screen = QApplication.primaryScreen()

        avail = target_screen.availableGeometry()

        # Clamp size to available screen
        width  = min(width,  avail.width()  - 40)
        height = min(height, avail.height() - 40)
        self.resize(width, height)

        if saved_x is not None and saved_y is not None:
            # Clamp position so window is fully on screen
            x = max(avail.x(), min(saved_x, avail.x() + avail.width()  - width))
            y = max(avail.y(), min(saved_y, avail.y() + avail.height() - height))
            self.move(x, y)
        else:
            # First run — center on primary screen
            x = avail.x() + (avail.width()  - width)  // 2
            y = avail.y() + (avail.height() - height) // 2
            self.move(x, y)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(8, 16, 8, 16)
        sidebar_layout.setSpacing(2)

        brand = QHBoxLayout()
        brand.setContentsMargins(10, 0, 6, 0)
        brand.setSpacing(10)
        from src.gui.about_dialog import brand_pixmap
        _mark = brand_pixmap("venvstudio", 34, self.devicePixelRatioF())
        if _mark is not None:
            _mark_label = QLabel()
            _mark_label.setPixmap(_mark)
            brand.addWidget(_mark_label)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        self.logo_label = QLabel(APP_NAME)
        self.logo_label.setStyleSheet("font-size: 15px; font-weight: bold;")
        self.version_label = QLabel(APP_VERSION)
        self.version_label.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        brand_text.addWidget(self.logo_label)
        brand_text.addWidget(self.version_label)
        brand.addLayout(brand_text, 1)
        sidebar_layout.addLayout(brand)
        sidebar_layout.addSpacing(18)

        # F64: the box that finds everything, where the eye starts.
        self.btn_find = QPushButton("🔍  " + tr("pal.title"))
        self.btn_find.setObjectName("find")
        self.btn_find.setCursor(Qt.PointingHandCursor)
        self.btn_find.clicked.connect(self._show_palette)
        sidebar_layout.addWidget(self.btn_find)
        sidebar_layout.addSpacing(10)

        self.nav_buttons = []

        self.btn_packages = SidebarButton(tr("packages"), "\U0001f4e6")
        self.btn_packages.setChecked(True)
        self.btn_packages.setToolTip(trd(UI_TOOLTIPS, "tip", "sidebar_packages", ""))
        self.btn_packages.clicked.connect(lambda: self._switch_page(0))
        sidebar_layout.addWidget(self.btn_packages)
        self.nav_buttons.append(self.btn_packages)

        self.btn_envs = SidebarButton(tr("environments"), "\U0001f4c1")
        self.btn_envs.setToolTip(trd(UI_TOOLTIPS, "tip", "sidebar_environments", ""))
        self.btn_envs.clicked.connect(lambda: self._switch_page(1))
        sidebar_layout.addWidget(self.btn_envs)
        self.nav_buttons.append(self.btn_envs)

        self.btn_settings = SidebarButton(tr("settings"), "\u2699\ufe0f")
        self.btn_settings.setToolTip(trd(UI_TOOLTIPS, "tip", "sidebar_settings", ""))
        self.btn_settings.clicked.connect(lambda: self._switch_page(2))
        sidebar_layout.addWidget(self.btn_settings)
        self.nav_buttons.append(self.btn_settings)

        self.btn_learn = SidebarButton(tr("nav_learn"), "📚")
        self.btn_learn.setToolTip(tr("nav_learn_tip"))
        self.btn_learn.clicked.connect(lambda: self._switch_page(3))
        sidebar_layout.addWidget(self.btn_learn)
        self.nav_buttons.append(self.btn_learn)

        # B43: Projects is the counterpart of Environments -- the same kind of
        # page for the other kind of thing VenvStudio manages -- so it belongs
        # directly beneath it, which is where Bayram asked for it.
        #
        # Where it SITS and where it LISTS are two different orders, though.
        # nav_buttons is indexed by page number (`btn.setChecked(i == index)`),
        # so appending here keeps it at index 4 to match page 4, while
        # insertWidget puts it under Environments on screen. Adding it to the
        # layout next to Environments AND to the list in that position would
        # have shifted Settings and Learn, highlighting the wrong button on
        # every switch.
        self.btn_projects = SidebarButton(tr("projects"), "\U0001f5c2\ufe0f")
        self.btn_projects.setToolTip(
            tr("nav_projects_tip"))
        self.btn_projects.clicked.connect(lambda: self._switch_page(4))
        sidebar_layout.insertWidget(
            sidebar_layout.indexOf(self.btn_envs) + 1, self.btn_projects)
        self.nav_buttons.append(self.btn_projects)

        # ── Quick Launch section (visible only on Packages page) ──
        self.quick_launch_frame = QFrame()
        self.quick_launch_frame.setVisible(True)
        ql_layout = QVBoxLayout(self.quick_launch_frame)
        ql_layout.setContentsMargins(4, 8, 4, 4)
        ql_layout.setSpacing(4)

        self.ql_sep = QFrame()
        self.ql_sep.setFrameShape(QFrame.HLine)
        self.ql_sep.setStyleSheet(f"background-color: {self._c()['border']}; max-height: 1px;")
        ql_layout.addWidget(self.ql_sep)

        self.ql_title = QLabel(f"    ⚡ {tr('quick_launch')}")
        self.ql_title.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; padding: 2px 0;")
        self.ql_title.setToolTip(trd(UI_TOOLTIPS, "tip", "ql_section", ""))
        ql_layout.addWidget(self.ql_title)

        # Env selector for quick launch
        self.ql_env_selector = QComboBox()
        self.ql_env_selector.setFixedHeight(28)
        self.ql_env_selector.setStyleSheet(
            f"QComboBox {{ font-size: {self._c()['fs_small']}px; padding: 2px 8px; "
            f"background-color: {self._c()['input_bg']}; color: {self._c()['fg']}; "
            f"border: 1px solid {self._c()['border']}; border-radius: 4px; }}"
            f"QComboBox QAbstractItemView {{ background-color: {self._c()['card']}; color: {self._c()['fg']}; "
            f"selection-background-color: {self._c()['accent']}; selection-color: {self._c()['accent_fg']}; }}"
        )
        self.ql_env_selector.currentIndexChanged.connect(self._on_ql_env_changed)
        ql_layout.addWidget(self.ql_env_selector)

        # App buttons container.
        #
        # B254 (F221). This widget used to be added straight to ql_layout, so
        # an environment with more launchable apps than the sidebar is tall
        # pushed the last buttons off the bottom with no way to reach them --
        # not clipped visibly, just gone. The catalog has grown past twenty
        # launchers, so on a 768-high screen it was the common case, not the
        # edge one.
        #
        # The scroll area takes the stretch so the list uses whatever height
        # is left under the selector, and the horizontal bar stays off: these
        # buttons are full-width by design and a sideways scrollbar on a
        # sidebar is a layout bug, not a feature.
        self.ql_buttons_widget = QWidget()
        self.ql_buttons_layout = QVBoxLayout(self.ql_buttons_widget)
        self.ql_buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.ql_buttons_layout.setSpacing(2)

        self.ql_scroll = QScrollArea()
        self.ql_scroll.setWidget(self.ql_buttons_widget)
        self.ql_scroll.setWidgetResizable(True)
        self.ql_scroll.setFrameShape(QFrame.NoFrame)
        self.ql_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ql_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.ql_scroll.setStyleSheet("QScrollArea { background: transparent; }"
                                     "QScrollArea > QWidget > QWidget "
                                     "{ background: transparent; }")
        ql_layout.addWidget(self.ql_scroll, 1)

        # Stretch 1, so the scroll area added above gets the height the
        # sidebar has left rather than its own sizeHint -- without it the
        # list would scroll inside a box a few buttons tall while empty
        # sidebar sat below it. A hidden frame takes no space, so the
        # addStretch() further down still governs the other pages.
        sidebar_layout.addWidget(self.quick_launch_frame, 1)

        # ── Bookmark frame — shown only on Learn page ─────────────────────────
        self.bookmark_frame = QFrame()
        bm_layout = QVBoxLayout(self.bookmark_frame)
        bm_layout.setContentsMargins(4, 8, 4, 4)
        bm_layout.setSpacing(4)

        bm_sep = QFrame()
        bm_sep.setFrameShape(QFrame.HLine)
        bm_sep.setStyleSheet(f"background-color: {self._c()['border']}; max-height: 1px;")
        bm_layout.addWidget(bm_sep)

        bm_title = QLabel(f"    📌 {tr('bookmarks')}")
        bm_title.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; "
            "padding: 2px 0; font-weight: bold;"
        )
        bm_layout.addWidget(bm_title)

        self.bm_list_widget = QWidget()
        self.bm_list_layout = QVBoxLayout(self.bm_list_widget)
        self.bm_list_layout.setContentsMargins(0, 0, 0, 0)
        self.bm_list_layout.setSpacing(2)
        bm_layout.addWidget(self.bm_list_widget)

        self._bm_empty_lbl = QLabel("    " + tr("no_bookmarks_yet_use_bookmark_this"))
        self._bm_empty_lbl.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; padding: 4px 8px;"
        )
        self._bm_empty_lbl.setWordWrap(True)
        self.bm_list_layout.addWidget(self._bm_empty_lbl)

        self.bookmark_frame.hide()
        sidebar_layout.addWidget(self.bookmark_frame)
        sidebar_layout.addStretch()

        # B278. The strip above the licence line was empty. The two marks
        # go there, and they are buttons: the VenvStudio mark opens
        # venvstudio.com, the Kotan Tech mark opens kotan.tech.
        #
        # brand_row returns None when neither mark is installed rather
        # than an empty row, so a copy that shipped without the brand
        # assets loses the pictures and nothing else.
        from src.gui.about_dialog import brand_row
        self.brand_row = brand_row(size=26, spacing=8, parent=sidebar)
        if self.brand_row is not None:
            self.brand_row.setContentsMargins(8, 0, 8, 2)
            sidebar_layout.addWidget(self.brand_row)

        self.footer_label = QLabel("  LGPL-3.0 License")
        self.footer_label.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        sidebar_layout.addWidget(self.footer_label)
        main_layout.addWidget(sidebar)

        # Content Area
        self.stack = QStackedWidget()
        from src.gui.package_panel import PackagePanel
        # N81 (Bayram, 2026-08-30): time the four pages separately.
        #
        # The per-step timing added in v1.6.64 narrowed the slow startup
        # down to _setup_ui (5.8s on his Linux box) and cleared the two
        # filesystem calls that had been the obvious suspects. But the
        # launcher tab inside it costs 134 ms, so nearly six seconds go
        # somewhere that measurement cannot see. Four pages are built here;
        # one of them is the answer.
        import time as _t81
        _tui = _t81.perf_counter()

        def _ui_step(name):
            nonlocal _tui
            _now = _t81.perf_counter()
            try:
                self._log.info(
                    f"[Startup]   {name}: {(_now - _tui) * 1000:.0f} ms")
            except Exception:
                pass
            _tui = _now

        self.package_panel = PackagePanel(config=self.config)
        _ui_step("PackagePanel")
        # B182 follow-up: when a package / launch app / preset finishes
        # installing, refresh ONLY the current env's row (package count,
        # size, runtime) — don't kick off a full re-scan of every env on
        # disk. The full _refresh_env_list shows a "Refreshing..." banner
        # for several seconds because it re-runs subprocess scans.
        self.package_panel.env_refresh_requested.connect(self._refresh_current_env_row)
        # N9: "Create New Environment..." in the compatibility-check
        # dialog (package_ops.py) -- PackagePanel has no way to call
        # _create_env() directly, same reasoning as env_refresh_requested
        # just above.
        self.package_panel.new_environment_requested.connect(self._create_env)
        # N38: preset-card package links -> Learn page (tab_builders.py) --
        # reuses the existing bookmark-open handler, same navigation.
        self.package_panel.learn_topic_requested.connect(self._open_bookmark)
        self.package_panel._ql_update_callback = self._update_ql_buttons
        self.package_panel._ql_env_changed_callback = self._sync_ql_selector
        self.stack.addWidget(self.package_panel)             # Page 0
        self.stack.addWidget(self._create_env_page())       # Page 1
        _ui_step("env page")

        # N83 (Bayram, 2026-08-30): build these two ON FIRST VISIT, not now.
        #
        # Measurement across three releases narrowed the slow startup to these
        # exact two pages -- SettingsPage 2.0s and LearnPage 3.6s of a 5.9s
        # _setup_ui -- and neither is looked at until someone clicks its
        # button. Everything else here costs under 200ms.
        #
        # The lazy path was already written: _switch_page has had the
        # build-on-first-visit blocks, the signal wiring and the placeholder
        # swap for a long time. It simply never ran, because this method built
        # both pages first, so `self.settings_page is None` was never true --
        # and the placeholders those blocks remove were never created at all.
        #
        # Anything reaching for these attributes must therefore tolerate None.
        # window_theme.py already does (it guards both), and _switch_page
        # fills them in before the page can be seen.
        from PySide6.QtWidgets import QWidget as _PlaceholderWidget
        self.settings_page = None
        self._settings_placeholder = _PlaceholderWidget()
        self.stack.addWidget(self._settings_placeholder)     # Page 2

        self.learn_page = None
        self._learn_placeholder = _PlaceholderWidget()
        self.stack.addWidget(self._learn_placeholder)        # Page 3

        _ui_step("settings + learn placeholders")

        # B59 (Bayram, 2026-09-04: "acilista 2-3 sn beyaz" / "project
        # sekmesine nereden gecersem geceyim bir takilma oluyor").
        #
        # The comment that used to sit here said Projects was cheap to build,
        # "a table and a header", and did not touch disk until someone pressed
        # Scan. That was wrong: _create_projects_page ends with
        # _refresh_projects(), which reads every recorded project and walks
        # both its source tree and its environment to size them. With 1.5 GB
        # of environments that is seconds, and it happened HERE -- inside
        # _setup_ui, before _apply_theme, so the window sat there unstyled.
        # That is the white screen.
        #
        # It took three sessions to find because the timing step above
        # INCLUDED this line while being named after the two placeholders
        # beside it. Measured: "settings + learn placeholders: 2683 ms" for
        # two empty QWidgets. The label sent me looking at Settings and Learn.
        # Hence the split: each step now measures the thing it is named after.
        self.projects_page = None
        self._projects_placeholder = _PlaceholderWidget()
        self.stack.addWidget(self._projects_placeholder)     # Page 4
        _ui_step("projects placeholder")

        # Bookmarks live in the Learn page, which no longer exists yet. The
        # sidebar is filled when that page is built; until then it stays empty
        # rather than forcing the very construction this change avoids.

        main_layout.addWidget(self.stack, 1)

        self.statusBar().showMessage(tr("ready"))

    def _create_env_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header_layout = QHBoxLayout()
        title = QLabel(tr("virtual_environments"))
        title.setObjectName("header")
        header_layout.addWidget(title)
        header_layout.addStretch()

        refresh_btn = QPushButton(f"\U0001f504 {tr('refresh')}")
        refresh_btn.setObjectName("secondary")
        refresh_btn.setFixedHeight(36)
        refresh_btn.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_refresh", ""))
        refresh_btn.clicked.connect(lambda: self._refresh_env_list(force=True))
        self._refresh_btn = refresh_btn
        header_layout.addWidget(refresh_btn)

        # pipx is a single global tool, not something you "create" with a
        # name/location like venv/hatch/pdm/etc -- it was deliberately kept
        # out of the Create New Environment Type dropdown for that reason
        # (a named pipx entry there would be disconnected from the real
        # pipx install and show 0 apps, forever). This button covers the
        # other half: if pipx isn’t on the system at all, there was no way
        # to get it without leaving the app. Installs it in place and lets
        # the normal env-list refresh auto-detect it afterward -- no name,
        # no location, no marker folder. Hidden once pipx is found.
        self.install_pipx_btn = QPushButton(f"📦 {tr('install_pipx')}")
        self.install_pipx_btn.setObjectName("secondary")
        self.install_pipx_btn.setFixedHeight(36)
        self.install_pipx_btn.setToolTip(
            tr("install_pipx_tip"))
        self.install_pipx_btn.clicked.connect(self._install_pipx)
        header_layout.addWidget(self.install_pipx_btn)
        self._update_install_pipx_visibility()

        create_btn = QPushButton(plain(f"➕ {tr('new_environment')}"))
        create_btn.setObjectName("primary")
        create_btn.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_new_env", ""))
        create_btn.clicked.connect(self._create_env)
        create_btn.setFixedHeight(36)
        header_layout.addWidget(create_btn)
        layout.addLayout(header_layout)

        self.info_label = QLabel()
        self.info_label.setObjectName("subheader")
        # Wrap instead of overflow: with hatch/pdm/pixi added to the
        # env-type summary, this line can now have 6+ segments
        # (base dir, poetry, pipx, hatch, pdm, pixi, total) which no
        # longer fit on one line at normal window widths -- without
        # word wrap the tail (pixi + total) silently ran off the
        # right edge instead of dropping to a second line. Same fix
        # already used for manual_info_label in tab_builders.py.
        self.info_label.setWordWrap(True)
        self.info_label.setText(f"\U0001f4c2 {self.config.get_venv_base_dir()}")
        layout.addWidget(self.info_label)

        from src.gui.disk_ribbon import DiskRibbon, SizeBarDelegate
        self.disk_ribbon = DiskRibbon()
        self.disk_ribbon.picked.connect(self._pick_env_in_table)
        layout.addWidget(self.disk_ribbon)

        from src.gui.widgets import EnvTable
        self.env_table = EnvTable()
        self.env_table.setColumnCount(8)
        self.env_table.setHorizontalHeaderLabels([tr("name_2"), tr("type"), tr("path"), tr("runtime"), tr("packages"), tr("size"), tr("created"), tr("default")])
        # Column resize modes — Interactive+minWidth instead of Stretch
        # so horizontal scrollbar works properly at low resolutions
        self.env_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.env_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.env_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for col in range(3, 7):
            self.env_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.env_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.Fixed)
        self.env_table.setColumnWidth(7, 70)
        self.env_table.horizontalHeader().setStretchLastSection(False)
        _fit_cols(self.env_table)  # B269: "Varsayilan" is wider than "Default"
        # Path column uses middle-elision so long Poetry/pipx paths stay readable:
        # both the drive letter at the start and the env name at the end remain
        # visible (full path is in the cell's tooltip).
        self._path_elide_delegate = PathElideMiddleDelegate(self.env_table)
        self.env_table.setItemDelegateForColumn(2, self._path_elide_delegate)
        self._size_bar_delegate = SizeBarDelegate(self.env_table)
        self.env_table.setItemDelegateForColumn(5, self._size_bar_delegate)
        self.env_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.env_table.setSelectionMode(QTableWidget.SingleSelection)
        self.env_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.env_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.env_table.verticalHeader().setVisible(False)
        self.env_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.env_table.verticalHeader().setDefaultSectionSize(48)  # daha yüksek satır
        # B183: previous fs_base / fs_subheader sizes were too small —
        # user repeatedly asked for a bigger, bolder env table. Hardcode
        # a comfortable reading size and bold every cell via QSS so a
        # forgotten setFont() call can't dilute it.
        self.env_table.setStyleSheet(self._env_table_style())
        self.env_table.doubleClicked.connect(self._on_env_double_click)
        self.env_table.selectionModel().selectionChanged.connect(self._on_env_selected)
        # Manual user interaction (mouse click / keyboard) — hides educational cmd panel
        # if user moves to a different env. Programmatic selection (refresh) is not affected.
        self.env_table.clicked.connect(self._on_env_user_interaction)
        self.env_table.installEventFilter(self)
        self.env_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.env_table.customContextMenuRequested.connect(self._show_env_context_menu)

        # ── Column sort state ─────────────────────────────────────────────
        # Col: 0=Name 1=Type 2=Path 3=Runtime 4=Packages 5=Size 6=Created
        # -1 = default sort (type-group then alpha), otherwise click-sort.
        self._env_sort_column = -1
        self._env_sort_asc = True
        self.env_table.horizontalHeader().sectionClicked.connect(self._on_env_header_clicked)

        layout.addWidget(self.env_table)

        # ── B252 (the open B197 item): what the page says when it is empty ─
        #
        # With no environments the table was simply blank and the only hint
        # was one line in the status bar, which is the easiest thing on the
        # window to miss. A first launch, a machine with nothing installed
        # yet, or a base directory pointed somewhere wrong all look exactly
        # the same: an empty grid that gives no reason and no next step.
        self.env_empty_label = QLabel()
        self.env_empty_label.setAlignment(Qt.AlignCenter)
        self.env_empty_label.setWordWrap(True)
        self.env_empty_label.setTextFormat(Qt.RichText)
        self.env_empty_label.setVisible(False)
        layout.addWidget(self.env_empty_label)

        # Loading indicator (shown during refresh)
        self.loading_label = QLabel(f"⏳ {tr('loading_environments')}")
        self.loading_label.setAlignment(Qt.AlignCenter)
        self.loading_label.setFixedHeight(40)
        self.loading_label.setStyleSheet(
            # B120: the background was a hard-coded Catppuccin yellow with the
            # theme's foreground on top, so in a dark theme this was pale grey
            # text on yellow. It uses the palette's own warning colour now,
            # with the page background as the text colour so the contrast
            # holds whichever way round the theme runs.
            f"color: {self._c()['bg']}; font-size: {self._c()['fs_base']}px; "
            f"font-weight: bold; padding: 8px; "
            f"background-color: {self._c()['warning']}; "
            f"border-radius: 6px;"
        )
        self.loading_label.setVisible(False)
        layout.addWidget(self.loading_label)

        # ── Persistent educational command panel (ABOVE action buttons) ────
        # Hidden by default. Shown on Delete/Clone/Rename. Hidden on env change or tab switch.
        from PySide6.QtWidgets import QTextEdit as _QTE, QWidget as _QW_panel
        self._cmd_panel_widget = _QW_panel()
        _panel_layout = QVBoxLayout(self._cmd_panel_widget)
        _panel_layout.setContentsMargins(0, 0, 0, 0)
        _panel_layout.setSpacing(6)

        # B120 (Bayram: the Projects panel "bir tuhaf cikiyor", not the same
        # font or size as this one). It was not: the hints box is 18px here
        # and was 16px there. Both panels show the same thing and should look
        # the same, so both now take their numbers from _cmd_panel_style().
        #
        # And B115 again: these were hard-coded Catppuccin values -- #89b4fa,
        # #f9e2af, #181825, #cdd6f4 -- so this panel stayed dark under a light
        # theme. Projects was fixed for that yesterday and this one was
        # missed, which is the two-copies problem in its usual form.
        self._cmd_panel_title = QLabel(f"💡 {tr('command_reference')}")
        _panel_layout.addWidget(self._cmd_panel_title)

        self._cmd_panel_live = QLabel("▶️")
        self._cmd_panel_live.setWordWrap(True)
        _panel_layout.addWidget(self._cmd_panel_live)

        self._cmd_panel_hints = _QTE()
        self._cmd_panel_hints.setReadOnly(True)
        self._cmd_panel_hints.setFixedHeight(200)
        _panel_layout.addWidget(self._cmd_panel_hints)

        self._restyle_cmd_panel()

        self._cmd_panel_widget.setVisible(False)
        layout.addWidget(self._cmd_panel_widget)

        # B262: wraps, and so does the row under Projects. In one line they
        # needed 1,570 px in Turkish and 1,807 in Russian, and a layout that
        # cannot shrink is the window's MINIMUM width: on a 1366-pixel laptop
        # VenvStudio could not be made to fit the screen.
        action_layout = FlowLayout()

        self.btn_manage_pkgs = QPushButton(f"\U0001f4e6 {tr('manage_packages')}")
        self.btn_manage_pkgs.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_manage_pkgs", ""))
        self.btn_manage_pkgs.clicked.connect(self._open_package_manager)
        self.btn_manage_pkgs.setEnabled(False)
        action_layout.addWidget(self.btn_manage_pkgs)

        # N75: one source for this glyph -- see platform_utils.terminal_icon
        from src.utils.platform_utils import terminal_icon as _term_icon
        self.btn_terminal = QPushButton(f"{_term_icon()}{tr('open_terminal')}")
        self.btn_terminal.setObjectName("secondary")
        self.btn_terminal.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_terminal", ""))
        self.btn_terminal.clicked.connect(self._open_terminal)
        self.btn_terminal.setEnabled(False)
        self.btn_terminal.setMinimumWidth(120)
        action_layout.addWidget(self.btn_terminal)

        self.btn_clone = QPushButton(f"\U0001f4cb {tr('clone')}")
        self.btn_clone.setObjectName("secondary")
        self.btn_clone.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_clone", ""))
        self.btn_clone.clicked.connect(self._clone_env)
        self.btn_clone.setEnabled(False)
        action_layout.addWidget(self.btn_clone)

        self.btn_rename = QPushButton(f"✏️ {tr('rename_name')}")
        self.btn_rename.setObjectName("secondary")
        self.btn_rename.setToolTip(tr("rename_name_tip"))
        self.btn_rename.clicked.connect(self._rename_env_only)
        self.btn_rename.setEnabled(False)
        action_layout.addWidget(self.btn_rename)

        self.btn_rename_full = QPushButton(f"🔄 {tr('rename_full')}")
        self.btn_rename_full.setObjectName("secondary")
        self.btn_rename_full.setToolTip(tr("rename_full_tip"))
        self.btn_rename_full.clicked.connect(self._rename_env_full)
        self.btn_rename_full.setEnabled(False)
        action_layout.addWidget(self.btn_rename_full)

        self.btn_export = QPushButton(f"📤 {tr('export_menu')}")
        self.btn_export.setObjectName("secondary")
        self.btn_export.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_export", ""))
        self.btn_export.setEnabled(False)
        export_menu = QMenu(self.btn_export)
        export_menu.addAction("📄 requirements.txt", self._export_requirements)
        export_menu.addAction("📄 requirements-frozen.txt", self._export_frozen)
        export_menu.addSeparator()
        export_menu.addAction("🐍 environment.yml (Conda)", self._export_conda_yml)
        export_menu.addAction("📦 pyproject.toml", self._export_pyproject)
        export_menu.addAction("📊 JSON", self._export_json)
        export_menu.addSeparator()
        export_menu.addAction("🐳 Dockerfile", self._export_dockerfile)
        export_menu.addAction("🐳 docker-compose.yml", self._export_docker_compose)
        export_menu.addSeparator()
        export_menu.addAction(f"📋 {tr('copy_to_clipboard')}", self._export_clipboard)
        self.btn_export.setMenu(export_menu)
        action_layout.addWidget(self.btn_export)

        self.btn_make_default = QPushButton(f"⭐ {tr('make_default')}")
        self.btn_make_default.setObjectName("secondary")
        self.btn_make_default.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_make_default", ""))
        self.btn_make_default.clicked.connect(self._make_default_env)
        self.btn_make_default.setEnabled(False)
        action_layout.addWidget(self.btn_make_default)

        self.btn_delete = QPushButton(f"\U0001f5d1\ufe0f {tr('delete')}")
        self.btn_delete.setObjectName("danger")
        self.btn_delete.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_delete", ""))
        self.btn_delete.clicked.connect(self._delete_env)
        self.btn_delete.setEnabled(False)

        action_row = QHBoxLayout()
        action_row.addLayout(action_layout, 1)
        action_row.addWidget(self.btn_delete, 0, Qt.AlignTop)
        layout.addLayout(action_row)
        return page

    def _env_table_style(self, indent: int = 19) -> str:
        """One size up from the rest of the window (B183). The theme switch
        used to carry a second copy of this, which is the one that won."""
        size = self._c()["fs_base"] + 2
        return (f"QTableWidget {{ font-size: {size}px; color: {self._c()['fg']}; }}"
                f"QTableWidget::item {{ padding: 0px 6px; font-size: {size}px; }}"
                f"QHeaderView::section {{ font-size: {self._c()['fs_base']}px; "
                f"padding: 9px 6px 9px {indent}px; }}")

    def _hide_cmd_panel(self):
        """Hide the persistent educational command panel."""
        if hasattr(self, "_cmd_panel_widget"):
            self._cmd_panel_widget.setVisible(False)
        self._cmd_panel_env_name = None
        self._cmd_panel_sticky = False

    def _on_env_header_clicked(self, col: int):
        """Toggle sort column/direction on header click; re-populate the table."""
        # Col 7 (Default/star) is not sortable — clicking it does nothing
        if col == 7:
            return
        if getattr(self, "_env_sort_column", -1) == col:
            self._env_sort_asc = not getattr(self, "_env_sort_asc", True)
        else:
            self._env_sort_column = col
            self._env_sort_asc = True
        # Refresh with current cache (no force) — just re-sorts in memory
        self._refresh_env_list(force=False)

    def _selected_env_name(self):
        """Name in the Environments table's selected row, or None.

        B193. Two places needed this and only one had it, written inline;
        the other path simply did not record the name, which is how the
        panel came to outlive the selection it described.
        """
        try:
            _rows = self.env_table.selectionModel().selectedRows()
            if not _rows:
                return None
            return self.env_table.item(_rows[0].row(), 0).text().strip()
        except Exception:
            return None

    def _on_env_user_interaction(self, *args):
        """Called on manual user interaction (mouse click / key press) with env table.
        Hides the educational cmd panel if user moved to a different env.
        Programmatic selection changes (e.g. after refresh) do NOT trigger this.
        """
        _w = getattr(self, "_cmd_panel_widget", None)
        if _w is None or not _w.isVisible():
            return
        _cur = self._selected_env_name()
        if _cur is None:
            return
        # B193: a visible panel with no environment recorded is a path that
        # forgot to set one. Hide it rather than letting it sit there
        # describing some earlier selection -- the old code returned here
        # and that is exactly how the bug survived.
        if self._cmd_panel_env_name != _cur:
            self._hide_cmd_panel()

    def eventFilter(self, obj, event):
        """Detect keyboard arrow navigation on env_table for panel hiding."""
        from PySide6.QtCore import QEvent
        # B193: the Projects table needs the same treatment -- its panel had
        # no hide-on-selection-change logic at all. ProjectsPageMixin is
        # mixed into this class, so self.projects_table lives on the same
        # object and one event filter covers both tables.
        if hasattr(self, "projects_table") and obj is self.projects_table:
            if event.type() == QEvent.KeyRelease:
                if hasattr(self, "_on_proj_user_interaction"):
                    self._on_proj_user_interaction()
        if hasattr(self, "env_table") and obj is self.env_table:
            if event.type() == QEvent.KeyRelease:
                # After key release, Qt has updated selection — check if it moved
                self._on_env_user_interaction()
        return super().eventFilter(obj, event)

    def show_command(self, command, context: str = "",
                     panel: bool = True, vs_equivalent: str = "") -> None:
        """Surface the terminal command behind a UI action.

        Single entry point for the educational side of VenvStudio: whatever
        the user clicks, they should be able to see what they would have
        typed. Callers do not need to know whether the command panel exists
        or where the log goes.

        command: string or argv list.
        context: short label, e.g. "Install packages (env: ml)".
        panel:   also update the on-screen command panel, not just the log.
        vs_equivalent: the same operation via the `vs` CLI, if one
            exists (e.g. "vs delete ml -y") -- shown as an extra bold
            line under the raw command. Leave blank when vs has no
            equivalent for this action (e.g. clone/rename, or a conda/
            pipx create -- vs does not support those types yet).

        Does nothing when the user has turned equivalent commands off in
        Settings.
        """
        try:
            if not self.config.get("show_commands", True):
                return
        except Exception:
            pass
        if isinstance(command, (list, tuple)):
            command = " ".join(str(part) for part in command)
        command = str(command or "").strip()
        if not command:
            return
        try:
            from src.utils.logger import banner_command
            banner_command(command, context=context, vs_equivalent=vs_equivalent)
        except Exception:
            pass
        if panel and hasattr(self, "_cmd_panel_live"):
            try:
                if hasattr(self, "_cmd_panel_widget"):
                    self._cmd_panel_widget.setVisible(True)
                self._cmd_panel_sticky = True
                # B193: record WHICH environment this panel is about.
                #
                # Two paths fill this panel. _update_cmd_panel (Delete,
                # Clone, Rename) set _cmd_panel_env_name and this one never
                # did, so after Open Terminal, Open Folder or a Run Command
                # entry the name stayed None -- and _on_env_user_interaction
                # returns early on None. The panel then described pipx while
                # the selected row said dl, and no amount of clicking
                # elsewhere would clear it, because the code that clears it
                # had already given up. MEASURED: Bayram selected dl and the
                # panel still read "Entering 'pipx'".
                self._cmd_panel_env_name = self._selected_env_name()
                self._cmd_panel_live.setText(f"▶️ {command}")
            except Exception:
                pass

    def _fill_cmd_hints(self, rows):
        """Write the explanation box under the live command (B142).

        `rows` is (icon, title, body). An empty icon AND title means the body
        is a command line and gets the command styling; otherwise it is a
        heading with prose under it.

        The colours and fonts come from styles.cmd_html, the same builders
        the rest of this panel uses -- the point of B120 was that there
        should be one of those, not one per caller.
        """
        if not hasattr(self, "_cmd_panel_hints"):
            return
        try:
            from src.gui.styles import cmd_html
            import html as _h
            _b = cmd_html(self._c())
            _out = []
            for _icon, _title, _body in rows:
                if not _icon and not _title:
                    _parts = str(_body).split(None, 1)
                    _line = _b["cmd"](_h.escape(_parts[0]))
                    if len(_parts) > 1:
                        _line += " " + _b["arg"](_h.escape(_parts[1]))
                    _out.append(_b["line"](_line))
                else:
                    _out.append(_b["title"](_icon, _h.escape(ui_text(_title))))
                    if _body:
                        _out.append(_b["note"](_h.escape(ui_text(str(_body)))))
            self._cmd_panel_hints.setHtml("".join(_out))
            self._cmd_panel_hints.setVisible(True)
        except Exception:
            pass

    def _update_cmd_panel(self, action, env_type, name, env_path=""):
        """Update the persistent educational command panel on the env page."""
        if not hasattr(self, "_cmd_panel_live"):
            return
        # Show the panel (hidden by default and on env/tab changes)
        if hasattr(self, "_cmd_panel_widget"):
            self._cmd_panel_widget.setVisible(True)
        # Remember which env this panel is for — used to decide when to hide
        self._cmd_panel_env_name = name
        # Sticky: keep panel visible through auto-selection changes (e.g. post-refresh).
        # Only manual env switch (different env clicked) or tab switch hides it.
        self._cmd_panel_sticky = True
        is_win = get_platform() == "windows"

        # Build live command
        live = ""
        if action == "delete":
            if env_type == "pipx":
                live = "pipx uninstall-all  →  pipx ensurepath"
            elif env_type == "conda":
                live = f"micromamba env remove -p {env_path} --yes"
            else:
                live = (f'Remove-Item -Recurse -Force "{env_path}"'
                        if is_win else f"rm -rf {env_path}")
        elif action == "clone":
            if env_type == "pipx":
                live = f"pipx install {name}  (or pipx reinstall-all)"
            elif env_type == "poetry":
                live = "poetry lock && poetry install  (from project dir)"
            elif env_type == "conda":
                live = f"micromamba create -p <new_path> --clone {env_path} --yes"
            elif env_type == "uv":
                live = f"uv pip freeze → uv venv <new_path> → uv pip install -r"
            else:
                live = (f'Copy-Item -Recurse "{env_path}" "{env_path}-clone"'
                        if is_win else f"cp -r {env_path} {env_path}-clone")
        elif action == "rename":
            if env_type == "pipx":
                live = f"pipx uninstall {name} && pipx install <new_name>"
            elif env_type == "poetry":
                live = "edit pyproject.toml → poetry env remove --all → poetry install"
            elif env_type == "conda":
                live = f"micromamba env export -n {name} > env.yml"
            else:
                live = (f'Rename-Item "{env_path}" "<new_name>"'
                        if is_win else f"mv {env_path} <new_path>")
        elif action == "rename_display":
            live = "# VenvStudio-only label change — no shell command (writes .venvstudio_display_name)"
        self._cmd_panel_live.setText(f"▶️ {live}")

        # Same command into the log, boxed, so it survives past the moment the
        # panel is showing it. Skipped for the display-rename case, which has
        # no shell equivalent to teach.
        if live and not live.startswith("#"):
            try:
                if self.config.get("show_commands", True):
                    from src.utils.logger import banner_command
                    # `vs` CLI has a real `delete` subcommand -- this is
                    # the one action here it can actually replace 1:1,
                    # regardless of env type. clone/rename have no vs
                    # equivalent (vs does not support either yet).
                    _vs_eq = f"vs delete {name} -y" if action == "delete" else ""
                    banner_command(live,
                                   context=f"{action} {_ectx(_plbl(self) or name, bool(_plbl(self)))}".strip(),
                                   vs_equivalent=_vs_eq)
            except Exception:
                pass

        # HTML helpers
        # B120: these six were local functions with Catppuccin hex written
        # into them, which is why nothing else could reuse them and why this
        # panel did not follow a light theme. They live in styles.cmd_html
        # now and take their colours from the palette; the Projects panel
        # uses the same ones, so the two cannot look different again.
        from src.gui.styles import cmd_html as _cmd_html
        _H = _cmd_html(self._c())
        _c = _H["cmd"]
        _p = _H["arg"]
        _k = _H["ph"]
        _ttl = _H["title"]
        _ln = _H["line"]
        _nt = _H["note"]

        html = ""
        if action == "delete":
            if env_type == "pipx":
                html = (
                    _ttl("📦", "Reset pipx environment", _H["c"]["success"]) +
                    _nt("Uninstall ALL pipx apps:") +
                    _ln(_c("pipx") + " uninstall-all") +
                    _nt("Ensure PATH is set up (fresh pipx):") +
                    _ln(_c("pipx") + " ensurepath") +
                    _nt("Install new CLI apps:") +
                    _ln(_c("pipx") + " install " + _k("<package>")) +
                    _nt("List installed apps:") +
                    _ln(_c("pipx") + " list")
                )
            elif env_type == "conda":
                html = (
                    _ttl("🦎", ui_text("Delete env '{name}'", name=name), _H["c"]["accent"]) +
                    _nt("Remove by path:") +
                    _ln(_c("micromamba") + " env remove -p " + _p(env_path) + " --yes") +
                    _nt("Clean cache + unused packages:") +
                    _ln(_c("micromamba") + " clean --all --yes")
                )
            else:
                if is_win:
                    rm_main = _c("Remove-Item") + " -Recurse -Force " + _p(f'"{env_path}"')
                    rm_alt_note = "Classic cmd.exe alternative:"
                    rm_alt = _c("rmdir") + " /S /Q " + _p(f'"{env_path}"')
                else:
                    rm_main = _c("rm") + " -rf " + _p(env_path)
                    rm_alt_note = "Verbose (show each deleted file):"
                    rm_alt = _c("rm") + " -rfv " + _p(env_path)
                html = (
                    _ttl("🗑️", ui_text("Delete env '{name}'", name=name), _H["c"]["danger"]) +
                    _nt("Deactivate first (if active):") +
                    _ln(_c("deactivate")) +
                    _nt("Delete the environment folder:") +
                    _ln(rm_main) +
                    _nt(rm_alt_note) +
                    _ln(rm_alt)
                )
        elif action == "clone":
            if env_type == "pipx":
                html = (
                    _ttl("📦", ui_text("Clone '{name}' — not directly supported", name=name), _H["c"]["warning"]) +
                    _nt("pipx apps are isolated per CLI tool. To replicate on another machine:") +
                    _ln(_c("pipx") + " install " + _k(name)) +
                    _nt("Or reinstall everything (e.g. after Python upgrade):") +
                    _ln(_c("pipx") + " reinstall-all") +
                    _nt("List all installed apps:") +
                    _ln(_c("pipx") + " list")
                )
            elif env_type == "poetry":
                html = (
                    _ttl("📜", ui_text("Clone '{name}' — not directly supported", name=name), _H["c"]["warning"]) +
                    _nt("Poetry envs are tied to pyproject.toml. To replicate:") +
                    _ln(_c("cd") + " " + _p("<your-project-dir>")) +
                    _ln(_c("poetry") + " lock") +
                    _ln(_c("poetry") + " install") +
                    _nt("Or copy pyproject.toml + poetry.lock to a new project dir and run:") +
                    _ln(_c("poetry") + " install")
                )
            elif env_type == "conda":
                html = (
                    _ttl("🦎", ui_text("Clone env '{name}'", name=name), _H["c"]["accent"]) +
                    _nt("What VenvStudio runs:") +
                    _ln(_c("micromamba") + " create -p " + _p("<new_path>") + " --clone " + _p(env_path) + " --yes") +
                    _nt("Alternative — export/import via YAML:") +
                    _ln(_c("micromamba") + " env export -p " + _p(env_path) + " &gt; env.yml") +
                    _ln(_c("micromamba") + " create -p " + _p("<new_path>") + " --file env.yml")
                )
            elif env_type == "uv":
                if is_win:
                    _src_py = f"{env_path}\\Scripts\\python.exe"
                    _tgt_py = "<new_path>\\Scripts\\python.exe"
                else:
                    _src_py = f"{env_path}/bin/python"
                    _tgt_py = "<new_path>/bin/python"
                html = (
                    _ttl("⚡", ui_text("Clone env '{name}'", name=name), _H["c"]["warning"]) +
                    _nt("What VenvStudio runs:") +
                    _ln(_c("uv") + " pip freeze --python " + _p(_src_py) + " &gt; req.txt") +
                    _ln(_c("uv") + " venv " + _p("<new_path>") + " --python " + _p(_src_py)) +
                    _ln(_c("uv") + " pip install -r req.txt --python " + _p(_tgt_py))
                )
            elif is_win:
                html = (
                    _ttl("📋", ui_text("Clone env '{name}'", name=name), _H["c"]["accent"]) +
                    _nt("PowerShell:") +
                    _ln(_c("Copy-Item") + " -Recurse " + _p(f'"{env_path}"') + " " + _p(f'"{env_path}-clone"')) +
                    _nt("Reinstall packages after clone (recommended):") +
                    _ln(_c("pip") + " freeze &gt; requirements.txt &amp;&amp; " +
                        _c("pip") + " install -r requirements.txt")
                )
            else:
                html = (
                    _ttl("📋", ui_text("Clone env '{name}'", name=name), _H["c"]["accent"]) +
                    _nt("Copy the folder:") +
                    _ln(_c("cp") + " -r " + _p(env_path) + " " + _p(f"{env_path}-clone")) +
                    _nt("Reinstall packages after clone (recommended):") +
                    _ln(_c("pip") + " freeze &gt; requirements.txt &amp;&amp; " +
                        _c("pip") + " install -r requirements.txt")
                )
        elif action == "rename":
            if env_type == "pipx":
                html = (
                    _ttl("📦", ui_text("Rename '{name}' — not directly supported", name=name), _H["c"]["warning"]) +
                    _nt("pipx apps are identified by their package name. To 'rename', uninstall and reinstall:") +
                    _ln(_c("pipx") + " uninstall " + _k(name)) +
                    _ln(_c("pipx") + " install " + _p("<new_name>"))
                )
            elif env_type == "poetry":
                html = (
                    _ttl("📜", ui_text("Rename '{name}' — not directly supported", name=name), _H["c"]["warning"]) +
                    _nt("Poetry env names come from pyproject.toml. Edit the 'name' field, then:") +
                    _ln(_c("poetry") + " env remove --all") +
                    _ln(_c("poetry") + " install") +
                    _nt("Alternative: move the project folder to a new name, Poetry regenerates env.")
                )
            elif env_type == "conda":
                html = (
                    _ttl("🦎", ui_text("Rename env '{name}'", name=name), _H["c"]["accent"]) +
                    _nt("micromamba can't rename in place. Export → recreate → remove:") +
                    _ln(_c("micromamba") + " env export -n " + _p(name) + " &gt; env.yml") +
                    _ln(_c("micromamba") + " create -n " + _p("<new_name>") + " --file env.yml") +
                    _ln(_c("micromamba") + " env remove -n " + _p(name) + " --yes")
                )
            elif is_win:
                html = (
                    _ttl("✏️", ui_text("Rename env '{name}'", name=name), _H["c"]["warning"]) +
                    _nt("Rename folder (fast — but pip/python paths may break):") +
                    _ln(_c("Rename-Item") + " " + _p(f'"{env_path}"') + " " + _p('"<new_name>"')) +
                    _nt("Safer: clone with new name + delete old:") +
                    _ln(_c("Copy-Item") + " -Recurse " + _p(f'"{env_path}"') + " " + _p('"<new_path>"'))
                )
            else:
                html = (
                    _ttl("✏️", ui_text("Rename env '{name}'", name=name), _H["c"]["warning"]) +
                    _nt("Rename folder (fast — but pip/python paths may break):") +
                    _ln(_c("mv") + " " + _p(env_path) + " " + _p("<new_path>")) +
                    _nt("Safer: clone with new name + delete old:") +
                    _ln(_c("cp") + " -r " + _p(env_path) + " " + _p("<new_path>"))
                )
        self._cmd_panel_hints.setHtml(html)

    def _build_deferred_page(self, index: int, show_cursor: bool = True):
        """Construct page 2 (Settings) or 3 (Learn) if it does not exist yet.

        N84: shows a busy cursor when the user is waiting on it, because
        building either takes seconds -- two for Settings, which runs
        `python --version` over every interpreter it can find, and four for
        Learn. Without it the window stops answering and reads as a crash.

        `show_cursor=False` for the background pre-build: there the user has
        asked for nothing, and a spinner over an application they are already
        using looks like a fault rather than progress. Bayram saw exactly that
        -- the cursor stuck from startup until he clicked something.
        """
        if index == 2 and self.settings_page is None:
            if show_cursor:
                QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                from src.gui.off_ui import off_ui
                from src.gui.settings_page import SettingsPage
                off_ui(self._warm.join, 20)
                if self.settings_page is not None:
                    return          # built while this waited
                self.settings_page = SettingsPage(self.config)
                self.settings_page.theme_changed.connect(self._on_theme_changed)
                self.settings_page.font_changed.connect(self._on_font_changed)
                self.settings_page.settings_saved.connect(self._on_settings_saved)
                # Learn multi-language, phase 6. language_changed has been
                # emitted since the language picker was added and NOTHING was
                # connected to it -- so changing the language left the one
                # page that is nothing but text in the old one until restart.
                self.settings_page.language_changed.connect(
                    self._on_language_changed)
                self.stack.removeWidget(self._settings_placeholder)
                self.stack.insertWidget(2, self.settings_page)
                self._settings_placeholder.deleteLater()
            finally:
                if show_cursor:
                    QApplication.restoreOverrideCursor()

        elif index == 4 and self.projects_page is None:
            # B59: same treatment as Settings and Learn. Building it means
            # walking every project's tree, so it waits until someone asks to
            # see it -- and shows the busy cursor when they do.
            if show_cursor:
                QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.projects_page = self._create_projects_page()
                self.stack.removeWidget(self._projects_placeholder)
                self.stack.insertWidget(4, self.projects_page)
                self._projects_placeholder.deleteLater()
            finally:
                if show_cursor:
                    QApplication.restoreOverrideCursor()

        elif index == 3 and self.learn_page is None:
            if show_cursor:
                QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                from src.gui.learn_page import LearnPage
                self.learn_page = LearnPage(self._c, config=self.config)
                self.learn_page.install_packages_requested.connect(
                    self._on_learn_install)
                self.learn_page.bookmark_changed.connect(self._refresh_bookmarks)
                self.stack.removeWidget(self._learn_placeholder)
                self.stack.insertWidget(3, self.learn_page)
                self._learn_placeholder.deleteLater()
            finally:
                if show_cursor:
                    QApplication.restoreOverrideCursor()
            from PySide6.QtCore import QTimer
            QTimer.singleShot(100, lambda: self._refresh_bookmarks(
                list(self.learn_page._bookmarks)))

    def _preload_deferred_pages(self):
        """Build the Settings and Learn pages before anyone asks for them.

        N84: harmless if the user got there first -- _switch_page builds
        whichever page is missing and this then finds nothing to do. Failures
        are logged and swallowed: a page that cannot be pre-built will simply
        be built on its first visit, exactly as before.
        """
        import time as _t84
        from PySide6.QtCore import QTimer as _QT84

        _idx, _name = (2, "Settings") if self.settings_page is None else \
                      (3, "Learn") if self.learn_page is None else (0, "")
        if not _idx:
            return          # both already exist -- the user got there first
        if _idx == 2 and self._warm.is_alive():
            _QT84.singleShot(300, self._preload_deferred_pages)
            return

        try:
            _t = _t84.perf_counter()
            self._build_deferred_page(_idx, show_cursor=False)
            self._log.info(
                f"[Startup] pre-built {_name} page: "
                f"{(_t84.perf_counter() - _t) * 1000:.0f} ms")
        except Exception as e:
            self._log.warning(f"[Startup] could not pre-build {_name}: {e!r}")
            return          # do not loop on a page that keeps failing

        # One page per call, with a gap between. Building both back to back
        # froze the window for six seconds; this way the event loop runs in
        # between and a click during the pause is answered.
        if self.settings_page is None or self.learn_page is None:
            _QT84.singleShot(400, self._preload_deferred_pages)

    def _switch_page(self, index):
        page_names = {0: "Packages", 1: "Environments", 2: "Settings",
                      3: "Learn", 4: "Projects"}
        # B103 (Bayram: "Project sekmesine basinca ya da cikinca bir yavaslik
        # ve takilma var"). The old line logged only that a switch happened,
        # so the gap between two of them mixed the freeze with the time the
        # user spent reading the page -- unmeasurable. This times the switch
        # itself, and names the page being LEFT as well as the one being
        # entered, because the complaint is about both directions and nothing
        # so far could tell them apart.
        import time as _t_sw
        _sw_t0 = _t_sw.perf_counter()
        _from = page_names.get(getattr(self, "_current_page_index", -1), "?")
        self._log.debug(f"_switch_page → {page_names.get(index, index)} (index={index})")

        # Leaving the page means the user has moved on from whatever the
        # command strip was reporting; the log keeps the full history.
        if self.package_panel is not None:
            try:
                self.package_panel._set_env_cmd_strip("")
            except Exception:
                pass

        # Lazy-build PackagePanel on first visit
        if index == 0 and self.package_panel is None:
            from src.gui.package_panel import PackagePanel
            self.package_panel = PackagePanel(config=self.config)
            self.package_panel.env_refresh_requested.connect(self._refresh_current_env_row)
            self.package_panel.new_environment_requested.connect(self._create_env)
            self.package_panel.learn_topic_requested.connect(self._open_bookmark)
            self.package_panel._ql_update_callback = self._update_ql_buttons
            self.package_panel._ql_env_changed_callback = self._sync_ql_selector
            self.stack.removeWidget(self._packages_placeholder)
            self.stack.insertWidget(0, self.package_panel)
            self._packages_placeholder.deleteLater()
            # Load env list into panel
            if hasattr(self, '_last_env_list'):
                if self.package_panel is not None: self.package_panel.populate_env_list(self._last_env_list)
            # Open selected env if any
            if self.selected_env:
                from pathlib import Path as _Path
                _env = _Path(self.selected_env) if isinstance(self.selected_env, str) else self.selected_env
                self.package_panel.set_venv(_env)
            # Force repaint so panel is visible immediately
            self.package_panel.update()
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()

        # N84: one construction path, used by the click and by the preloader.
        # Two copies of this would drift, and this file has been bitten by that
        # more than once.
        if index in (2, 3, 4):
            self._build_deferred_page(index)

        # B43: refresh the project list whenever the page is shown.
        #
        # A project created from File -> New Project used to need a manual
        # Refresh before it appeared, because the menu has no idea this table
        # exists. Rather than wiring the dialog to the page -- one more pair of
        # places to keep in step -- the page simply re-reads its list when it
        # comes into view. Reading is cheap; it walks no directories.
        if index == 4:
            try:
                self._refresh_projects()
            except Exception:
                pass

        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        # Quick launch only on Packages page
        if hasattr(self, "quick_launch_frame"):
            self.quick_launch_frame.setVisible(index == 0)
        if hasattr(self, "bookmark_frame"):
            if index == 3:
                self.bookmark_frame.show()
            else:
                self.bookmark_frame.hide()

        # Educational cmd panel — hide on any tab switch (re-shown on next action)
        if hasattr(self, "_hide_cmd_panel"):
            self._hide_cmd_panel()

        # B103: how long the switch itself took, and which way it went.
        self._current_page_index = index
        _sw_ms = (_t_sw.perf_counter() - _sw_t0) * 1000
        if _sw_ms >= 100:          # only when it is actually noticeable
            self._log.info(
                f"[Tabs] {_from} → {page_names.get(index, index)}: "
                f"{_sw_ms:.0f} ms")

    def _on_learn_install(self, packages: list):
        """Called when Learn page requests package install — show LearnInstallDialog."""
        from PySide6.QtCore import QTimer
        from src.gui.learn_install_dialog import LearnInstallDialog, LearnInstallDecision
        if not packages:
            return

        # Build env list for dialog
        envs = []
        for row in range(self.env_table.rowCount()):
            _ni = self.env_table.item(row, 0)
            _ti = self.env_table.item(row, 1)
            _pi = self.env_table.item(row, 2)
            if _ni:
                _name = _ni.text().strip()
                _type = (_ti.data(Qt.UserRole) or _ti.text().strip()) if _ti else "venv"
                _path_str = _ni.toolTip() if _ni.toolTip() else ""
                _python = _pi.text().strip() if _pi else "?"
                envs.append({
                    "name": _name,
                    "type": _type,
                    "path": Path(_path_str) if _path_str else None,
                    "python": _python,
                })

        if not envs:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr("no_environments_2"),
                                tr("no_environments_found_create_one_first"))
            return

        _current = self._get_selected_env_name() or ""
        _default = self.config.get("default_env", "") if hasattr(self, "config") else ""
        _colors = self._c() if hasattr(self, "_c") else None

        dlg = LearnInstallDialog(
            packages=packages,
            envs=envs,
            current_env_name=_current,
            default_env_name=_default,
            colors=_colors,
            parent=self,
        )
        if dlg.exec() != QDialog.Accepted or dlg.decision is None:
            return

        d = dlg.decision

        if d.mode == LearnInstallDecision.MODE_NEW_VENV:
            # Same wrong-name bug as new_environment_requested below --
            # _new_env doesn't exist, the real method is _create_env
            # (env_operations.py). hasattr() silently swallowed this,
            # so "New environment" from Learn's install picker never
            # opened anything either.
            self._create_env()
            return

        if d.mode == LearnInstallDecision.MODE_PIPX:
            # Switch to package panel — pipx env — and install
            for row in range(self.env_table.rowCount()):
                _ti = self.env_table.item(row, 1)
                if _ti and (_ti.data(Qt.UserRole) or _ti.text()).strip() == "pipx":
                    self.env_table.selectRow(row)
                    self._on_env_selected()
                    break
            if d.switch_after:
                self._switch_page(0)
            if hasattr(self, "package_panel"):
                QTimer.singleShot(400, lambda: self.package_panel._install_packages(packages) if self.package_panel else None)
            return

        # MODE_EXISTING — switch to target env then install
        target = d.env_name
        for row in range(self.env_table.rowCount()):
            _ni = self.env_table.item(row, 0)
            if _ni and _ni.text().strip() == target:
                self.env_table.selectRow(row)
                self._on_env_selected()
                break

        if d.switch_after:
            self._switch_page(0)
        if hasattr(self, "package_panel"):
            QTimer.singleShot(400, lambda: self.package_panel._install_packages(packages) if self.package_panel else None)

    def _restyle_cmd_panel(self):
        """Apply the current theme to this window's Command Reference panel.

        B120: the styles come from styles.cmd_panel_styles, which the Projects
        panel uses too, so the two cannot drift apart again.
        """
        if not hasattr(self, "_cmd_panel_title"):
            return
        from src.gui.styles import cmd_panel_styles
        _t, _l, _h = cmd_panel_styles(self._c())
        self._cmd_panel_title.setStyleSheet(_t)
        self._cmd_panel_live.setStyleSheet(_l)
        self._cmd_panel_hints.setStyleSheet(_h)

    def _refresh_bookmarks(self, bookmarks: list):
        """Update Quick Launch bookmark buttons."""
        if not hasattr(self, 'bm_list_layout'):
            return
        # Clear existing
        while self.bm_list_layout.count():
            item = self.bm_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not bookmarks:
            self._bm_empty_lbl = QLabel("    " + tr("no_bookmarks_yet_use_in_learn"))
            self._bm_empty_lbl.setStyleSheet(
                f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; padding: 4px 8px;"
            )
            self._bm_empty_lbl.setWordWrap(True)
            self.bm_list_layout.addWidget(self._bm_empty_lbl)
            return

        for title in bookmarks:
            btn = QPushButton(f"  🔖 {title}")
            btn.setFixedHeight(30)
            btn.setStyleSheet(
                f"QPushButton {{ background: transparent; color: {self._c()['fg']}; "
                f"border: none; border-radius: 6px; text-align: left; "
                f"font-size: {self._c()['fs_tiny']}px; padding: 0 8px; }}"
                f"QPushButton:hover {{ background: {alpha(self._c()['accent'], 34)}; }}"
            )
            btn.setCursor(Qt.PointingHandCursor)
            # Navigate to Learn page on click
            btn.clicked.connect(lambda _, t=title: self._open_bookmark(t))
            btn.setContextMenuPolicy(Qt.CustomContextMenu)
            btn.customContextMenuRequested.connect(
                lambda pos, t=title, b=btn: self._bookmark_context_menu(b, t)
            )
            self.bm_list_layout.addWidget(btn)

    def _open_bookmark(self, topic_title: str):
        """Switch to Learn page and navigate to the topic."""
        self._switch_page(3)
        if hasattr(self, 'learn_page'):
            self.learn_page._jump_to_topic(topic_title)

    def _bookmark_context_menu(self, btn, title: str):
        """Right-click context menu on a bookmark button."""
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self)
        act_go     = menu.addAction(f"📖 {tr('go_to_topic')}")
        menu.addSeparator()
        act_remove = menu.addAction(f"🗑️ {tr('remove_bookmark')}")
        chosen = menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))
        if chosen == act_go:
            self._open_bookmark(title)
        elif chosen == act_remove:
            if hasattr(self, 'learn_page'):
                self.learn_page.remove_bookmark(title)

    def _open_package_manager(self):
        name = self._get_selected_env_name()
        if not name:
            return
        # Use real path (handles pipx: ~/.local/share/pipx, poetry: ~/.cache/pypoetry/...)
        venv_path = self._get_env_path(name) or (self.venv_manager.base_dir / name)
        if self.package_panel is not None: self.package_panel.set_venv(venv_path)
        self._switch_page(0)

    def _open_terminal(self):
        name = self._get_selected_env_name()
        if not name:
            return
        self._log.info(f"_open_terminal: env={name!r}")
        # Ensure package_panel has the correct real path for this env before
        # delegating (pipx/poetry live outside base_dir).
        real_path = self._get_env_path(name) or (self.venv_manager.base_dir / name)
        cur = getattr(self.package_panel, "_current_venv_path", None)
        if cur is None or Path(cur) != Path(real_path):
            self._log.debug(f"_open_terminal: syncing package_panel to {real_path}")
            if self.package_panel is not None: self.package_panel.set_venv(real_path)
        # Delegate to package_panel which handles all env types correctly
        if self.package_panel is not None: self.package_panel._open_terminal_here()
        self.statusBar().showMessage(tr("opened_terminal_for").format(name=name))

        # B142 (Bayram): opening a terminal is a teaching moment and this one
        # was silent. Every other action in this window writes what it ran to
        # the Command Reference panel; these two did not, so the one action
        # that shows HOW an environment is entered explained nothing.
        #
        # The line shown is the one that actually ran -- open_terminal_at
        # records it -- rather than a second copy written for display. There
        # are already six branches building that command, one per platform and
        # terminal, and a seventh would drift from the six that matter.
        try:
            from src.utils.platform_utils import last_terminal_command
            _ran = last_terminal_command()
            if _ran:
                self.show_command(
                    _ran,
                    context=f"Open Terminal {_ectx(_plbl(self) or name, bool(_plbl(self)))}".strip())
                self._fill_cmd_hints([
                    ("\U0001f4a1", ui_text("Entering '{name}'", name=name),
                     "What VenvStudio just ran:"),
                    ("", "", _ran),
                    ("\u2139\ufe0f", "What changes",
                     "The prompt gains the environment's name, and `python` "
                     "and `pip` stop meaning the system ones -- they mean "
                     "this environment's copies for as long as the shell "
                     "lives."),
                    ("\U0001f6aa", "Leaving it again", "deactivate"),
                    ("\u26a0\ufe0f", "Only this shell",
                     "Activation is not global. Another terminal, and any "
                     "program started from one, still uses the system Python "
                     "until it is activated there too."),
                ])
        except Exception:
            pass

    def _open_env_folder(self):
        """Open the selected environment's folder in the system file manager."""
        name = self._get_selected_env_name()
        if not name:
            return
        real_path = self._get_env_path(name) or (self.venv_manager.base_dir / name)
        self._log.info(f"_open_env_folder: env={name!r} path={real_path}")
        try:
            from src.utils.platform_utils import open_folder
            ok, msg = open_folder(real_path)
            if ok:
                self.statusBar().showMessage(f"📁 {msg}")
                # B142: say WHICH folder, and what is in it. "Opened folder"
                # on its own tells someone learning nothing at all.
                import sys as _sys
                _opener = ("explorer" if _sys.platform == "win32"
                           else "open" if _sys.platform == "darwin"
                           else "xdg-open")
                self.show_command(
                    f'{_opener} "{real_path}"',
                    context=f"Open Folder {_ectx(_plbl(self) or name, bool(_plbl(self)))}".strip())
                _bin = "Scripts" if _sys.platform == "win32" else "bin"
                self._fill_cmd_hints([
                    ("\U0001f4c1", ui_text("Where '{name}' lives", name=name), str(real_path)),
                    ("", "", f'{_opener} "{real_path}"'),
                    ("\u2139\ufe0f", "What is inside",
                     ui_text("{bin}/ holds this environment's own python and pip. "
                             "lib/ holds the packages installed into it. "
                             "pyvenv.cfg records which interpreter it was "
                             "built from.", bin=_bin)),
                    ("\u26a0\ufe0f", "Not for editing",
                     "Everything here is written by the tool that made the "
                     "environment. Change packages through it, not by moving "
                     "files."),
                ])
            else:
                self._log.warning(f"_open_env_folder failed: {msg}")
                QMessageBox.warning(self, tr("open_folder"), msg)
        except Exception as e:
            self._log.error(f"_open_env_folder error: {e}")
            QMessageBox.critical(self, tr("error"), tr("could_not_open_folder").format(e=e))

    def _open_settings(self):
        """Navigate to the settings page."""
        self._switch_page(2)

    def _on_settings_saved(self):
        """Handle settings saved - refresh env list with potentially new base dir."""
        new_dir = self.config.get_venv_base_dir()
        self.venv_manager.set_base_dir(new_dir)
        self._refresh_env_list()
        # Reload presets tab so custom presets appear immediately
        if hasattr(self, "package_panel"):
            if self.package_panel is not None: self.package_panel.reload_presets_tab()
        self.statusBar().showMessage(tr("settings_saved_status"))

    def _show_about(self):
        # B278. Was QMessageBox.about handed one enormous HTML string from
        # the translation table -- which is how the four URLs came to be
        # written into all eleven language files, and how the dialog ended
        # up with an empty rectangle beside the icon.
        from src.gui.about_dialog import show_about
        show_about(self, self._c())

    def _check_for_updates(self):
        """Manually check for updates from Help menu."""
        from PySide6.QtWidgets import QProgressDialog
        from PySide6.QtCore import Qt
        progress = QProgressDialog(ui_text("Checking for updates..."), None, 0, 0, self)
        progress.setWindowTitle(tr("check_outdated"))
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumWidth(300)
        progress.show()
        QApplication.processEvents()

        try:
            from src.core.updater import check_for_update
            result = check_for_update()
            progress.close()

            if result.get("update_available"):
                reply = QMessageBox.information(
                    self, "🆕 " + tr("update_available"),
                    tr("b_venvstudio_v_b_is_available").format(p0=result['latest_version'], p1=result['current_version']),
                    QMessageBox.Yes | QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    from src.utils.platform_utils import open_url
                    open_url(result.get("release_url", links.GITHUB_RELEASES))
            else:
                QMessageBox.information(
                    self, "✅ " + tr("up_to_date"),
                    tr("you_are_running_the_latest_version").format(app_version=APP_VERSION)
                )
        except Exception as e:
            progress.close()
            QMessageBox.warning(
                self, tr("update_check_failed"),
                tr("could_not_check_for_updates_br").format(
                    e=e, link=links.anchor(links.PYPI_PROJECT))
            )

    def closeEvent(self, event):
        self.config.set("window_width",  self.width())
        self.config.set("window_height", self.height())
        self.config.set("window_x", self.x())
        self.config.set("window_y", self.y())

        # B45 / B185 / B186 — clean shutdown of all background workers.
        #
        # Workers run blocking subprocess.run() or os.walk() with no Qt event
        # loop, so quit() is a no-op. requestInterruption() lets cooperative
        # workers (e.g. _EnvSizeWorker checks isInterruptionRequested in its
        # walk loop) bail out early. wait() is the only reliable join.
        #
        # Without this, Python interpreter teardown destroys QThread C++
        # objects while threads are still running ("QThread: Destroyed while
        # thread '' is still running" FATAL).

        # B186 — stop pending update-check timer so it doesn't fire during
        # teardown and spawn an orphaned QThread after closeEvent has run.
        try:
            if hasattr(self, "_check_update_timer") and self._check_update_timer is not None:
                if self._check_update_timer.isActive():
                    self._check_update_timer.stop()
        except RuntimeError:
            pass

        # Step 1 — collect known workers from MainWindow + PackagePanel by name.
        workers = []
        for attr in ("_detail_worker", "_ql_worker", "_delete_worker",
                      "_rename_worker", "clone_worker", "_update_worker"):
            w = getattr(self, attr, None)
            if w is not None and hasattr(w, "isRunning") and w.isRunning():
                workers.append(w)
        if hasattr(self, "package_panel") and self.package_panel is not None:
            for attr in ("_pkg_loader", "_size_worker", "_outdated_worker", "current_worker"):
                w = getattr(self.package_panel, attr, None)
                if w is not None and hasattr(w, "isRunning") and w.isRunning():
                    workers.append(w)

        # Step 2 — sweep the QObject tree for any QThread we don't track by
        # name (anonymous/inline threads, settings-page workers, etc.).
        try:
            from PySide6.QtCore import QThread
            _seen = {id(w) for w in workers}
            for child in self.findChildren(QThread):
                if child is None or id(child) in _seen:
                    continue
                if hasattr(child, "isRunning") and child.isRunning():
                    workers.append(child)
                    _seen.add(id(child))
        except Exception:
            pass

        # Step 3 — interrupt + quit cooperatively.
        #
        # Kill any live micromamba child first: those workers block
        # inside subprocess I/O and ignore requestInterruption(), so
        # without this they survive the wait below and Qt aborts with
        # "QThread: Destroyed while thread is still running" (B186).
        if workers:
            try:
                from src.core.micromamba_installer import (
                    kill_active_micromamba,
                )
                kill_active_micromamba()
            except Exception:
                pass
        for w in workers:
            try:
                w.requestInterruption()
            except Exception:
                pass
            try:
                w.quit()
            except Exception:
                pass

        # Step 4 — wait, then let stragglers go.
        #
        # terminate() used to be the escalation here, but these workers
        # block inside subprocess.communicate() and killing the OS
        # thread at that point corrupts interpreter state -> Windows
        # access violation on shutdown (same crash class as the
        # env_state.py package loader). A worker that has not finished
        # is left alone: the process is exiting anyway, and its child
        # processes were already asked to stop in step 3.
        for w in workers:
            try:
                if w.wait(1500):
                    continue
                # "Leaving it to exit with the process" was the intent, but it
                # did not survive teardown: the thread is a CHILD of this
                # window, so QWidget's destructor deletes it while it is still
                # running and Qt calls qFatal ->
                #   QThread: Destroyed while thread '' is still running
                #   Fatal Python error: Aborted (core dumped)
                # Bayram hit exactly this on 2026-08-19 by closing the window
                # while a toolchain worker sat blocked in subprocess.run()
                # waiting on a sudo password prompt that never appeared.
                # Detaching it from the parent hierarchy (and parking a
                # reference so Python does not collect it either) makes the
                # comment true: the thread is simply left to die with the
                # process, which is safe, instead of being destroyed under Qt.
                try:
                    w.setParent(None)
                    _ORPHANED_WORKERS.append(w)
                except Exception:
                    pass
                try:
                    from src.utils.logger import get_logger
                    get_logger("venvstudio.main_window").debug(
                        f"closeEvent: worker {type(w).__name__} still "
                        f"running, detached to exit with the process"
                    )
                except Exception:
                    pass
            except RuntimeError:
                pass  # already destroyed

        super().closeEvent(event)

    def showEvent(self, event):
        """Re-connect screenChanged after window handle becomes available."""
        super().showEvent(event)
        self._connect_screen_changed()
