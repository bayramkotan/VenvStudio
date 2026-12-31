"""VenvStudio - Settings: Python Download Dialog & Workers"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QSpinBox, QCheckBox, QGroupBox,
    QFormLayout, QFileDialog, QMessageBox, QScrollArea,
    QFrame, QFontComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QInputDialog, QDialog, QDialogButtonBox,
    QProgressBar, QListWidget, QListWidgetItem, QTextEdit,
)
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QFont, QColor
from src.utils.platform_utils import find_system_pythons, get_platform, subprocess_args
from src.utils.constants import APP_NAME, APP_VERSION
from src.utils.i18n import tr
import os, subprocess, shutil
from pathlib import Path
from src.gui.off_ui import off_ui
from src.gui.icon_font import plain


class _DownloadWorker(QThread):
    """Background worker for downloading Python."""
    progress = Signal(str)
    finished = Signal(bool, str)  # success, message

    def __init__(self, version_info, parent=None):
        super().__init__(parent)
        self.version_info = version_info

    def run(self):
        try:
            from src.core.python_downloader import download_python
            result = download_python(self.version_info, progress_callback=self.progress.emit)
            self.finished.emit(True, str(result))
        except Exception as e:
            self.finished.emit(False, str(e))

class _UpdateCheckWorker(QThread):
    """Background worker for checking PyPI updates."""
    finished = Signal(dict)

    def run(self):
        try:
            from src.core.updater import check_for_update
            result = check_for_update()
            self.finished.emit(result)
        except Exception as e:
            self.finished.emit({"error": str(e), "update_available": False})

class _FetchWorker(QThread):
    """Background worker for fetching available versions."""
    progress = Signal(str)
    finished = Signal(list)

    def __init__(self, mirror: str = "astral", custom_url: str = "",
                 try_fallbacks: bool = True, parent=None):
        super().__init__(parent)
        self.mirror = mirror
        self.custom_url = custom_url
        self.try_fallbacks = try_fallbacks

    def run(self):
        try:
            from src.core.python_downloader import get_available_versions
            versions = get_available_versions(
                progress_callback=self.progress.emit,
                mirror=self.mirror,
                custom_url=self.custom_url,
                try_fallbacks=self.try_fallbacks,
            )
            self.finished.emit(versions)
        except Exception:
            self.finished.emit([])

class PythonDownloadDialog(QDialog):
    """Dialog for downloading standalone Python builds."""

    def _c(self) -> dict:
        """Return current theme color palette."""
        from src.gui.styles import get_colors
        p = self.parent()
        if p and hasattr(p, "config"):
            return get_colors(p.config.get("theme", "dark"))
        return get_colors("dark")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⬇️ " + tr("download_python"))
        self.setMinimumSize(550, 420)
        self._versions = []
        self._setup_ui()
        self._fetch_versions()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Header
        header = QLabel(
            tr("download_standalone_python_builds_for_local")
        )
        header.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        header.setWordWrap(True)
        layout.addWidget(header)

        # ── Mirror selector ─────────────────────────────────────────
        mirror_row = QHBoxLayout()
        mirror_label = QLabel("🌐 " + tr("source_2"))
        mirror_label.setStyleSheet(f"color: {self._c()['fg']}; font-size: {self._c()['fs_base']}px;")
        mirror_row.addWidget(mirror_label)

        self.mirror_combo = QComboBox()
        self.mirror_combo.setStyleSheet(f"font-size: {self._c()['fs_base']}px;")
        from src.core.python_downloader import get_all_mirror_infos
        self._mirror_infos = get_all_mirror_infos()
        for info in self._mirror_infos:
            self.mirror_combo.addItem(info["name"], userData=info["id"])
            idx = self.mirror_combo.count() - 1
            self.mirror_combo.setItemData(idx, info["description"], Qt.ToolTipRole)

        # Preselect saved preference
        try:
            from src.core.config_manager import ConfigManager
            saved = ConfigManager().get("python_download_mirror", "astral")
            for i in range(self.mirror_combo.count()):
                if self.mirror_combo.itemData(i) == saved:
                    self.mirror_combo.setCurrentIndex(i)
                    break
        except Exception:
            pass

        self.mirror_combo.currentIndexChanged.connect(self._on_mirror_changed)
        mirror_row.addWidget(self.mirror_combo, 1)

        self.refetch_btn = QPushButton("🔄")
        self.refetch_btn.setToolTip(tr("re_fetch_versions_from_selected_source"))
        self.refetch_btn.setFixedWidth(36)
        self.refetch_btn.clicked.connect(self._fetch_versions)
        mirror_row.addWidget(self.refetch_btn)
        layout.addLayout(mirror_row)

        # ── Custom URL input (shown only when Custom is selected) ────
        self.custom_url_row = QWidget()
        custom_layout = QHBoxLayout(self.custom_url_row)
        custom_layout.setContentsMargins(0, 0, 0, 0)
        cu_label = QLabel("🔗 " + tr("url"))
        cu_label.setStyleSheet(f"color: {self._c()['fg']}; font-size: {self._c()['fs_base']}px;")
        custom_layout.addWidget(cu_label)
        self.custom_url_input = QLineEdit()
        self.custom_url_input.setPlaceholderText(
            "https://example.com/cpython-3.13.12-x86_64-linux.tar.gz"
        )
        self.custom_url_input.setStyleSheet(f"font-size: {self._c()['fs_base']}px;")
        # Load saved custom URL
        try:
            from src.core.config_manager import ConfigManager
            saved_url = ConfigManager().get("python_download_custom_url", "")
            if saved_url:
                self.custom_url_input.setText(saved_url)
        except Exception:
            pass
        self.custom_url_input.editingFinished.connect(self._on_custom_url_changed)
        custom_layout.addWidget(self.custom_url_input, 1)
        self.custom_url_row.setVisible(False)
        layout.addWidget(self.custom_url_row)

        # Mirror description line
        self.mirror_desc = QLabel("")
        self.mirror_desc.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; "
            f"padding: 2px 4px 4px 4px; font-style: italic;"
        )
        self.mirror_desc.setWordWrap(True)
        layout.addWidget(self.mirror_desc)
        self._update_mirror_desc()

        # Version list
        self.version_list = QListWidget()
        self.version_list.setStyleSheet(
            f"QListWidget {{ font-size: {self._c()['fs_base']}px; }}"
            f"QListWidget::item {{ padding: 6px; }}"
            f"QListWidget::item:selected {{ background-color: {self._c()['accent']}; color: {self._c()['accent_fg']}; }}"
        )
        layout.addWidget(self.version_list)

        # Progress
        self.progress_label = QLabel(tr("fetching_available_versions"))
        self.progress_label.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.progress_bar.setFixedHeight(6)
        layout.addWidget(self.progress_bar)

        # Install locations
        import os as _os
        from src.core.python_downloader import get_pythons_dir
        user_dir = get_pythons_dir()
        if _os.name == "nt":
            system_dir = _os.path.join(_os.environ.get("PROGRAMFILES", r"C:\Program Files"), "Python")
        else:
            system_dir = "/usr/local/bin"
        loc_label = QLabel(
            "🖥️ " + tr("system_location_user_location").format(system_dir=system_dir, user_dir=user_dir)
        )
        loc_label.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        loc_label.setWordWrap(True)
        layout.addWidget(loc_label)

        # Buttons
        btn_layout = QHBoxLayout()

        self.download_btn = QPushButton(plain("👤 " + tr("user_install")))
        self.download_btn.setObjectName("primary")
        self.download_btn.setToolTip(tr("install_to_venvstudio_pythons_folder_no"))
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(lambda: self._start_download("user"))
        btn_layout.addWidget(self.download_btn)

        self.system_download_btn = QPushButton("🖥️ " + tr("system_install"))
        self.system_download_btn.setToolTip(tr("install_to_program_files_admin_required"))
        self.system_download_btn.setEnabled(False)
        self.system_download_btn.clicked.connect(lambda: self._start_download("system"))
        btn_layout.addWidget(self.system_download_btn)

        self.remove_btn = QPushButton("🗑️ " + tr("remove_2"))
        self.remove_btn.setObjectName("danger")
        self.remove_btn.setEnabled(False)
        self.remove_btn.clicked.connect(self._remove_selected)
        btn_layout.addWidget(self.remove_btn)

        btn_layout.addStretch()

        close_btn = QPushButton(tr("close"))
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)

        self.version_list.currentRowChanged.connect(self._on_selection_changed)

    def _get_current_mirror(self) -> str:
        """Return the currently selected mirror id."""
        data = self.mirror_combo.currentData()
        return data if data else "astral"

    def _get_current_custom_url(self) -> str:
        return self.custom_url_input.text().strip()

    def _update_mirror_desc(self):
        idx = self.mirror_combo.currentIndex()
        if idx >= 0 and idx < len(self._mirror_infos):
            self.mirror_desc.setText(self._mirror_infos[idx]["description"])

    def _on_mirror_changed(self, idx):
        """User picked a different mirror."""
        mirror = self._get_current_mirror()
        self.custom_url_row.setVisible(mirror == "custom")
        self._update_mirror_desc()

        # Persist preference
        try:
            from src.core.config_manager import ConfigManager
            ConfigManager().set("python_download_mirror", mirror)
        except Exception:
            pass

        # Re-fetch unless custom (without URL yet)
        if mirror == "custom" and not self._get_current_custom_url():
            self.progress_label.setText(tr("enter_a_url_above_then_press"))
            self.version_list.clear()
            return

        self._fetch_versions()

    def _on_custom_url_changed(self):
        """Save custom URL and re-fetch."""
        url = self._get_current_custom_url()
        try:
            from src.core.config_manager import ConfigManager
            ConfigManager().set("python_download_custom_url", url)
        except Exception:
            pass
        if self._get_current_mirror() == "custom" and url:
            self._fetch_versions()

    def _fetch_versions(self):
        """Fetch available versions in background using the selected mirror."""
        mirror = self._get_current_mirror()
        custom_url = self._get_current_custom_url() if mirror == "custom" else ""

        # Reset UI
        self.progress_bar.setRange(0, 0)
        self.progress_label.setText(tr("fetching_versions_from").format(mirror=mirror))
        self.version_list.clear()

        # For custom, no fallbacks (the user picked that URL deliberately)
        try_fallbacks = (mirror != "custom")
        self._fetch_worker = _FetchWorker(
            mirror=mirror, custom_url=custom_url, try_fallbacks=try_fallbacks, parent=self,
        )
        self._fetch_worker.progress.connect(self._on_progress)
        self._fetch_worker.finished.connect(self._on_versions_fetched)
        self._fetch_worker.start()

    def _on_versions_fetched(self, versions):
        self._versions = versions
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)

        if not versions:
            self.progress_label.setText("❌ " + tr("could_not_fetch_versions_check_your"))
            return

        # Also get installed versions
        from src.core.python_downloader import get_installed_pythons
        installed = {py["version"] for py in get_installed_pythons()}

        self.version_list.clear()
        for v in versions:
            size_mb = v.get("size", 0) / (1024 * 1024)
            is_installed = v["version"] in installed

            if is_installed:
                text = f"✅ Python {v['version']}  —  {size_mb:.0f} MB  (installed)"
            else:
                text = f"🐍 Python {v['version']}  —  {size_mb:.0f} MB"

            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, v)
            if is_installed:
                item.setForeground(QColor(self._c()['success']))
            self.version_list.addItem(item)

        self.progress_label.setText(tr("found_available_versions").format(len=len(versions)))
        self.download_btn.setEnabled(True)
        self.system_download_btn.setEnabled(True)

    def _on_selection_changed(self, row):
        if row < 0:
            self.download_btn.setEnabled(False)
            self.system_download_btn.setEnabled(False)
            self.remove_btn.setEnabled(False)
            return
        item = self.version_list.item(row)
        v = item.data(Qt.UserRole)
        from src.core.python_downloader import get_installed_pythons
        installed = {py["version"] for py in get_installed_pythons()}
        is_installed = v["version"] in installed
        self.download_btn.setEnabled(not is_installed)
        self.system_download_btn.setEnabled(not is_installed)
        self.remove_btn.setEnabled(is_installed)

    def _on_progress(self, text):
        self.progress_label.setText(text)
        # Parse percentage if available
        if "%" in text:
            try:
                pct_str = text.split("(")[-1].split("%")[0]
                pct = int(float(pct_str))
                self.progress_bar.setRange(0, 100)
                self.progress_bar.setValue(pct)
            except (ValueError, IndexError):
                pass

    def _start_download(self, mode="user"):
        row = self.version_list.currentRow()
        if row < 0:
            return

        item = self.version_list.item(row)
        version_info = item.data(Qt.UserRole).copy()
        version_info["_install_mode"] = mode

        if mode == "system":
            from src.utils.platform_utils import get_platform
            version = version_info["version"]
            plat = get_platform()

            if plat == "windows":
                ver_short = version.replace(".", "")[:3]
                target_dir = f"C:\\Program Files\\Python{ver_short}"
            elif plat == "macos":
                target_dir = f"/usr/local/python/{version}"
            else:  # linux
                target_dir = f"/opt/python/{version}"

            confirm = QMessageBox.question(
                self, "🖥️ " + tr("system_install"),
                tr("install_python_to_this_requires_permission").format(version=version, target_dir=target_dir, p2='admin' if plat == 'windows' else 'sudo'),
                QMessageBox.Yes | QMessageBox.No
            )
            if confirm != QMessageBox.Yes:
                return

        self.download_btn.setEnabled(False)
        self.system_download_btn.setEnabled(False)
        self.progress_bar.setRange(0, 0)

        self._dl_worker = _DownloadWorker(version_info, parent=self)
        self._dl_worker.progress.connect(self._on_progress)
        self._dl_worker.finished.connect(
            lambda ok, msg: self._on_download_finished(ok, msg, mode)
        )
        self._dl_worker.start()

    def _on_download_finished(self, success, message, mode="user"):
        self.progress_bar.setRange(0, 100)
        if success:
            if mode == "system":
                # Move from user dir to Program Files via admin
                self._move_to_system(message)
            else:
                self.progress_bar.setValue(100)
                self.progress_label.setText("✅ " + tr("download_complete"))
                QMessageBox.information(self, "✅ " + tr("success"), tr("python_installed_to").format(message=message))
                self._fetch_versions()
        else:
            self.progress_bar.setValue(0)
            self.progress_label.setText("❌ " + tr("download_failed"))
            QMessageBox.critical(self, tr("error"), tr("download_failed_2").format(message=message))
            self.download_btn.setEnabled(True)
            self.system_download_btn.setEnabled(True)

    def _move_to_system(self, source_dir):
        """Move downloaded Python to system directory (admin/sudo required)."""
        import subprocess, tempfile, os, shutil
        from src.utils.platform_utils import get_platform, subprocess_args
        from pathlib import Path

        source = Path(source_dir)
        plat = get_platform()

        # Find python executable to detect version
        from src.core.python_downloader import get_python_exe
        exe = get_python_exe(source)
        if not exe:
            QMessageBox.critical(self, tr("error"), tr("could_not_find_python_executable_in_2"))
            return

        try:
            result = off_ui(subprocess.run,
                [str(exe), "--version"],
                capture_output=True, timeout=10,
                **subprocess_args(text=True)
            )
            ver = (result.stdout.strip() or result.stderr.strip()).replace("Python ", "")
        except Exception:
            ver = source.name.replace("cpython-", "")

        # The extracted content has a 'python' subfolder
        python_subdir = source / "python"
        actual_source = str(python_subdir) if python_subdir.exists() else str(source)

        # Determine target based on platform
        if plat == "windows":
            ver_short = ver.replace(".", "")[:3]
            target = Path(f"C:\\Program Files\\Python{ver_short}")
        elif plat == "macos":
            target = Path(f"/usr/local/python/{ver}")
        else:  # linux
            target = Path(f"/opt/python/{ver}")

        self.progress_label.setText(tr("installing_to").format(target=target))

        # B255 (the open half of F222). N82 gave the download and the removal
        # a banner; moving a downloaded Python into a system directory stayed
        # silent, and it is the step that asks for the admin password -- the
        # one moment the user most deserves to be told what is about to run
        # as root. There is no single command here either: a script is
        # written and elevated. So the equivalent is spelled out as the
        # commands that would do the same by hand, which is what N82 settled
        # on for the same reason.
        try:
            from src.utils.logger import banner_command
            if plat == "windows":
                _equiv = (f'Move-Item "{actual_source}" "{target}"'
                          f'   # elevated')
            else:
                _ver_short = ".".join(str(ver).split(".")[:2])
                _equiv = (f'sudo mkdir -p "{target.parent}" && '
                          f'sudo mv "{actual_source}" "{target}" && '
                          f'sudo ln -sf "{target}/bin/python3" '
                          f'/usr/local/bin/python{_ver_short}')
            banner_command(_equiv, context=f"Install Python {ver} system-wide")
        except Exception:
            pass

        try:
            if plat == "windows":
                self._system_install_windows(actual_source, target, ver, source)
            else:
                self._system_install_unix(actual_source, target, ver, source, plat)
        except Exception as e:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self.progress_label.setText("❌ " + tr("system_install_failed"))
            QMessageBox.critical(self, tr("error"), tr("system_install_failed_2").format(e=e))

    def _system_install_windows(self, actual_source, target, ver, source):
        """Windows system install via PowerShell admin elevation."""
        import subprocess, tempfile, os, shutil
        from src.utils.platform_utils import (
            powershell_quote as _q, subprocess_args, write_powershell_script)

        result_file = os.path.join(tempfile.gettempdir(), "_venvstudio_install_result.txt")
        ps_script = f'''
try {{
    if (Test-Path '{_q(target)}') {{ Remove-Item -Recurse -Force '{_q(target)}' }}
    Copy-Item -Recurse '{_q(actual_source)}' '{_q(target)}'
    'OK' | Out-File -FilePath '{_q(result_file)}' -Encoding utf8
}} catch {{
    $_.Exception.Message | Out-File -FilePath '{_q(result_file)}' -Encoding utf8
}}
'''
        ps_file = os.path.join(tempfile.gettempdir(), "_venvstudio_install_py.ps1")
        write_powershell_script(ps_file, ps_script)

        if os.path.exists(result_file):
            os.unlink(result_file)

        try:
            off_ui(subprocess.run,
                [
                    "powershell", "-NoProfile", "-Command",
                    f"Start-Process -FilePath 'powershell.exe' "
                    f"-ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','\"{ps_file}\"' "
                    f"-Verb RunAs -Wait"
                ],
                capture_output=True, timeout=300,
                **subprocess_args(text=True)
            )

            import time
            time.sleep(1)

            if os.path.exists(result_file):
                # PowerShell's Out-File -Encoding utf8 prepends a BOM (\ufeff)
                # on Windows, which a plain utf-8 read keeps in the string and
                # makes the "OK" check fail even when the install succeeded.
                # Using utf-8-sig auto-strips it.
                with open(result_file, 'r', encoding='utf-8-sig') as f:
                    result_text = f.read().strip()
                if result_text.startswith("OK"):
                    shutil.rmtree(str(source), ignore_errors=True)
                    self._show_system_install_success(ver, target)
                    return
                else:
                    raise RuntimeError(result_text)

            raise RuntimeError("Admin operation may have been cancelled.")
        finally:
            for fp in [ps_file, result_file]:
                try:
                    os.unlink(fp)
                except Exception:
                    pass

    def _system_install_unix(self, actual_source, target, ver, source, plat):
        """Linux/macOS system install via sudo."""
        import subprocess, shutil

        # Build shell script
        script = f'''#!/bin/bash
set -e
if [ -d "{target}" ]; then
    rm -rf "{target}"
fi
mkdir -p "{target}"
cp -a "{actual_source}/." "{target}/"

# Create symlinks in /usr/local/bin
PYTHON_EXE=""
if [ -f "{target}/bin/python3" ]; then
    PYTHON_EXE="{target}/bin/python3"
elif [ -f "{target}/bin/python" ]; then
    PYTHON_EXE="{target}/bin/python"
fi

if [ -n "$PYTHON_EXE" ]; then
    VER_SHORT=$(echo "{ver}" | cut -d. -f1,2)
    ln -sf "$PYTHON_EXE" "/usr/local/bin/python$VER_SHORT" 2>/dev/null || true
fi

echo "OK"
'''
        import tempfile, os
        # B285: in a directory only this user can enter. The script is run as
        # root, and a fixed name in the shared /tmp let any other account on
        # the machine create it first or swap it before the password prompt
        # was answered.
        script_dir = tempfile.mkdtemp(prefix="venvstudio_")
        script_file = os.path.join(script_dir, "install_py.sh")
        with open(script_file, 'w', encoding='utf-8', newline='\n') as f:
            f.write(script)
        os.chmod(script_file, 0o755)

        try:
            # Try pkexec first (graphical sudo), fallback to sudo in terminal
            sudo_cmds = [
                ["pkexec", "bash", script_file],
                ["sudo", "bash", script_file],
            ]

            success = False
            for cmd in sudo_cmds:
                try:
                    result = off_ui(subprocess.run,
                        cmd, capture_output=True, timeout=120
                    , **subprocess_args(text=True))
                    if result.returncode == 0 and "OK" in result.stdout:
                        success = True
                        break
                except FileNotFoundError:
                    continue

            if success:
                shutil.rmtree(str(source), ignore_errors=True)
                symlink_note = ""
                if plat == "linux":
                    ver_short = ".".join(ver.split(".")[:2])
                    symlink_note = f"\n\nSymlink created: /usr/local/bin/python{ver_short}"
                self._show_system_install_success(ver, target, symlink_note)
            else:
                raise RuntimeError(
                    "sudo/pkexec failed. You can manually install with:\n"
                    f"  sudo cp -a {actual_source} {target}"
                )
        finally:
            try:
                shutil.rmtree(script_dir, ignore_errors=True)
            except Exception:
                pass

    def _show_system_install_success(self, ver, target, extra_note=""):
        """Show success message after system install."""
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.progress_label.setText("✅ " + tr("system_install_complete"))
        QMessageBox.information(
            self, "✅ " + tr("success"),
            tr("python_installed_to_you_may_want").format(ver=ver, target=target, extra_note=extra_note)
        )
        self._fetch_versions()

    def _remove_selected(self):
        row = self.version_list.currentRow()
        if row < 0:
            return

        item = self.version_list.item(row)
        version_info = item.data(Qt.UserRole)
        version = version_info["version"]

        confirm = QMessageBox.question(
            self, tr("remove_python"),
            tr("remove_python_this_will_delete_the").format(version=version),
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        from src.core.python_downloader import get_installed_pythons, remove_python
        for py in get_installed_pythons():
            if py["version"] == version:
                remove_python(py["path"])
                break

        self._fetch_versions()

        # B90 (2026-09-08): everything below this line used to be a pasted
        # copy of _setup_ui's tail -- a "Launch Settings" group box, the
        # Jupyter Working Dir row, scroll.setWidget(container), a fresh
        # main_layout, the save and reset buttons and a separator -- sitting
        # INSIDE a method that removes a downloaded Python.
        #
        # It never ran. pyflakes reported six undefined names in it (layout,
        # scroll, container, NoScrollComboBox), so reaching it would have
        # raised NameError. _setup_ui has its own complete tail, so nothing
        # was cut from anywhere: this is a leftover duplicate.
        #
        # It was not harmless. B75's fix -- restoring the Jupyter working
        # directory checkbox from config -- was written HERE first, and
        # changed nothing at all, because the live copy is in
        # settings_toolchain.py::_setup_cliops_section. Dead code that looks
        # live costs a session.

