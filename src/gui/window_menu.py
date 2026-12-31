"""VenvStudio - MainWindow: Menu Bar Mixin
Menu bar setup, desktop shortcut creation (Win/Linux/macOS), recent-envs
menu (moved from main_window.py).
"""
# B237: console-flash suppression + UTF-8 decoding for every subprocess.
try:
    from src.utils.platform_utils import subprocess_args
except Exception:                                    # pragma: no cover
    def subprocess_args(**kw):
        return kw

import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QMenu, QMessageBox, QProgressDialog, QApplication,
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction

from src.utils.i18n import tr, ui_text
from src.utils import links  # B278: the addresses, written once
# N11: shared with N9's pre-flight (package_ops.py) so Install
# Launcher consults the SAME compatibility data instead of only its
# own env_types/min_python fields -- Bayram (2026-08-13) wants every
# install path to go through the same conflict-check source.
from src.gui.package_ops import _check_pypi_wheel_availability


import os as _os_pm      # N55: used by the Recent Projects menu
from src.utils.platform_utils import host_python
from src.gui.off_ui import off_ui


def _compatible_pythons(min_py: str, max_py: str) -> list:
    """Installed Python versions inside [min_py, max_py], newest first.

    B130. The Install Launcher dialog already computed the range an app
    needs; what it never did was cross it with what is on the machine. A
    range is a constraint, a version number is an instruction.

    Returns short versions ("3.12"), de-duplicated -- two interpreters of the
    same minor are one choice as far as this message is concerned.
    """
    try:
        from src.utils.platform_utils import find_system_pythons
        _all = find_system_pythons() or []
    except Exception:
        return []

    def _tup(v):
        try:
            _p = str(v).split(".")
            return (int(_p[0]), int(_p[1]))
        except Exception:
            return None

    _mn = _tup(min_py) if min_py else None
    _mx = _tup(max_py) if max_py else None
    _out = []
    for _v, _path in _all:
        _t = _tup(_v)
        if _t is None:
            continue
        if _mn and _t < _mn:
            continue
        if _mx and _t > _mx:
            continue
        _short = f"{_t[0]}.{_t[1]}"
        if _short not in _out:
            _out.append(_short)
    return sorted(_out, key=lambda s: _tup(s) or (0, 0), reverse=True)


