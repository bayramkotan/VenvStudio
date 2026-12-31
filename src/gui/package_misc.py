"""VenvStudio - Package Panel: Misc Mixin
Context menus, filters, PyPI info dialog, progress/finish callbacks,
outdated check, preset copy/uninstall, tab lifecycle (moved from
package_panel.py).
"""
import os
from src.gui.styles import themed
import sys
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QMenu, QMessageBox,
    QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt, QThread, Signal

from src.utils.i18n import tr
from src.utils import links  # B278: the addresses, written once
from src.utils.platform_utils import get_platform, get_python_executable, subprocess_args
from src.gui.package_panel_common import WorkerThread
from src.gui.off_ui import off_ui
from src.gui.icon_font import plain


class PackageMiscMixin:
    """Mixin for PackagePanel: context menus, filters, info dialogs, misc callbacks."""

    def _pkg_table_context_menu(self, position):
        """Right-click context menu for packages table."""
        rows = self.packages_table.selectionModel().selectedRows()
        if not rows:
            return

        menu = QMenu(self)
        _env_type = getattr(self, "_current_env_type", "venv")
        _prefixes = {
            "venv": "pip install", "uv": "uv pip install",
            "poetry": "poetry add",
            "conda": "conda install", "pipx": "pipx install",
        }
        _prefix = _prefixes.get(_env_type, "pip install")

        # Gather selected package names
        selected_pkgs = []
        for idx in rows:
            item = self.packages_table.item(idx.row(), 0)
            ver_item = self.packages_table.item(idx.row(), 1)
            if item:
                pkg = item.text().strip()
                ver = ver_item.text().strip() if ver_item else ""
                selected_pkgs.append((pkg, ver))

        if len(selected_pkgs) == 1:
            pkg, ver = selected_pkgs[0]
            menu.addAction(f"ℹ️ {tr('package_info')}", lambda: self._show_pip_info(pkg))
            menu.addSeparator()
            menu.addAction(f"📋 {tr('copy')}: {_prefix} {pkg}", lambda p=pkg: self._copy_to_clipboard(f"{_prefix} {p}"))
            menu.addAction(f"📋 {tr('copy')}: {_prefix} {pkg}=={ver}", lambda p=pkg, v=ver: self._copy_to_clipboard(f"{_prefix} {p}=={v}"))
            menu.addSeparator()
            menu.addAction(f"📋 {tr('copy_package_name')}", lambda: self._copy_to_clipboard(pkg))
            menu.addAction(f"🌐 {tr('open_on_pypi')}", lambda: self._open_pypi(pkg))
        else:
            names = " ".join(p for p, _ in selected_pkgs)
            menu.addAction(f"📋 {tr('copy')}: {_prefix} {names}", lambda: self._copy_to_clipboard(f"{_prefix} {names}"))
            pinned = " ".join(f"{p}=={v}" for p, v in selected_pkgs if v)
            if pinned:
                menu.addAction(f"📋 {tr('copy_with_versions')}", lambda: self._copy_to_clipboard(f"{_prefix} {pinned}"))

        menu.exec(self.packages_table.viewport().mapToGlobal(position))

    def _catalog_table_context_menu(self, position):
        """Right-click context menu for catalog table — same style as Installed."""
        row = self.catalog_table.rowAt(position.y())
        if row < 0:
            return

        pkg_item = self.catalog_table.item(row, 1)
        desc_item = self.catalog_table.item(row, 2)
        if not pkg_item:
            return

        pkg = pkg_item.text().strip()
        is_installed = pkg.lower() in self.installed_package_names

        menu = QMenu(self)
        _env_type = getattr(self, "_current_env_type", "venv")
        _prefixes = {
            "venv": "pip install", "uv": "uv pip install",
            "poetry": "poetry add",
            "conda": "conda install", "pipx": "pipx install",
        }
        _prefix = _prefixes.get(_env_type, "pip install")

        menu.addAction(f"ℹ️ {tr('package_info')}", lambda: self._show_pip_info(pkg))
        if not is_installed:
            menu.addAction(f"⬇️ {tr('install')} {pkg}", lambda: self._install_packages([pkg], hint_name=pkg))
        menu.addSeparator()
        menu.addAction(f"📋 {tr('copy')}: {_prefix} {pkg}", lambda: self._copy_to_clipboard(f"{_prefix} {pkg}"))
        menu.addAction(f"📋 {tr('copy_package_name')}", lambda: self._copy_to_clipboard(pkg))
        menu.addSeparator()
        menu.addAction(f"🌐 {tr('open_on_pypi')}", lambda: self._open_pypi(pkg))
        menu.exec(self.catalog_table.viewport().mapToGlobal(position))

    def _show_pip_info(self, pkg_name: str):
        """Show package info — pip show if installed, PyPI API if not."""
        if not self.pip_manager:
            return

        info_text = ""
        from_pypi = False

        # Try pip show first (installed packages)
        try:
            python_exe = get_python_executable(self.pip_manager.venv_path)
            result = off_ui(subprocess.run,
                [str(python_exe), "-m", "pip", "show", pkg_name],
                **subprocess_args(capture_output=True, text=True, timeout=10)
            )
            output = result.stdout.strip()
            if output and "WARNING" not in output.split("\n")[0]:
                info_text = output
        except Exception:
            pass

        # pip yoksa (uv env'leri pip'siz gelir!) pip show her pakette boş döner
        # ve her şey yanlışlıkla "Not installed" görünürdü (B182).
        # Fallback: env python'ıyla stdlib importlib.metadata — pip gerektirmez.
        if not info_text:
            try:
                _code = (
                    "import sys\n"
                    "from importlib.metadata import metadata, PackageNotFoundError\n"
                    "try:\n"
                    "    m = metadata(sys.argv[1])\n"
                    "except PackageNotFoundError:\n"
                    "    sys.exit(3)\n"
                    "for k in ('Name', 'Version', 'Summary', 'Author',\n"
                    "          'Author-email', 'License', 'Home-page',\n"
                    "          'Requires-Python'):\n"
                    "    v = m.get(k)\n"
                    "    if v:\n"
                    "        print(f\"{k}: {v}\")\n"
                    "reqs = m.get_all('Requires-Dist') or []\n"
                    "if reqs:\n"
                    "    print('Requires: ' + ', '.join(reqs))\n"
                )
                result = off_ui(subprocess.run,
                    [str(python_exe), "-c", _code, pkg_name],
                    **subprocess_args(capture_output=True, text=True, timeout=10)
                )
                if result.returncode == 0 and result.stdout.strip():
                    info_text = result.stdout.strip()
            except Exception:
                pass

        # Not installed — fetch from PyPI JSON API
        if not info_text:
            from_pypi = True
            try:
                import socket, ssl, json as _json
                host = links.PYPI_HOST
                path = f"/pypi/{pkg_name}/json"
                ctx = ssl.create_default_context()
                with socket.create_connection((host, 443), timeout=8) as sock:
                    with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                        req = (
                            f"GET {path} HTTP/1.1\r\n"
                            f"Host: {host}\r\n"
                            f"User-Agent: VenvStudio\r\n"
                            f"Accept: application/json\r\n"
                            f"Connection: close\r\n\r\n"
                        )
                        ssock.sendall(req.encode("utf-8"))
                        chunks = []
                        while True:
                            chunk = ssock.recv(4096)
                            if not chunk:
                                break
                            chunks.append(chunk)
                raw = b"".join(chunks).decode("utf-8", errors="replace")
                body = raw.split("\r\n\r\n", 1)[1] if "\r\n\r\n" in raw else raw
                data = _json.loads(body)
                info = data.get("info", {})
                deps = info.get("requires_dist") or []
                info_text = (
                    f"Name: {info.get('name', pkg_name)}\n"
                    f"Version: {info.get('version', '?')}\n"
                    f"Summary: {info.get('summary', '')}\n"
                    f"Author: {info.get('author', '') or info.get('author_email', '')}\n"
                    f"License: {info.get('license', '')}\n"
                    f"Home-page: {info.get('home_page', '') or info.get('project_url', '')}\n"
                    f"Requires-Python: {info.get('requires_python', '')}\n"
                    f"Requires-Dist: {', '.join(deps[:15])}"
                )
            except Exception:
                info_text = f"Name: {pkg_name}\nStatus: Not installed — could not fetch info from PyPI"

        dialog = QDialog(self)
        dialog.setWindowTitle(
            "📦 " + tr("package_info_title").format(pkg=pkg_name))
        dialog.setMinimumSize(520, 400)
        dialog.resize(600, 450)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(8)

        # Source indicator
        if from_pypi:
            source_lbl = QLabel(f"⚠️ {tr('not_installed_from_pypi')}")
            source_lbl.setStyleSheet(themed(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_tiny']}px; padding: 2px 0;"))
            layout.addWidget(source_lbl)

        # Scrollable info area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        info_frame = QFrame()
        info_frame.setStyleSheet(
            f"QFrame {{ background-color: {self._c()['card']}; border: 1px solid {self._c()['border']}; border-radius: 6px; padding: 4px; }}"
        )
        info_layout = QVBoxLayout(info_frame)
        info_layout.setSpacing(4)

        pypi_url = None
        for line in info_text.splitlines():
            if ":" in line:
                key, _, val = line.partition(":")
                key = key.strip()
                val = val.strip()

                display_val = val
                if len(val) > 200:
                    display_val = val[:200] + "…"

                row = QHBoxLayout()
                key_lbl = QLabel(f"{key}:")
                key_lbl.setFixedWidth(120)
                key_lbl.setStyleSheet(f"color: {self._c()['accent']}; font-weight: bold; font-size: {self._c()['fs_small']}px;")
                key_lbl.setAlignment(Qt.AlignTop)
                val_lbl = QLabel(display_val)
                val_lbl.setWordWrap(True)
                val_lbl.setStyleSheet(f"color: {self._c()['fg']}; font-size: {self._c()['fs_small']}px;")
                val_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
                if val != display_val:
                    val_lbl.setToolTip(val)
                row.addWidget(key_lbl)
                row.addWidget(val_lbl, 1)
                info_layout.addLayout(row)
                if key.lower() == "home-page" and val.startswith("http"):
                    pypi_url = val

        info_layout.addStretch()
        scroll.setWidget(info_frame)
        layout.addWidget(scroll)

        btn_row = QHBoxLayout()
        if from_pypi:
            install_btn = QPushButton(plain(f"⬇️ {tr('install')}"))
            install_btn.setObjectName("success")
            install_btn.setToolTip(tr("install_pkg_tip").format(pkg=pkg_name))
            install_btn.clicked.connect(
                lambda: (dialog.accept(), self._install_packages([pkg_name], hint_name=pkg_name))
            )
            btn_row.addWidget(install_btn)
        if pypi_url:
            home_btn = QPushButton(f"🌐 {tr('home')}")
            home_btn.setObjectName("secondary")
            home_btn.setToolTip(tr("open_homepage"))
            home_btn.clicked.connect(lambda: __import__("src.utils.platform_utils", fromlist=["open_url"]).open_url(pypi_url))
            btn_row.addWidget(home_btn)
        pypi_btn = QPushButton("📦 PyPI")
        pypi_btn.setObjectName("secondary")
        pypi_btn.setToolTip(
            tr("open_pkg_on_pypi_tip").format(pkg=pkg_name))
        pypi_btn.clicked.connect(lambda: __import__("src.utils.platform_utils", fromlist=["open_url"]).open_url(links.pypi_project(pkg_name)))
        btn_row.addWidget(pypi_btn)
        copy_btn = QPushButton(f"📋 {tr('copy')}")
        copy_btn.setObjectName("secondary")
        copy_btn.setToolTip(tr("copy_all_info_tip"))
        copy_btn.clicked.connect(lambda: self._copy_to_clipboard(info_text))
        btn_row.addWidget(copy_btn)
        btn_row.addStretch()
        close_btn = QPushButton(tr("close"))
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        dialog.exec()

    def _copy_to_clipboard(self, text):
        """Copy text to clipboard."""
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(text)
        self.status_label.setText(
            "📋 " + tr("copied_text").format(text=text))

    def _open_pypi(self, package_name):
        """Open package page on PyPI."""
        from src.utils.platform_utils import open_url
        open_url(links.pypi_project(package_name))

    def _filter_installed(self, text: str):
        for row in range(self.packages_table.rowCount()):
            item = self.packages_table.item(row, 0)
            if item:
                match = text.lower() in item.text().lower()
                self.packages_table.setRowHidden(row, not match)

    # ── Helpers ──

    @staticmethod
    def _tail(message, limit: int = 2000) -> str:
        """The END of a tool's output, not its beginning (B154).

        These messages were cut with message[:500], and pip prints progress
        first and the reason last -- so the cut removed exactly the part
        worth reading. Bayram watched an install fail at:

            Getting requirements to build wheel: sta

        ...which is a progress line, chopped mid-word, with the actual error
        several lines further down and never shown.

        The limit is generous because the failure is usually a traceback from
        a build backend, and the last line alone rarely explains it.
        """
        _m = str(message or "")
        if len(_m) <= limit:
            return _m
        return "\u2026 (earlier output omitted)\n" + _m[-limit:]

    def _show_command_hint(self, title, command, vs_equivalent: str = ""):
        """Show the terminal command behind an action.

        VenvStudio automates these operations, but the point is that the user
        can also learn them: whatever they click, they should be able to see
        what they would have typed. The command goes to the panel's output log
        and to the application log in a box of its own, so it stands out from
        the surrounding chatter and stays on one unbroken line to copy.

        vs_equivalent: the same operation via the `vs` CLI, if one exists
        (e.g. "vs install ml numpy pandas") -- shown as an extra bold line
        under the raw command. Leave blank when there is no vs equivalent.

        Silenced by turning off "Show equivalent commands" in Settings.
        """
        if not self._get_config("show_commands", True):
            return
        if hasattr(self, "output_log"):
            self._append_log("\n💡 Equivalent command:")
            self._append_log(f"   {command}\n")
        try:
            from src.utils.logger import banner_command
            _env = ""
            if getattr(self, "pip_manager", None) and getattr(
                    self.pip_manager, "venv_path", None):
                _env = self.pip_manager.venv_path.name
            # B148d: same wording as the launcher banners.
            from src.utils.platform_utils import env_context as _ectx
            _lbl = getattr(self, "_explicit_env_label", "")
            _ctx = (f"{title} {_ectx(_lbl or _env, bool(_lbl))}".strip()
                    if (_env or _lbl) else str(title))
            banner_command(command, context=_ctx, vs_equivalent=vs_equivalent)
        except Exception:
            pass
        self._set_env_cmd_strip(command)

    def _set_env_cmd_strip(self, command: str):
        """Put the command in the header strip, next to the env details.

        The log is thorough but nobody watches it while clicking. Showing the
        last command in the header answers "what did that just run?" without
        leaving the page, and the button beside it copies the text verbatim.
        """
        _lbl = getattr(self, "env_cmd_label", None)
        _btn = getattr(self, "env_cmd_copy_btn", None)
        if _lbl is None:
            return
        command = str(command or "").strip()
        if not command:
            _lbl.setVisible(False)
            if _btn is not None:
                _btn.setVisible(False)
            return
        self._env_cmd_full = command
        # Elide in the middle: the tool name at the front and the package
        # names at the end are the informative parts; a long env path in the
        # middle is not.
        _shown = command
        if len(_shown) > 88:
            _shown = _shown[:48] + " … " + _shown[-37:]
        _lbl.setText(f"\U0001f4bb  {_shown}")
        _lbl.setToolTip(command)
        _lbl.setVisible(True)
        if _btn is not None:
            _btn.setVisible(True)

    def _copy_env_cmd(self):
        """Copy the command shown in the header strip."""
        _cmd = getattr(self, "_env_cmd_full", "")
        if not _cmd:
            return
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(_cmd)
        _btn = getattr(self, "env_cmd_copy_btn", None)
        if _btn is not None:
            _btn.setText("\u2705")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(
                1200, lambda: _btn.setText("\U0001f4cb"))

    def _on_progress(self, message: str):
        self.status_label.setText(message)
        self._append_log(message)
        # Rotation reached a new mirror -> allow skipping this one too.
        if message.startswith("Trying mirror ["):
            _btn = getattr(self, "skip_mirror_btn", None)
            if _btn is not None and _btn.isVisible():
                _btn.setEnabled(True)

    def _on_install_finished(self, success: bool, message: str):
        # _set_busy(False) intentionally NOT called here on the success
        # path -- the progress bar used to vanish the instant the worker
        # finished, while the packages table was still empty/stale for
        # another 1-4s while refresh_packages() reloads it asynchronously
        # (Bayram: "successfully installed diyor, progress bar kayboluyor
        # ama form hala takili"). It now stays visible through that reload
        # and is cleared in _on_packages_loaded() once the table is
        # actually populated. The failure path below has no reload to wait
        # for, so it still clears busy immediately, right where it is.
        self._append_log(f"\n{'✅ Success' if success else '❌ Failed'}: "
                          f"{self._tail(message)}")

        # B31: save the run AFTER the result line, so the history records
        # how it ended and not just what pip printed along the way.
        try:
            self._log_run_end()
        except Exception:
            pass

        # Log for debugging (especially EXE/AppImage builds)
        try:
            from src.utils.logger import get_logger
            log = get_logger("venvstudio.install")
            _kind = getattr(self, "_pkg_op_kind", "Install")
            if success:
                log.info(f"✅ [{_kind}] OK: {message[:200]}")
            else:
                log.warning(f"❌ [{_kind}] FAILED: {message}")   # B154: loga TAMAMI
        except Exception:
            pass

        if success:
            self.status_label.setText(tr("operation_completed"))
            # Invalidate all caches so next read is fresh
            self._invalidate_cache()
            self._invalidate_env_cache()
            # B182 follow-up: refresh the env info bar at the top of the
            # Packages page (size + package count badges). Without this
            # the header still shows the pre-install values until the
            # user navigates away and back.
            try:
                _cur_path = getattr(self, "_current_venv_path", None)
                _cur_backend = getattr(self, "_current_backend", "pip")
                if _cur_path:
                    self._update_env_info_bar(_cur_path, _cur_backend)
            except Exception:
                pass
            # B182 race fix: refresh_packages() runs subprocess async.
            # Emitting env_refresh_requested *now* would race with the
            # cache write in _on_packages_loaded — MainWindow would read
            # the OLD pkg count from cache. Set a flag instead so
            # _on_packages_loaded emits *after* the new count is saved.
            self._emit_env_refresh_after_load = True
            self.refresh_packages()
        else:
            self._set_busy(False)
            if "cancelled" not in message.lower():
                # Friendly log message instead of popup
                if "no matching distribution" in message.lower() or "could not find" in message.lower():
                    self.status_label.setText(f"⚠️ {tr('packages_not_on_pypi')}")
                    self._append_log(
                        "\n⚠️ Some packages could not be found on PyPI.\n"
                        "Please check the package names and try again.\n"
                        "You can search at: https://pypi.org"
                    )
                else:
                    self.status_label.setText(f"❌ {tr('operation_failed')}")
                    self._append_log(f"\n❌ {self._tail(message)}")
            else:
                self.status_label.setText(f"⛔ {tr('operation_cancelled')}")

    def _cancel_operation(self):
        if self.current_worker and self.current_worker.isRunning():
            reply = QMessageBox.question(
                self, tr("cancel_operation"),
                tr("cancel_operation_q"),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply == QMessageBox.Yes:
                self.status_label.setText(f"⛔ {tr('cancelling')}")
                self.current_worker.cancel()
                # Do NOT terminate(): the worker blocks inside
                # subprocess.communicate(), and killing the OS thread
                # there corrupts interpreter state -> Windows access
                # violation (same crash class fixed in env_state.py).
                # A worker that ignores cancel() is detached instead.
                if not self.current_worker.wait(3000):
                    self._abandon_worker(self.current_worker)
                self._set_busy(False)
                self.status_label.setText(f"⛔ {tr('operation_cancelled')}")
                self._append_log("\n⛔ Operation cancelled by user")

    def _abandon_worker(self, worker):
        """Detach a worker that ignored cancel() instead of killing it.

        Disconnects its signals so a late result cannot land in the UI, and
        keeps a reference so the QThread object is not garbage-collected
        while its OS thread is still alive (destroying a running QThread is
        fatal on Windows). Long conda operations can take minutes; they are
        left to finish on their own with their result discarded.
        """
        if worker is None:
            return
        if getattr(self, "current_worker", None) is worker:
            self.current_worker = None
        for _sig in ("finished", "progress", "output", "error"):
            try:
                getattr(worker, _sig).disconnect()
            except Exception:
                pass
        if not worker.isRunning():
            return
        if not hasattr(self, "_abandoned_workers"):
            self._abandoned_workers = []
        self._abandoned_workers = [w for w in self._abandoned_workers
                                   if w.isRunning()]
        self._abandoned_workers.append(worker)
        try:
            from src.utils.logger import get_logger
            get_logger("venvstudio.install").info(
                f"\U0001f4a4 [Cancel] worker did not stop in time; "
                f"abandoned ({len(self._abandoned_workers)} pending)"
            )
        except Exception:
            pass

    def _check_outdated(self):
        """Check for outdated packages and show update option."""
        if not self.pip_manager:
            return
        self._set_busy(True)
        self.status_label.setText(tr("checking_for_updates"))

        class OutdatedWorker(QThread):
            finished = Signal(list)
            def __init__(self, pip_mgr):
                super().__init__()
                self.pip_mgr = pip_mgr
            def run(self):
                outdated = self.pip_mgr.list_outdated()
                self.finished.emit(outdated)

        self._outdated_worker = OutdatedWorker(self.pip_manager)
        self._outdated_worker.finished.connect(self._on_outdated_result)
        self._outdated_worker.start()

    def _on_outdated_result(self, outdated):
        self._set_busy(False)
        if not outdated:
            self.status_label.setText(tr("no_updates"))
            QMessageBox.information(self, tr("updates"), tr("no_updates"))
            return

        self.status_label.setText(tr("outdated_packages").format(n=len(outdated)))

        msg = tr("outdated_packages").format(n=len(outdated)) + "\n\n"
        for pkg in outdated:
            msg += f"  {pkg.name}: {pkg.version} → {pkg.latest_version}\n"
        msg += f"\n{tr('update_all')}?"

        reply = QMessageBox.question(
            self, tr("updates"), msg,
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            pkg_names = [p.name for p in outdated]
            # Log updates the same way installs are logged (previously the
            # update path emitted nothing, so the log looked empty during
            # package upgrades).
            self._pkg_op_kind = "Update"  # so _on_install_finished logs [Update] OK/FAILED
            try:
                _et_upd = getattr(self, "_current_env_type", "venv")
                _env_name = self.pip_manager.venv_path.name if self.pip_manager else "?"
                _shown = ", ".join(
                    f"{p.name} {p.version}→{p.latest_version}" for p in outdated[:8]
                ) + (f" (+{len(outdated) - 8} more)" if len(outdated) > 8 else "")
                from src.utils.logger import get_logger
                get_logger("venvstudio.install").info(
                    f"📦 [Update] env='{_env_name}' type={_et_upd} "
                    f"packages({len(pkg_names)}): {_shown}"
                )
            except Exception:
                pass
            self._set_busy(True)
            self.current_worker = WorkerThread(
                self.pip_manager.install_packages, pkg_names, upgrade=True
            )
            self.current_worker.progress.connect(self._on_progress)
            self.current_worker.finished.connect(self._on_install_finished)
            self.current_worker.start()

    def _copy_preset_command(self, packages):
        """Copy install command to clipboard (env-type-aware)."""
        _env_type = getattr(self, "_current_env_type", "venv")
        _cmd_prefixes = {
            "venv":   "pip install",
            "uv":     "uv pip install",
            "poetry": "poetry add",
            "conda":  "conda install",
            "pipx":   "pipx install",
        }
        _prefix = _cmd_prefixes.get(_env_type, "pip install")
        cmd = f"{_prefix} {' '.join(packages)}"
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(cmd)
        self.status_label.setText(f"📋 {tr('command_copied')}")

    def _copy_launcher_commands(self, install_cmd: str, run_cmd: str, app_name: str):
        """Copy both install and run commands, and SHOW them (B142c).

        Bayram: the clipboard button said "Copied" and nothing else. Copying
        a command the user cannot see is the one case where this application
        teaches least -- they have to paste it somewhere to find out what
        they took.
        """
        from PySide6.QtWidgets import QApplication
        full_cmd = f"{install_cmd}\n{run_cmd}"
        QApplication.clipboard().setText(full_cmd)
        self.status_label.setText(
            "📋 " + tr("copied_install_run").format(app=app_name))
        self._show_command_hint(f"{app_name}", run_cmd,
                                vs_equivalent=install_cmd)

    def _uninstall_preset(self, packages: list, preset_name: str):
        """Uninstall all packages in a preset with confirmation."""
        if not self.pip_manager:
            QMessageBox.warning(self, tr("warning"), tr("select_environment"))
            return

        # Find which packages are actually installed
        normalized_installed = {p.lower().replace("-", "_").replace(".", "_") for p in self.installed_package_names}
        installed_pkgs = [
            p for p in packages
            if p.lower().replace("-", "_").replace(".", "_") in normalized_installed
        ]

        if not installed_pkgs:
            QMessageBox.information(self, preset_name, tr("no_packages_from_this_preset_are"))
            return

        reply = QMessageBox.question(
            self, tr("uninstall_3").format(preset_name=preset_name),
            tr("are_you_sure_you_want_to_3").format(p0=', '.join(installed_pkgs)),
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        # B32: second of the three removal paths. Same function as the
        # Packages tab and the launcher use -- a preset can easily hold the
        # one package that half the environment is built on.
        try:
            from src.gui.conflict_manager import confirm_removal
            if not confirm_removal(
                    self, installed_pkgs,
                    getattr(self.pip_manager, "python_exe", ""),
                    getattr(self, "_current_env_type", "venv")):
                return
        except Exception:
            pass

        # Log it like every other package operation, and go through the shared
        # worker factory. This path used to call pip_manager directly, which
        # meant two things: nothing appeared in the log, and conda or pipx
        # packages were "uninstalled" with pip, which removes nothing.
        _env_name_pr = ""
        if getattr(self.pip_manager, "venv_path", None):
            _env_name_pr = self.pip_manager.venv_path.name
        _env_type_pr = getattr(self, "_current_env_type", "venv")
        self._pkg_op_kind = "Uninstall"
        try:
            from src.utils.logger import get_logger as _gl_pr
            _shown_pr = ", ".join(installed_pkgs[:8])
            if len(installed_pkgs) > 8:
                _shown_pr += f" (+{len(installed_pkgs) - 8} more)"
            _gl_pr("venvstudio.install").info(
                f"\U0001f5d1 [Uninstall] env='{_env_name_pr}' "
                f"type={_env_type_pr} source='{preset_name}' "
                f"packages({len(installed_pkgs)}): {_shown_pr}"
            )
        except Exception:
            pass

        _uninstall_cmds_pr = {
            "venv":   "pip uninstall -y {packages}",
            "uv":     "uv pip uninstall {packages}",
            "poetry": "poetry remove {packages}",
            "conda":  "conda remove {packages}",
            "pipx":   "pipx uninstall {packages}",
        }
        self._show_command_hint(
            preset_name,
            _uninstall_cmds_pr.get(_env_type_pr, "pip uninstall -y {packages}")
            .format(packages=" ".join(installed_pkgs))
        )

        self._set_busy(True)
        self.status_label.setText(
            tr("uninstalling").format(name=preset_name))
        self.current_worker = self._make_uninstall_worker(installed_pkgs)
        self.current_worker.progress.connect(self._on_progress)
        self.current_worker.finished.connect(self._on_install_finished)
        self.current_worker.start()

    def _filter_catalog(self, text: str):
        """Filter catalog rows by search text."""
        for row in range(self.catalog_table.rowCount()):
            name_item = self.catalog_table.item(row, 1)
            desc_item = self.catalog_table.item(row, 2)
            if name_item:
                match = text.lower() in name_item.text().lower()
                if desc_item:
                    english = str(desc_item.data(Qt.UserRole) or "")
                    match = (match or text.lower() in desc_item.text().lower()
                             or text.lower() in english.lower())
                self.catalog_table.setRowHidden(row, not match)

    def _set_busy(self, busy: bool):
        self.progress_bar.setVisible(busy)
        self.cancel_btn.setVisible(busy)
        # Mirror skipping only applies to conda (micromamba) operations.
        _btn = getattr(self, "skip_mirror_btn", None)
        if _btn is not None:
            _is_conda = getattr(self, "_current_env_type", "venv") == "conda"
            _btn.setVisible(busy and _is_conda)
            _btn.setEnabled(True)
        self.tabs.setEnabled(not busy)

    def _skip_conda_mirror(self):
        """Abandon the current conda mirror and move to the next one."""
        try:
            from src.core.micromamba_installer import request_mirror_skip
        except Exception:
            return
        _btn = getattr(self, "skip_mirror_btn", None)
        if _btn is not None:
            # One press per mirror: re-enabled by the next _set_busy(True).
            _btn.setEnabled(False)
        self.status_label.setText(tr("skipping_mirror"))
        self._append_log("\nSkipping the current mirror - trying the "
                         "next one in Settings > Paths...")
        request_mirror_skip()
    def _on_tab_changed(self, index: int):
        """Build tab content lazily on first visit."""
        # The command strip reports what just happened; moving to another tab
        # means the user has moved on, so it stops being the answer to
        # "what did that do?" and turns into clutter.
        self._set_env_cmd_strip("")
        self._ensure_tab_built(index)

    def _tab_placeholder(self, key: str):
        """The empty widget that holds a tab's place until it is first opened.

        B204. QTabWidget.addTab needs a widget, and that is the only reason
        _update_tabs_for_env_type used to build every visible tab: it had
        nothing else to hand over. One empty QWidget per key costs nothing
        and is enough, so the real widget can wait until someone actually
        clicks the tab.

        The key is stored as a Qt property rather than a Python attribute
        because a plain QWidget() is a C++ object and this is the way that
        is guaranteed to survive the round trip. _tab_key_at reads it back.

        The same placeholder is reused for a key every time -- the tab bar
        is rebuilt on env changes, and a fresh QWidget per rebuild would be
        a slow leak.
        """
        if not hasattr(self, "_tab_placeholders"):
            self._tab_placeholders = {}
        _w = self._tab_placeholders.get(key)
        if _w is None:
            from PySide6.QtWidgets import QWidget as _QW
            _w = _QW()
            _w.setProperty("vsTabKey", key)
            self._tab_placeholders[key] = _w
        return _w

    def _tab_key_at(self, index: int):
        """Which of _tab_defs sits at tab-bar position `index`, or None.

        B204. Tab-bar positions and _tab_defs positions are not the same
        thing once a tab can be hidden, and before this they were used
        interchangeably. Ask the widget instead of counting.
        """
        try:
            _w = self.tabs.widget(index)
        except Exception:
            return None
        if _w is None:
            return None
        for _k, _l, _wid, _tt in self._tab_defs:
            if _wid is not None and _wid is _w:
                return _k
        _p = _w.property("vsTabKey")
        return _p or None

    def show_catalog(self, text: str = "") -> None:
        """Open the Catalog tab with `text` in its search box."""
        for index in range(self.tabs.count()):
            self._ensure_tab_built(index)
            box = getattr(self, "catalog_search", None)
            if box is not None and self.tabs.widget(index).isAncestorOf(box):
                self.tabs.setCurrentIndex(index)
                box.setText(text)
                box.setFocus()
                return

    def _ensure_tab_built(self, index: int):
        """Build the tab at tab-bar position `index`, if it is a placeholder.

        B204: `index` is a position on the TAB BAR, which is what both
        callers actually have -- currentChanged hands one over, and
        _update_tabs_for_env_type reads currentIndex(). It used to be read
        as an index into _tab_defs as well, which is the same number only
        while every tab is visible. The key is resolved from the widget now,
        and the two indices are kept apart below.
        """
        key = self._tab_key_at(index)
        if key is None:
            if index < 0 or index >= len(self._tab_defs):
                return
            key = self._tab_defs[index][0]
        if self._tab_built.get(key):
            return
        _def_index = next((_i for _i, _d in enumerate(self._tab_defs)
                           if _d[0] == key), -1)
        if _def_index < 0:
            return
        creators = {
            "launcher":  self._create_launcher_tab,
            "installed": self._create_installed_tab,
            "catalog":   self._create_catalog_tab,
            "presets":   self._create_presets_tab,
            "manual":    self._create_manual_tab,
        }
        # B204: the tab bar may be showing an env-aware tooltip that is not
        # the generic one in _tab_defs. Rebuilding the tab must not quietly
        # replace it with the generic text.
        try:
            _live_tooltip = self.tabs.tabToolTip(index)
        except Exception:
            _live_tooltip = ""
        creator = creators.get(key)
        if not creator:
            return
        # B204: the Manual tab owns the output log, and an install can now
        # finish before that tab has ever been opened -- started from
        # Catalog or Presets. _append_log wrote into the stub that the loop
        # below is about to throw away, so the record of what pip just did
        # would vanish the first time the user went looking for it. Carry
        # it across.
        _carry_log = ""
        if key == "manual":
            try:
                _carry_log = self.output_log.toPlainText()
            except Exception:
                _carry_log = ""

        # Clear stub widgets so creator assigns fresh ones
        stub_attrs = {
            "installed":  ["packages_table", "pkg_count_label", "search_input",
                           "update_btn", "uninstall_btn"],
            "catalog":    ["catalog_table", "category_combo", "catalog_search",
                           "apply_btn", "changes_label"],
            "presets":    [],
            "manual":     ["manual_input", "manual_info_label", "output_log"],
        }
        for attr in stub_attrs.get(key, []):
            if hasattr(self, attr):
                try:
                    getattr(self, attr).setParent(None)
                except Exception:
                    pass
                delattr(self, attr)
        # B180: build the tab inside try/except so a creator crash does NOT
        # leave the QTabWidget in an inconsistent state (previously the old
        # placeholder was removed first, then insertTab failed → duplicate
        # tabs accumulated on every retry).
        # N70 (Bayram, 2026-08-27): time this. On two of his Windows machines the
        # GUI locks up for ~25s during startup and the faulthandler dump lands
        # here every time -- specifically on the insertTab line below, which is
        # a Qt C++ call laying out whatever `creator()` just built. A third
        # machine only feels sluggish, so the cost is real and merely amplified
        # by the slower boxes rather than being a hang. Which tab, and whether
        # the time goes into building the widget or into Qt laying it out, is
        # exactly what nobody has measured -- so measure it before optimising
        # anything.
        import time as _t70
        _t_build = _t70.perf_counter()
        try:
            widget = creator()
        except Exception as _ce:
            try:
                from src.utils.logger import get_logger
                get_logger("venvstudio.tabs").error(
                    f"[B180] Tab '{key}' creator failed: {type(_ce).__name__}: {_ce}"
                )
            except Exception:
                pass
            # Build a minimal error placeholder so the user sees something
            from PySide6.QtWidgets import QWidget as _QW, QVBoxLayout as _QV, QLabel as _QL
            widget = _QW()
            _lay = _QV(widget)
            _lay.addWidget(_QL(
                f"⚠ Could not build the {key.title()} tab.\n"
                f"Error: {type(_ce).__name__}: {_ce}\n\n"
                f"This is usually a PySide6 / Python 3.13 compatibility issue (B180).\n"
                f"Please update to Python 3.13.5+ or report this on GitHub."
            ))
        # Replace placeholder with real widget — both calls always run together.
        # B180: mark the tab as built BEFORE touching tabs.* so any signal that
        # re-enters _on_tab_changed during removeTab/insertTab/setCurrentIndex
        # short-circuits at `if self._tab_built.get(key): return`. Also block
        # tab-change signals while we mutate the QTabWidget — Qt 6.10.2 on
        # Linux/Python 3.13 fires currentChanged on setCurrentIndex even when
        # the index does not actually change, which previously caused the
        # function to recurse until RecursionError.
        _ms_build = (_t70.perf_counter() - _t_build) * 1000

        self._tab_built[key] = True
        _was_blocked = False
        _t_insert = _t70.perf_counter()
        try:
            _was_blocked = self.tabs.blockSignals(True)
            _label = self._tab_defs[_def_index][1]
            _generic_tip = self._tab_defs[_def_index][3]
            self.tabs.removeTab(index)
            self.tabs.insertTab(index, widget, _label)
            self.tabs.setTabToolTip(index, _live_tooltip or _generic_tip)
            self._tab_defs[_def_index] = (key, _label, widget, _generic_tip)
            self.tabs.setCurrentIndex(index)
        except Exception as _re:
            try:
                from src.utils.logger import get_logger
                get_logger("venvstudio.tabs").error(
                    f"[B180] Tab '{key}' replace failed: {_re}"
                )
            except Exception:
                pass
        finally:
            try:
                self.tabs.blockSignals(_was_blocked)
            except Exception:
                pass
            try:
                from src.utils.logger import get_logger as _gl70
                _gl70("venvstudio.tabs").info(
                    f"[Tabs] '{key}' built in {_ms_build:.0f} ms, "
                    f"inserted in {(_t70.perf_counter() - _t_insert) * 1000:.0f} ms")
            except Exception:
                pass

        if _carry_log:
            try:
                from PySide6.QtGui import QTextCursor as _QTC204
                self.output_log.setPlainText(_carry_log)
                self.output_log.moveCursor(_QTC204.End)
            except Exception:
                pass

        # B204: a tab built late has missed whatever would have filled it.
        #
        # While every tab was built before the packages finished loading,
        # _on_packages_loaded could write straight into them and that was
        # the end of it. Now a tab can be born after the load, and the
        # write went into the stub widget that the build just discarded --
        # so Installed would open empty on an environment whose packages
        # were listed correctly everywhere else in the window.
        #
        # The Catalog tab needs nothing here: _create_catalog_tab already
        # ends with its own _populate_catalog().
        _catch_up = {
            "installed": getattr(self, "_fill_packages_table_from_cache", None),
            "presets":   getattr(self, "_update_preset_badges", None),
            "manual":    getattr(self, "_apply_manual_env_text", None),
        }.get(key)
        if callable(_catch_up):
            try:
                _catch_up()
            except Exception as _cue:
                try:
                    from src.utils.logger import get_logger as _gl204
                    _gl204("venvstudio.tabs").warning(
                        f"[B204] catch-up for '{key}' failed: "
                        f"{type(_cue).__name__}: {_cue}")
                except Exception:
                    pass