class WindowMenuMixin:
    """Mixin for MainWindow: menu bar, desktop shortcuts, recent-envs menu."""

    def _setup_menubar(self):
        menubar = self.menuBar()

        # B39: every shortcut in this menu bar comes from
        # src/gui/shortcuts.py, and every QAction that has one is kept
        # here so Tools -> Shortcuts can re-apply a change without a
        # restart. A literal setShortcut() in this file again would be a
        # shortcut the dialog cannot show.
        from src.gui import shortcuts as _sc
        self._shortcut_actions = {}

        file_menu = menubar.addMenu(tr("file"))
        new_env_action = QAction(f"➕ &{tr('new_environment')}", self)
        _sc.apply_to(new_env_action, "new_env", getattr(self, "config", None))
        new_env_action.triggered.connect(self._create_env)
        file_menu.addAction(new_env_action)
        self._shortcut_actions["new_env"] = new_env_action

        # N55/B26: File -> New Project... -- create a project skeleton with
        # uv, poetry, hatch, pdm or pixi.
        #
        # It sits directly under New Environment because the two answer
        # neighbouring questions, and above the separator for the same reason:
        # both are things you make, where the entries below act on things that
        # already exist. Environment first, since that is what most sessions
        # start with.
        new_proj_action = QAction(f"📁 {tr('new_project')}", self)
        _sc.apply_to(new_proj_action, "new_project", getattr(self, "config", None))
        new_proj_action.setStatusTip(
            tr("create_a_project_with_uv_poetry"))
        new_proj_action.triggered.connect(self._new_project)
        file_menu.addAction(new_proj_action)
        self._shortcut_actions["new_project"] = new_proj_action

        file_menu.addSeparator()
        # N11: File -> Install Launcher... -- pick an app, get a
        # recommended env type/Python version, install into a matching
        # existing env or create a new one. Scoped to pip-installable
        # apps for now (system_app / conda-only tools like RStudio/
        # Ollama/DBeaver use a different install path -- system package
        # manager, not pip/venv -- and need separate handling later).
        install_launcher_action = QAction(f"🚀 {tr('install_launcher_menu')}", self)
        install_launcher_action.triggered.connect(self._show_install_launcher)
        file_menu.addAction(install_launcher_action)
        file_menu.addSeparator()

        # ── Recent Environments submenu ───────────────────────────────────
        self._recent_menu = QMenu("🕐 " + tr("recent_environments"), self)
        file_menu.addMenu(self._recent_menu)
        self._populate_recent_menu()

        # N55: the same idea for projects. Sits directly under its environment
        # counterpart because the two are the same gesture -- "take me back to
        # the thing I was working on".
        self._recent_proj_menu = QMenu("📁 " + tr("recent_projects"), self)
        file_menu.addMenu(self._recent_proj_menu)
        self._populate_recent_projects_menu()
        file_menu.addSeparator()
        # ─────────────────────────────────────────────────────────────────

        quit_action = QAction(f"❌ {tr('quit')}", self)
        _sc.apply_to(quit_action, "quit", getattr(self, "config", None))
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)
        self._shortcut_actions["quit"] = quit_action

        view_menu = menubar.addMenu(tr("view"))
        palette_action = QAction("🔍 " + tr("pal.title"), self)
        _sc.apply_to(palette_action, "palette", getattr(self, "config", None))
        palette_action.triggered.connect(self._show_palette)
        view_menu.addAction(palette_action)
        self._shortcut_actions["palette"] = self._palette_action = palette_action
        view_menu.addSeparator()
        refresh_action = QAction(f"🔄 {tr('refresh')}", self)
        _sc.apply_to(refresh_action, "refresh", getattr(self, "config", None))
        refresh_action.triggered.connect(self._refresh_env_list)
        view_menu.addAction(refresh_action)
        self._shortcut_actions["refresh"] = refresh_action
        view_menu.addSeparator()
        dark_action = QAction(f"🌙 {tr('dark_theme')}", self)
        dark_action.triggered.connect(lambda: self._set_theme("dark"))
        view_menu.addAction(dark_action)
        light_action = QAction(f"☀️ {tr('light_theme')}", self)
        light_action.triggered.connect(lambda: self._set_theme("light"))
        view_menu.addAction(light_action)
        view_menu.addSeparator()
        settings_view_action = QAction(f"⚙️ {tr('settings')}", self)
        settings_view_action.triggered.connect(self._open_settings)
        view_menu.addAction(settings_view_action)
        _sc.apply_to(settings_view_action, "settings", getattr(self, "config", None))
        self._shortcut_actions["settings"] = settings_view_action

        # B39: the search box has always been there and had no key. The
        # action exists for the shortcut, so the dialog can list it and
        # change it like the rest.
        find_pkg_action = QAction("\U0001f50d " + tr("find_package"), self)
        _sc.apply_to(find_pkg_action, "find_package", getattr(self, "config", None))
        find_pkg_action.triggered.connect(self._focus_package_search)
        view_menu.addAction(find_pkg_action)
        self._shortcut_actions["find_package"] = find_pkg_action

        tools_menu = menubar.addMenu(tr("menu_tools"))
        shortcut_action = QAction(f"🖥️ {tr('create_shortcut')}", self)
        shortcut_action.triggered.connect(self._create_desktop_shortcut)
        tools_menu.addAction(shortcut_action)

        tools_menu.addSeparator()
        conflict_action = QAction(f"🧩 {tr('conflict_manager')}", self)
        conflict_action.setToolTip(
            tr("check_package_compatibility_with_the_current")
        )
        conflict_action.triggered.connect(self._show_conflict_manager)
        tools_menu.addAction(conflict_action)
        _sc.apply_to(conflict_action, "conflicts", getattr(self, "config", None))
        self._shortcut_actions["conflicts"] = conflict_action

        # B30: the Code Map. Reads a tree with ast and shows what is
        # where, what calls what, and -- the part that pays for it --
        # names defined twice, class methods hiding a mixin's, and
        # constants held under two names. Every one of those is a bug
        # this codebase has actually shipped.
        # B80: a launched JupyterLab outlives the click that started it,
        # and with --no-browser it never had a window at all. This says
        # what is actually running and stops it.
        # B107: apps VenvStudio cannot install -- they are in no conda
        # channel -- moved off the Launch tab, which is about running
        # things inside an environment.
        ext_apps_action = QAction(f"📊 {tr('external_apps')}", self)
        ext_apps_action.setToolTip(
            tr("rstudio_dbeaver_jamovi_jasp_launch_them"))
        ext_apps_action.triggered.connect(self._show_external_apps)
        tools_menu.addAction(ext_apps_action)

        jupyter_action = QAction(f"📓 {tr('running_jupyter')}", self)
        jupyter_action.setToolTip(
            tr("jupyter_servers_that_are_still_running"))
        jupyter_action.triggered.connect(self._show_jupyter_servers)
        tools_menu.addAction(jupyter_action)

        code_map_action = QAction(f"🗺️ {tr('code_map')}", self)
        code_map_action.setToolTip(
            tr("what_is_in_a_codebase_and"))
        code_map_action.triggered.connect(self._show_code_map)
        tools_menu.addAction(code_map_action)

        tools_menu.addSeparator()
        commands_action = QAction(f"💻 {tr('view_commands')}", self)
        commands_action.setToolTip(
            tr("view_commands_tip"))
        commands_action.triggered.connect(self._show_command_history)
        tools_menu.addAction(commands_action)
        _sc.apply_to(commands_action, "commands", getattr(self, "config", None))
        self._shortcut_actions["commands"] = commands_action

        shortcuts_action = QAction("\u2328\ufe0f " + tr("sc.title"), self)
        shortcuts_action.setToolTip(tr("sc.explain"))
        _sc.apply_to(shortcuts_action, "shortcuts", getattr(self, "config", None))
        shortcuts_action.triggered.connect(self._show_shortcuts)
        tools_menu.addAction(shortcuts_action)
        self._shortcut_actions["shortcuts"] = shortcuts_action

        logs_action = QAction(f"🪵 {tr('view_logs')}", self)
        logs_action.triggered.connect(self._show_log_viewer)
        tools_menu.addAction(logs_action)

        # N42 (Bayram, 2026-08-15/16): a discoverable way to see PAST
        # crash logs (already written on every crash since v1.4.62, but
        # previously only reachable by manually browsing the logs
        # folder). Opens the same Log Viewer, pre-selected to the most
        # recent crash log via the new file-selector dropdown.
        crash_reports_action = QAction(f"💥 {tr('crash_reports')}", self)
        crash_reports_action.setToolTip(
            tr("crash_reports_tip"))
        crash_reports_action.triggered.connect(self._show_crash_reports)
        tools_menu.addAction(crash_reports_action)

        logs_folder_action = QAction(f"📁 {tr('open_logs_folder')}", self)
        logs_folder_action.triggered.connect(self._open_logs_folder)
        tools_menu.addAction(logs_folder_action)

        help_menu = menubar.addMenu(tr("help"))
        about_action = QAction(f"ℹ️ {tr('about')}", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

        update_action = QAction(f"🔄 {tr('check_outdated')}", self)
        update_action.triggered.connect(self._check_for_updates)
        help_menu.addAction(update_action)

        help_menu.addSeparator()

        github_action = QAction(f"⭐ {tr('github_repository')}", self)
        github_action.triggered.connect(lambda: __import__("src.utils.platform_utils", fromlist=["open_url"]).open_url(links.GITHUB_REPO))
        help_menu.addAction(github_action)

        pypi_action = QAction(f"📦 {tr('pypi_page')}", self)
        pypi_action.triggered.connect(lambda: __import__("src.utils.platform_utils", fromlist=["open_url"]).open_url(links.PYPI_PROJECT))
        help_menu.addAction(pypi_action)

        issues_action = QAction(f"🐛 {tr('report_a_bug')}", self)
        issues_action.triggered.connect(lambda: __import__("src.utils.platform_utils", fromlist=["open_url"]).open_url(links.GITHUB_ISSUES))
        help_menu.addAction(issues_action)



    def _new_project(self):
        """File -> New Project... (N55/B26).

        VenvStudio has always made environments; poetry, hatch, pdm, pixi and uv
        want a PROJECT, and derive the environment from it. Creating one used to
        mean leaving for a terminal and coming back.

        The dialog offers to open the finished project in a terminal, which is
        usually the next thing anyone does -- `uv sync`, `poetry install`, and
        so on. Declining leaves the project sitting on disk, ready.
        """
        from src.gui.project_dialog import NewProjectDialog

        dlg = NewProjectDialog(self._c, config=self.config, parent=self)
        # QDialog.Accepted is a class constant in PySide6, not an instance
        # attribute -- dlg.Accepted raises AttributeError.
        from PySide6.QtWidgets import QDialog as _QDialog
        if dlg.exec() != _QDialog.Accepted or not dlg.created_path:
            return

        _path = dlg.created_path

        # The new project is on the Recent Projects menu from here on.
        try:
            self._populate_recent_projects_menu()
        except Exception:
            pass

        _box = QMessageBox(self)
        _box.setIcon(QMessageBox.Information)
        _box.setWindowTitle(tr("project_created"))
        _box.setText("\u2705  " + tr("is_ready").format(
            name=_os_pm.path.basename(_path)))
        _box.setInformativeText(
            tr("msg.project_created_detail").format(path=_path))
        _box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        _box.setDefaultButton(QMessageBox.Yes)
        _ask = _box.exec()
        if _ask == QMessageBox.Yes:
            try:
                from src.utils.platform_utils import open_terminal_at
                if not off_ui(open_terminal_at, _path):
                    QMessageBox.warning(
                        self, tr("terminal"),
                        tr("the_project_was_created_but_a"))
            except Exception as e:
                QMessageBox.warning(self, tr("terminal"), f"{type(e).__name__}: {e}")

    def _show_command_history(self):
        """Open the command history window.

        Companion to the log viewer: the log has everything, this has only
        the commands, which is what you want when the question is "what did
        VenvStudio actually run?"
        """
        from src.gui.command_history import CommandHistoryDialog
        dlg = CommandHistoryDialog(self)
        dlg.exec()

    def _show_log_viewer(self):
        """Open the log viewer dialog (frozen builds have no terminal)."""
        from src.gui.log_viewer import LogViewerDialog
        dlg = LogViewerDialog(self)
        dlg.exec()

    def _show_crash_reports(self):
        """N42: open the Log Viewer pre-selected to the most recent
        crash_*.log, or tell the user there are none instead of just
        opening on the regular venvstudio.log looking like nothing
        happened."""
        from src.utils.logger import get_log_dir
        from PySide6.QtWidgets import QMessageBox
        try:
            crash_logs = sorted(
                get_log_dir().glob("crash_*.log"),
                key=lambda p: p.stat().st_mtime, reverse=True,
            )
        except Exception:
            crash_logs = []
        if not crash_logs:
            QMessageBox.information(
                self, tr("crash_reports"),
                tr("no_crash_reports_found_venvstudio_has"))
            return
        from src.gui.log_viewer import LogViewerDialog
        dlg = LogViewerDialog(self, initial_file=crash_logs[0].name)
        dlg.exec()

    def _open_logs_folder(self):
        """Open the logs directory in the system file manager."""
        from src.utils.logger import get_log_dir
        from src.utils.platform_utils import open_folder
        ok, msg = open_folder(get_log_dir())
        if not ok:
            QMessageBox.warning(self, tr("open_logs_folder"), msg or ui_text("Could not open the folder."))

    def _create_desktop_shortcut(self):
        """Create a desktop shortcut that runs 'venvstudio' command (pip-installed).
        If venvstudio is not found in PATH, installs it first via pip.
        No terminal window opens when the shortcut is launched.
        """
        import sys, os, shutil, platform, subprocess
        from PySide6.QtWidgets import QMessageBox, QProgressDialog
        from PySide6.QtCore import Qt

        system = platform.system()
        app_name = "VenvStudio"

        # ── Step 1: Find venvstudio executable ──────────────────────────────
        vs_exe = shutil.which("venvstudio")

        if not vs_exe:
            # Not in PATH — offer to install
            reply = QMessageBox.question(
                self, tr("venvstudio_not_found"),
                "⚠️  " + tr("the_venvstudio_command_was_not_found"),
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

            # Show progress
            prog = QProgressDialog(ui_text("Installing VenvStudio via pip..."), None, 0, 0, self)
            prog.setWindowTitle(tr("installing"))
            prog.setWindowModality(Qt.WindowModal)
            prog.show()
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()

            try:
                result = off_ui(subprocess.run,
                    [host_python(), "-m", "pip", "install", "--upgrade",
                     "venvstudio", "--break-system-packages"],
                    capture_output=True, timeout=120
                , **subprocess_args(text=True))
                prog.close()
                if result.returncode != 0:
                    # Try without --break-system-packages
                    result2 = off_ui(subprocess.run,
                        [host_python(), "-m", "pip", "install", "--upgrade", "venvstudio"],
                        capture_output=True, timeout=120
                    , **subprocess_args(text=True))
                    if result2.returncode != 0:
                        QMessageBox.critical(self, tr("install_failed_4"),
                            tr("pip_install_failed").format(p0=result2.stderr[:500]))
                        return
            except Exception as e:
                prog.close()
                QMessageBox.critical(self, tr("error"), str(e))
                return

            # Re-check
            vs_exe = shutil.which("venvstudio")
            if not vs_exe:
                # Try Scripts / bin path
                scripts_dir = os.path.join(os.path.dirname(sys.executable),
                                           "Scripts" if system == "Windows" else "bin")
                candidate = os.path.join(scripts_dir,
                                         "venvstudio.exe" if system == "Windows" else "venvstudio")
                if os.path.isfile(candidate):
                    vs_exe = candidate
                else:
                    QMessageBox.warning(self, tr("not_found_6"),
                        tr("installed_but_venvstudio_still_not_found").format(scripts_dir=scripts_dir))
                    return

        # ── Step 2: Create shortcut using vs_exe ────────────────────────────
        try:
            if system == "Windows":
                self._create_shortcut_windows(vs_exe, app_name)
            elif system == "Linux":
                self._create_shortcut_linux(vs_exe, app_name)
            elif system == "Darwin":
                self._create_shortcut_macos(vs_exe, app_name)
            else:
                QMessageBox.warning(self, tr("unsupported"),
                    tr("desktop_shortcut_not_supported_on").format(system=system))
                return

            QMessageBox.information(self, tr("done"),
                "✅ " + tr("desktop_shortcut_created_command_you_can").format(vs_exe=vs_exe))
        except Exception as e:
            QMessageBox.critical(self, tr("error"), tr("failed_to_create_shortcut").format(e=e))

    def _create_shortcut_windows(self, vs_exe, app_name):
        """Create a .lnk on Windows Desktop using PowerShell."""
        import os, subprocess

        desktop = os.path.join(
            os.environ.get("USERPROFILE", os.path.expanduser("~")), "Desktop"
        )
        lnk_path = os.path.join(desktop, f"{app_name}.lnk")
        scripts_dir = os.path.dirname(vs_exe)

        # B132: this looked for venvstudio.ico beside the executable, which
        # the package never shipped -- the same fault as the Linux branch.
        # With no IconLocation the shortcut inherits the icon of
        # venvstudio.exe, and that file is a wrapper pip generates: it
        # carries PYTHON's icon, which is what appeared on Bayram's desktop.
        from src.utils.platform_utils import find_app_icon
        icon_candidate = find_app_icon(".ico") or os.path.join(
            scripts_dir, "venvstudio.ico")
        icon_line = (f'$s.IconLocation = "{icon_candidate}";'
                     if os.path.isfile(icon_candidate) else "")

        ps = (
            f'$ws = New-Object -ComObject WScript.Shell; '
            f'$s  = $ws.CreateShortcut("{lnk_path}"); '
            f'$s.TargetPath     = "{vs_exe}"; '
            f'$s.WorkingDirectory = "{scripts_dir}"; '
            f'$s.Description    = "VenvStudio — Python Virtual Environment Manager"; '
            f'{icon_line} '
            f'$s.Save()'
        )
        off_ui(subprocess.run, ["powershell", "-NoProfile", "-Command", ps],
                       check=True, timeout=15, capture_output=True, **subprocess_args())


    def _install_xdg_icon(self) -> str:
        """Put the icon where XDG looks, and return the name to reference.

        B132. `Icon=` in a .desktop file may be either an absolute path or a
        bare NAME that the icon theme resolves. The name is the better one
        here: a pip install into a venv leaves share/ inside that venv, which
        no desktop environment scans, so pointing at it would work today and
        break when the venv moves.

        Returns "venvstudio" once the file is in place, or "" if there is no
        icon to install -- and then the caller writes no Icon line at all.
        """
        import os
        import shutil as _sh
        from src.utils.platform_utils import find_app_icon, find_app_icon_sizes

        # B253 (the open half of B186). This used to copy whatever single
        # file find_app_icon() returned into 512x512/apps and stop there, so
        # the user's icon theme was handed one size and the largest one at
        # that. MEASURED on CachyOS: the file was in ~/.local/share/icons and
        # MATE drew nothing, because most themes look for 48, 128 or 256 and
        # do not fall back to 512.
        #
        # Install every size the package shipped, each in its own directory.
        # A theme that wants 48 now finds 48 instead of guessing.
        _sizes = find_app_icon_sizes()
        _written = 0
        for _size, _path in sorted(_sizes.items()):
            _d = os.path.expanduser(
                f"~/.local/share/icons/hicolor/{_size}x{_size}/apps")
            try:
                os.makedirs(_d, exist_ok=True)
                _sh.copyfile(_path, os.path.join(_d, "venvstudio.png"))
                _written += 1
            except OSError:
                continue

        if not _written:
            # Nothing shipped a hicolor tree -- an old install, or a layout
            # this code does not know. One file is better than none, and
            # 512x512 is where it has always gone.
            _src = find_app_icon()
            if not _src:
                return ""
            _dest_dir = os.path.expanduser(
                "~/.local/share/icons/hicolor/512x512/apps")
            try:
                os.makedirs(_dest_dir, exist_ok=True)
                _sh.copyfile(_src, os.path.join(_dest_dir, "venvstudio.png"))
            except OSError:
                return ""
        # Refresh the theme cache when the tool is there; without it some
        # desktops keep showing the old (missing) icon until next login.
        try:
            import subprocess as _sp
            _sp.run(["gtk-update-icon-cache", "-f", "-t",
                     os.path.expanduser("~/.local/share/icons/hicolor")],
                    timeout=10, capture_output=True)
        except Exception:
            pass
        return "venvstudio"

    def _create_shortcut_linux(self, vs_exe, app_name):
        """Create a .desktop file on Linux — Terminal=false."""
        import os, subprocess

        # B132 (Bayram: the shortcut does not work on Linux, "bir de icon
        # olsa guzel olur"). Both halves were the same fault.
        #
        # This used to fall back to `icon_path = vs_exe` -- the ELF binary
        # itself as an icon. That is not an image, so the desktop could not
        # render it and the launcher showed as broken. An entry with NO Icon
        # line gets the generic application icon, which is honest; an entry
        # pointing at a binary gets nothing.
        #
        # It also looked for venvstudio.png, which the package never shipped:
        # measured with `pip wheel .`, the wheel contained no image at all,
        # because package-data paths resolve inside packages and assets/ is
        # at the repository root. Fixed in pyproject.toml; the icon now
        # installs under sys.prefix/share.
        #
        # The icon is COPIED into the XDG icon directory rather than
        # referenced where it lies: a pip install into a venv puts share/
        # inside that venv, and XDG does not look there.
        icon_name = self._install_xdg_icon()

        content = (
            "[Desktop Entry]\n"
            "Version=1.0\n"
            f"Name={app_name}\n"
            "Comment=Python Virtual Environment Manager\n"
            f"Exec={vs_exe}\n"
            + (f"Icon={icon_name}\n" if icon_name else "")
            + "Terminal=false\n"
            "Type=Application\n"
            "Categories=Development;\n"
            "StartupNotify=true\n"
        )

        # XDG applications dir
        apps_dir = os.path.expanduser("~/.local/share/applications")
        os.makedirs(apps_dir, exist_ok=True)
        xdg_path = os.path.join(apps_dir, "venvstudio.desktop")
        with open(xdg_path, "w", encoding="utf-8") as f:
            f.write(content)
        os.chmod(xdg_path, 0o755)

        # Desktop dir — try xdg-user-dir first, then fallbacks
        desktop_dir = None
        try:
            desktop_dir = off_ui(subprocess.check_output,
                ["xdg-user-dir", "DESKTOP"], timeout=5
            , **subprocess_args(text=True)).strip()
        except Exception:
            pass
        if not desktop_dir or not os.path.isdir(desktop_dir):
            for d in [os.path.expanduser("~/Desktop"),
                      os.path.expanduser("~/Masaüstü")]:
                if os.path.isdir(d):
                    desktop_dir = d
                    break

        if desktop_dir and os.path.isdir(desktop_dir):
            dest = os.path.join(desktop_dir, "venvstudio.desktop")
            with open(dest, "w", encoding="utf-8") as f:
                f.write(content)
            os.chmod(dest, 0o755)
            try:
                off_ui(subprocess.run, ["gio", "set", dest, "metadata::trusted", "true"],
                               timeout=5, capture_output=True, **subprocess_args())
            except Exception:
                pass

    def _create_shortcut_macos(self, vs_exe, app_name):
        """Create a .command launcher on macOS Desktop."""
        import os, stat
        script = os.path.expanduser(f"~/Desktop/{app_name}.command")
        with open(script, "w", encoding="utf-8") as f:
            f.write("#!/bin/bash\n")
            f.write(f'"{vs_exe}"\n')
        os.chmod(script, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP)

    def _show_external_apps(self):
        """Tools -> External Apps (B107)."""
        try:
            from src.gui.external_apps_dialog import ExternalAppsDialog
            _defs = getattr(self.package_panel, "app_definitions", []) \
                if getattr(self, "package_panel", None) else []
            if not _defs:
                QMessageBox.information(
                    self, tr("external_apps_2"),
                    tr("the_app_list_is_not_ready"))
                return
            # Kept on self so Python does not collect it when show() returns.
            self._ext_apps_dlg = ExternalAppsDialog(_defs, parent=self)
            self._ext_apps_dlg.show()
            self._ext_apps_dlg.raise_()
            self._ext_apps_dlg.activateWindow()
        except Exception as e:
            QMessageBox.warning(self, tr("external_apps_2"),
                                tr("could_not_open_the_list").format(e=e))

    def _show_jupyter_servers(self):
        """Open the Running Jupyter Servers dialog (B80)."""
        try:
            from src.gui.jupyter_servers_dialog import JupyterServersDialog
            # Non-modal: a scan is a network round trip per server and a stop
            # waits for the process to leave. Kept on self so Python does not
            # collect it the moment show() returns.
            self._jupyter_dlg = JupyterServersDialog(parent=self)
            self._jupyter_dlg.show()
            self._jupyter_dlg.raise_()
            self._jupyter_dlg.activateWindow()
        except Exception as e:
            QMessageBox.warning(self, tr("running_jupyter"),
                                tr("could_not_open_the_server_list").format(e=e))

    def _show_code_map(self):
        """Open the Code Map dialog (B30)."""
        try:
            from src.gui.code_map_dialog import CodeMapDialog
            # Offer the user's own projects as targets too: the same engine
            # answers "what is in this project" for their code, not only ours.
            _projects = []
            try:
                for _e in (self.config.get("recent_projects", []) or []):
                    _p = _e.get("path") if isinstance(_e, dict) else _e
                    if _p:
                        _projects.append(_p)
            except Exception:
                pass
            # Shown non-modally: a scan takes seconds and there is no reason
            # to freeze the rest of the application while reading a tree.
            # Kept on self so Python does not collect it the moment show()
            # returns -- unlike exec(), show() comes straight back.
            self._code_map_dlg = CodeMapDialog(parent=self,
                                               project_paths=_projects)
            self._code_map_dlg.show()
            self._code_map_dlg.raise_()
            self._code_map_dlg.activateWindow()
        except Exception as e:
            QMessageBox.warning(self, tr("code_map"),
                                tr("could_not_open_the_code_map").format(e=e))

    def _show_shortcuts(self):
        """Tools -> Shortcuts (B39). Lists them, and lets them be changed."""
        try:
            from src.gui.shortcuts_dialog import ShortcutsDialog
            ShortcutsDialog(self, getattr(self, "config", None)).exec()
        except Exception as _exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr("sc.title"), str(_exc))

    def _focus_package_search(self):
        """Put the cursor in the installed-packages filter (B39).

        Switches to the Packages page first: a shortcut that silently
        focuses a box on a page the user cannot see does nothing visible,
        which reads as a broken shortcut.
        """
        try:
            if hasattr(self, "_switch_page"):
                self._switch_page(0)
            _panel = getattr(self, "package_panel", None)
            _box = getattr(_panel, "search_input", None) if _panel else None
            if _box is not None:
                _box.setFocus()
                _box.selectAll()
        except Exception:
            pass

    def _show_conflict_manager(self):
        """Open the Conflict Manager dialog."""
        try:
            from src.gui.conflict_manager import ConflictManagerDialog
            _env_type = "venv"
            _py_ver   = None
            _installed = []
            _pip_mgr  = None
            if hasattr(self, "package_panel") and self.package_panel:
                _env_type = getattr(self.package_panel, "_current_env_type", "venv") or "venv"
                _pip_mgr  = getattr(self.package_panel, "pip_manager", None)
                _vkey = str(getattr(_pip_mgr, "venv_path", "") or "")
                _py_ver = getattr(self.package_panel,
                                  "_launcher_py_version_cache", {}).get(_vkey)
                # installed package names from cache
                _installed = list(getattr(self.package_panel,
                                          "installed_package_names", set()))
            dlg = ConflictManagerDialog(
                parent=self,
                env_type=_env_type,
                py_version=_py_ver,
                installed_packages=_installed,
                pip_manager=_pip_mgr,
            )
            # .exec() keeps MainWindow modally blocked even while the
            # dialog is minimized -- minimize only affects the window's
            # visual state, not Qt's modal event loop, so Bayram
            # (2026-08-13) could not get back to VenvStudio after
            # minimizing Conflict Manager. .show() makes it non-modal --
            # matches the intent of adding minimize/maximize in the
            # first place (an independent window, not a blocking
            # popup). Keep a reference on self so Python doesn't
            # garbage-collect it the moment this method returns (exec()
            # didn't need this since it blocked until closed; show()
            # returns immediately).
            self._conflict_mgr_dlg = dlg
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()
        except Exception as _e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, tr("error"), tr("could_not_open_conflict_manager").format(e=_e))


    def _install_launcher_env_status(self, app_def):
        """N11: for a pip-based app_def, find every compatible existing env
        across ALL of app_def["env_types"] (not just the first one --
        Bayram, 2026-08-13: "neden sadece venv'i oneriyor? neden uv,
        hatch... bunlari oner miyor?" -- venv/uv/hatch/pdm/poetry all
        ultimately install via pip, so an app good for one is good for
        all of them; only conda/pixi/pipx genuinely differ) and, if set,
        min/max_python. Returns (list[VenvInfo], recommended_types,
        min_py, max_py, note) -- matches may span several env types at
        once, list may be empty/one/several (Bayram: "birden fazla varsa
        dropdown yap" -- let the user pick, don't silently take the first).

        Compatibility source priority -- SAME order as N9's pre-flight
        check in package_ops.py (Bayram, 2026-08-13: every install path
        should go through the same conflict-check source):
          1. CONFLICT_RULES (constants.py) -- the shared, maintained list.
             If it has an entry for this app's package, ITS min/max_python
             wins over whatever launcher_ui.py has for this app -- one
             source of truth instead of two that could quietly disagree.
          2. launcher_ui.py's own min_python/max_python (already researched
             from PyPI's requires_python per app, see v1.6.44 session notes)
             -- used when CONFLICT_RULES has nothing for this package.
          3. Live PyPI wheel check (_check_pypi_wheel_availability, the
             same function N9 falls back to) -- only when NEITHER of the
             above has any data at all, i.e. a package nobody has entered
             constraints for anywhere yet.
        """
        rec_types = app_def.get("env_types") or ["venv"]
        min_py = app_def.get("min_python")
        max_py = app_def.get("max_python")
        note = None

        pkg_name = app_def.get("package", "")
        if pkg_name and pkg_name != "__system__":
            try:
                # F151: this was the third hand-written copy of the same
                # lookup -- package_ops.py had one, conflict_resolver.py was
                # written to end them, and this one stayed behind. It also
                # differed: it tried the raw name against the alias map and
                # then the lowercased one, while package_ops tried them in
                # the other order. Names like PyQt5 are keyed both ways,
                # which is why the difference never showed.
                from src.core.conflict_resolver import rule_for as _rule_for
                _rule = _rule_for(pkg_name)
                if _rule:
                    if _rule.get("min_python"):
                        min_py = _rule["min_python"]
                    if _rule.get("max_python"):
                        max_py = _rule["max_python"]
                    note = _rule.get("note")
            except Exception:
                pass

            # Nothing in CONFLICT_RULES AND nothing in launcher_ui.py's own
            # data either -- last resort, ask PyPI directly (same function,
            # same platform-tag mapping N9 uses).
            if not min_py and not max_py and not note:
                try:
                    import sys as _sys_il
                    _plat = {"win32": "win", "linux": "linux", "darwin": "macos"}.get(_sys_il.platform, "")
                    if _plat:
                        _cur = sys.version_info
                        _live = _check_pypi_wheel_availability(pkg_name, _cur.major, _cur.minor, _plat)
                        if _live.get("checked") and _live.get("available_pyvers"):
                            _avail = _live["available_pyvers"]
                            min_py, max_py = _avail[0], _avail[-1]
                except Exception:
                    pass

        def _in_range(py_ver_str):
            try:
                parts = py_ver_str.split(".")
                major, minor = int(parts[0]), int(parts[1])
            except Exception:
                return True  # unknown version string -- don't block on it
            if min_py:
                mn = tuple(int(x) for x in min_py.split("."))
                if (major, minor) < mn:
                    return False
            if max_py:
                mx = tuple(int(x) for x in max_py.split("."))
                if (major, minor) > mx:
                    return False
            return True

        try:
            envs = self.venv_manager.list_venvs_fast()
        except Exception:
            envs = []
        matches = [info for info in envs
                   if info.env_type in rec_types and _in_range(info.python_version)]
        return matches, rec_types, min_py, max_py, note

    def _show_install_launcher(self):
        """N11: File -> Install Launcher... -- pick an app, get a
        recommended env type/Python version, install into a matching
        existing env or create a new one."""
        apps = getattr(self.package_panel, "app_definitions", []) if hasattr(self, "package_panel") else []
        # B114 (Bayram): conda applications belong here too. The old filter
        # dropped every system_app entry, on the reasoning that they "install
        # via a system package manager, not pip/venv". Half of that was true
        # and half was not: R Console, napari, Glue, Veusz, OpenRefine,
        # ParaView, JupyterHub and MinIO install from conda-forge INTO the
        # environment, exactly like a pip app installs into a venv -- the
        # only difference is which tool does it.
        #
        # What genuinely cannot be installed is an app with a download_url:
        # measured on 2026-09-09, jamovi, JASP, DBeaver, RStudio and Ollama
        # exist in no conda channel at all. Those stay out, and Tools ->
        # External Apps is where they live.
        #
        # So the test is no longer "is it a system app" but "can we install
        # it" -- which is what this dialog is for.
        apps = [a for a in apps if not a.get("download_url")]
        if not apps:
            QMessageBox.information(self, tr("install_launcher"), tr("no_installable_apps_found"))
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(tr("install_launcher"))
        dlg.setMinimumWidth(420)
        layout = QVBoxLayout(dlg)

        layout.addWidget(QLabel(tr("choose_app_to_install")))
        combo = QComboBox()
        for a in apps:
            combo.addItem(f"{a.get('icon', '')} {a['name']}", a)
        layout.addWidget(combo)

        status_label = QLabel()
        status_label.setWordWrap(True)
        layout.addWidget(status_label)

        # Shown only when there's more than one compatible existing env --
        # Bayram: "recommended kisminda birden fazla varsa onlari da
        # dropdown yap" (2026-08-13). One match: install button already
        # names it, no extra picker needed. Zero matches: hidden, nothing
        # to pick from.
        env_pick_label = QLabel(tr("install_into"))
        env_pick_combo = QComboBox()
        layout.addWidget(env_pick_label)
        layout.addWidget(env_pick_combo)
        env_pick_label.setVisible(False)
        env_pick_combo.setVisible(False)

        btn_row = QHBoxLayout()
        install_btn = QPushButton(tr("install"))
        install_btn.setObjectName("primary")
        create_btn = QPushButton(tr("create_new_environment"))
        cancel_btn = QPushButton(tr("cancel"))
        btn_row.addWidget(install_btn)
        btn_row.addWidget(create_btn)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

        state = {"matches": [], "app": None}

        def _refresh():
            app_def = combo.currentData()
            state["app"] = app_def
            matches, rec_types, min_py, max_py, note = self._install_launcher_env_status(app_def)
            state["matches"] = matches
            rec_txt = ", ".join(rec_types)
            py_txt = ""
            if min_py or max_py:
                py_txt = f" • Python {min_py or '?'}–{max_py or 'latest'}"
            # note comes from CONFLICT_RULES when that shared list has an
            # entry for this app's package (e.g. a distutils/build-from-
            # source warning like pygame's) -- surface it, it's exactly
            # the kind of thing the central conflict list exists to say.
            note_txt = f"\nℹ️ {note}" if note else ""

            env_pick_combo.clear()
            if len(matches) > 1:
                # Matches can now span several env types at once (venv AND
                # uv AND hatch...) -- show which type each one is, not just
                # its name, so the choice is meaningful.
                for info in matches:
                    env_pick_combo.addItem(tr("python_3").format(name=info.name, env_type=info.env_type, python_version=info.python_version), info)
                env_pick_label.setVisible(True)
                env_pick_combo.setVisible(True)
                status_label.setText(
                    tr("compatible_with_found_compatible_environments_pi").format(rec_txt=rec_txt, py_txt=py_txt, note_txt=note_txt, len=len(matches))
                )
                install_btn.setEnabled(True)
                install_btn.setText(tr("install"))
            elif len(matches) == 1:
                env_pick_label.setVisible(False)
                env_pick_combo.setVisible(False)
                status_label.setText(
                    tr("compatible_with_found_compatible_environment_pyt").format(rec_txt=rec_txt, py_txt=py_txt, note_txt=note_txt, name=matches[0].name, env_type=matches[0].env_type, python_version=matches[0].python_version)
                )
                install_btn.setEnabled(True)
                install_btn.setText(
                    tr("install_into_name").format(name=matches[0].name))
            else:
                env_pick_label.setVisible(False)
                env_pick_combo.setVisible(False)
                # B130 (Bayram: "eger yoksa create env'a basmadan once ayni
                # sekilde sunlar ve su python versiyonlar olur seklinde
                # asagida not olabilir"). The dialog knew the answer and did
                # not say it: it printed the required RANGE -- "Python
                # 3.9-latest" -- and left the user to work out which of their
                # own Pythons fit, or that none did.
                #
                # Naming the versions actually installed turns a constraint
                # into an instruction, which is what the 5th pillar asks for:
                # say what is needed before anything is run.
                _fit = _compatible_pythons(min_py, max_py)
                if _fit:
                    _hint = ("\n\U0001f4a1 Create one of: "
                             + " or ".join(rec_types)
                             + "  \u2022  with Python "
                             + " / ".join(_fit))
                else:
                    _hint = ("\n\U0001f4a1 None of your installed Pythons fit "
                             "this range. Settings \u2192 Python has a "
                             "downloader.")
                status_label.setText(
                    tr("compatible_with_no_compatible_existing_environme").format(rec_txt=rec_txt, py_txt=py_txt, note_txt=note_txt, hint=_hint)
                )
                install_btn.setEnabled(False)
                install_btn.setText(tr("install"))

        def _fit_text():
            # A dialog does not grow for a label that wraps, so the lines of
            # the text were drawn over each other.
            status_label.ensurePolished()
            m = layout.contentsMargins()
            width = max(dlg.width(), dlg.minimumWidth()) - m.left() - m.right()
            status_label.setMinimumHeight(status_label.heightForWidth(width))
            dlg.adjustSize()

        combo.currentIndexChanged.connect(lambda _i: (_refresh(), _fit_text()))
        _refresh()
        QTimer.singleShot(0, _fit_text)     # the style is known once it shows

        def _do_install():
            app_def = state["app"]
            matches = state["matches"]
            if not matches or not app_def:
                return
            # One match -> that one. Several -> whichever the dropdown has
            # selected (defaults to the first, same as before this change
            # if the user never touches it).
            target_info = env_pick_combo.currentData() if len(matches) > 1 else matches[0]
            if target_info is None:
                return
            # B114: a conda application carries package == "__system__" and
            # its real names in conda_packages. Without this the dialog asked
            # _install_packages for a package literally called "__system__".
            if app_def.get("system_app") and app_def.get("conda_packages"):
                packages = list(app_def["conda_packages"])
            else:
                packages = app_def.get("install_packages",
                                       [app_def.get("package")])
            target = target_info.name
            for row in range(self.env_table.rowCount()):
                _ni = self.env_table.item(row, 0)
                if _ni and _ni.text().strip() == target:
                    self.env_table.selectRow(row)
                    self._on_env_selected()
                    break
            self._switch_page(0)
            if hasattr(self, "package_panel"):
                QTimer.singleShot(400, lambda: self.package_panel._install_packages(packages, hint_name=app_def["name"]) if self.package_panel else None)
            dlg.accept()

        def _do_create():
            dlg.accept()
            self._create_env()

        install_btn.clicked.connect(_do_install)
        create_btn.clicked.connect(_do_create)
        cancel_btn.clicked.connect(dlg.reject)
        dlg.exec()

    def _populate_recent_menu(self):
        """Rebuild the Recent Environments submenu from recent_envs.json."""
        self._recent_menu.clear()
        try:
            from src.core.recent_envs import RecentEnvsManager
            mgr = RecentEnvsManager()
            entries = mgr.load()
        except Exception:
            entries = []

        if not entries:
            empty_action = QAction(f"    {tr('no_recent_environments')}", self)
            empty_action.setEnabled(False)
            self._recent_menu.addAction(empty_action)
            return

        # TYPE icons
        _icons = {
            "venv": "🐍", "uv": "⚡", "poetry": "📜",
            "pipx": "📦", "conda": "🦎",
        }
        for entry in entries:
            name       = entry.get("name", "?")
            path       = entry.get("path", "")
            env_type   = entry.get("type", "venv")
            last_opened = entry.get("last_opened", "")[:16].replace("T", "  ")
            icon       = _icons.get(env_type, "🐍")
            label      = f"{icon} {name}   —   {last_opened}"
            action = QAction(label, self)
            action.setToolTip(path)
            action.triggered.connect(
                lambda checked=False, p=path, n=name: self._open_recent_env(n, p)
            )
            self._recent_menu.addAction(action)

        self._recent_menu.addSeparator()
        clear_action = QAction(f"🗑️ {tr('clear_recent_list')}", self)
        clear_action.triggered.connect(self._clear_recent_envs)
        self._recent_menu.addAction(clear_action)

    def _populate_recent_projects_menu(self):
        """Rebuild the Recent Projects submenu from the config.

        Projects are recorded by the New Project dialog rather than by a
        manager class: unlike environments, VenvStudio does not own them after
        creation -- the tool does -- so there is nothing to keep in sync beyond
        the path.
        """
        self._recent_proj_menu.clear()
        try:
            entries = self.config.get("recent_projects", []) or []
        except Exception:
            entries = []

        _live = [e for e in entries
                 if isinstance(e, dict) and _os_pm.path.isdir(e.get("path", ""))]

        if not _live:
            empty_action = QAction(f"    {tr('no_recent_projects')}", self)
            empty_action.setEnabled(False)
            self._recent_proj_menu.addAction(empty_action)
            return

        _icons = {"uv": "\u26a1", "poetry": "\U0001f4dc", "hatch": "\U0001f423",
                  "pdm": "\U0001f4e6", "pixi": "\U0001f9ea"}
        for entry in _live:
            name = entry.get("name", "?")
            path = entry.get("path", "")
            tool = entry.get("tool", "")
            when = entry.get("created", "")
            icon = _icons.get(tool, "\U0001f4c1")
            label = f"{icon} {name}   \u2014   {when}"

            # A submenu rather than a single action: opening a terminal is the
            # likelier next step, but not the only one -- sometimes you just
            # want to see the files. Guessing which would be wrong half the
            # time, and the guess is cheap to avoid.
            _sub = QMenu(label, self)
            _sub.setToolTipsVisible(True)

            _act_term = QAction(f"💻  {tr('open_terminal')}", self)
            _act_term.setToolTip(path)
            _act_term.triggered.connect(
                lambda checked=False, p=path: self._open_recent_project(p))
            _sub.addAction(_act_term)

            _act_dir = QAction(f"📂  {tr('open_folder')}", self)
            _act_dir.setToolTip(path)
            _act_dir.triggered.connect(
                lambda checked=False, p=path: self._open_project_folder(p))
            _sub.addAction(_act_dir)

            _sub.addSeparator()
            _act_path = QAction(f"   {path}", self)
            _act_path.setEnabled(False)
            _sub.addAction(_act_path)

            self._recent_proj_menu.addMenu(_sub)

        self._recent_proj_menu.addSeparator()
        clear_action = QAction(f"🗑️ {tr('clear_recent_list')}", self)
        clear_action.triggered.connect(self._clear_recent_projects)
        self._recent_proj_menu.addAction(clear_action)

    def _open_recent_project(self, path: str):
        """Open a terminal in the project.

        A project is not something VenvStudio displays -- it is a folder its
        tool works in -- so the useful thing to do with one is to be there.
        """
        if not _os_pm.path.isdir(path):
            QMessageBox.warning(
                self, tr("not_there_any_more"),
                tr("this_project_folder_no_longer_exists").format(path=path))
            self._populate_recent_projects_menu()
            return
        try:
            from src.utils.platform_utils import open_terminal_at
            if not off_ui(open_terminal_at, path):
                QMessageBox.warning(
                    self, tr("terminal"),
                    tr("a_terminal_could_not_be_opened").format(path=path))
        except Exception as e:
            QMessageBox.warning(self, tr("terminal"), f"{type(e).__name__}: {e}")

    def _open_project_folder(self, path: str):
        """Show the project in the system file manager."""
        if not _os_pm.path.isdir(path):
            QMessageBox.warning(
                self, tr("not_there_any_more"),
                tr("this_project_folder_no_longer_exists").format(path=path))
            self._populate_recent_projects_menu()
            return
        try:
            from src.utils.platform_utils import open_folder
            ok, msg = open_folder(path)
            if not ok:
                QMessageBox.warning(self, tr("open_folder"), msg)
        except Exception as e:
            QMessageBox.warning(self, tr("open_folder"), f"{type(e).__name__}: {e}")

    def _clear_recent_projects(self):
        try:
            self.config.set("recent_projects", [])
            self.config.save()
        except Exception:
            pass
        self._populate_recent_projects_menu()

    def _open_recent_env(self, name: str, path: str):
        """Select env in table by path; show Packages panel."""
        from pathlib import Path as _Path
        # Find row in env table matching this path. My first attempt
        # read Qt.UserRole off column 0 -- but env_list.py never
        # actually WRITES a path there (that UserRole slot holds the
        # env_type string on column 1 instead). The real full path
        # lives as a TOOLTIP on the Path column (column 2) --
        # confirmed via _get_env_path()'s existing, working reads of
        # `self.env_table.item(row, 2).toolTip()`. Comparison still
        # uses Path.resolve() (not raw normcase) for robustness
        # against textual formatting differences.
        def _norm(p):
            try:
                return str(_Path(str(p)).resolve()).casefold()
            except Exception:
                return str(p).casefold()
        _target = _norm(path)
        if not hasattr(self, "env_table"):
            return
        for row in range(self.env_table.rowCount()):
            path_item = self.env_table.item(row, 2)
            item_path = path_item.toolTip() if path_item else None
            if item_path and _norm(item_path) == _target:
                self.env_table.selectRow(row)
                # _on_env_selected takes no arguments -- it reads the
                # current selection from self.env_table itself. This
                # line was passing `row` (pre-existing bug, never hit
                # before because the loop above never found a match
                # until this fix -- see the tooltip/UserRole fix
                # above) -- Bayram (2026-08-14) hit it via a real
                # TypeError as soon as the match-finding started
                # working.
                self._on_env_selected()
                # Bayram (2026-08-14): "neden explorer'da yerine
                # goturmuyor" -- selecting the row in VenvStudio's
                # own table wasn't the whole expectation; also open
                # the folder in the system file manager, reusing the
                # exact same mechanism as the "📁 Open Folder" context-
                # menu action. Relies on the selectRow() above already
                # having set the table selection _open_env_folder reads.
                if hasattr(self, "_open_env_folder"):
                    self._open_env_folder()
                # Update recency
                try:
                    from src.core.recent_envs import RecentEnvsManager
                    RecentEnvsManager().touch(name, path)
                    self._populate_recent_menu()
                except Exception:
                    pass
                return
        # Env not found in table (deleted) — remove from recent list
        try:
            from src.core.recent_envs import RecentEnvsManager
            RecentEnvsManager().remove(path)
            self._populate_recent_menu()
        except Exception:
            pass
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.information(
            self, tr("not_found_6"),
            tr("environment_could_not_be_found_it").format(name=name, path=path)
        )

    def _clear_recent_envs(self):
        """Clear the recent environments list."""
        try:
            from src.core.recent_envs import RecentEnvsManager
            RecentEnvsManager().clear()
            self._populate_recent_menu()
        except Exception:
            pass

    def _track_recent(self, name: str, path: str, env_type: str):
        """Write recent env entry and refresh menu (called deferred)."""
        try:
            from src.core.recent_envs import RecentEnvsManager
            RecentEnvsManager().touch(name, path, env_type=env_type)
            if hasattr(self, "_recent_menu"):
                self._populate_recent_menu()
        except Exception:
            pass

