"""VenvStudio - Settings: CatalogMixin"""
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


class CatalogMixin:
    """Mixin for SettingsPage."""
    def _set_vscode_interpreter(self):
        """Set VS Code python interpreter path for the selected env."""
        env_path = self.vscode_env_combo.currentData()
        if not env_path:
            QMessageBox.warning(self, tr("warning"), tr("please_select_an_environment_first"))
            return

        from src.utils.platform_utils import get_python_executable
        python_exe = get_python_executable(Path(env_path))

        import os
        norm_path = os.path.normpath(str(python_exe))

        # Try to write .vscode/settings.json in current working directory
        vscode_dir = Path.cwd() / ".vscode"
        vscode_dir.mkdir(exist_ok=True)
        settings_file = vscode_dir / "settings.json"

        import json
        settings = {}
        if settings_file.exists():
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    settings = json.load(f)
            except Exception:
                settings = {}

        settings["python.defaultInterpreterPath"] = norm_path

        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)

            QMessageBox.information(
                self, tr("success"),
                tr("vs_code_interpreter_set_to_settings").format(norm_path=norm_path, settings_file=settings_file)
            )
        except Exception as e:
            QMessageBox.critical(self, tr("error"), tr("failed_to_write_vs_code_settings").format(e=e))

    def _get_all_categories(self):
        """Get built-in + custom category names."""
        from src.utils.constants import PACKAGE_CATALOG
        cats = list(PACKAGE_CATALOG.keys())
        custom_cats = self.config.get("custom_categories", [])
        for c in custom_cats:
            name = c.get("name", "")
            if name:
                icon = c.get("icon", "⭐")
                full = f"{icon} {name}"
                if full not in cats:
                    cats.append(full)
        # Always include ⭐ Custom as fallback
        if "⭐ Custom" not in cats:
            cats.append("⭐ Custom")
        return cats

    def _toggle_builtin_presets(self, visible: bool):
        self.builtin_presets_table.setVisible(visible)

    def _load_custom_presets(self):
        """Load custom presets from config into table."""
        presets = self.config.get("custom_presets", {})
        self.custom_presets_table.setRowCount(0)
        for name, pkgs in presets.items():
            row = self.custom_presets_table.rowCount()
            self.custom_presets_table.insertRow(row)
            self.custom_presets_table.setItem(row, 0, QTableWidgetItem(name))
            self.custom_presets_table.setItem(row, 1, QTableWidgetItem(", ".join(pkgs)))

    def _save_custom_presets(self):
        """Save custom presets from table to config."""
        presets = {}
        for row in range(self.custom_presets_table.rowCount()):
            name_item = self.custom_presets_table.item(row, 0)
            pkgs_item = self.custom_presets_table.item(row, 1)
            if name_item and pkgs_item:
                name = name_item.text().strip()
                pkgs = [p.strip() for p in pkgs_item.text().split(",") if p.strip()]
                if name and pkgs:
                    presets[name] = pkgs
        self.config.set("custom_presets", presets)

    def _add_custom_preset(self):
        """Add a new custom preset."""
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QTextEdit
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("add_custom_preset"))
        dialog.setMinimumWidth(480)
        layout = QFormLayout(dialog)

        name_edit = QLineEdit()
        name_edit.setPlaceholderText(tr("e_g_my_stack"))
        pkgs_edit = QLineEdit()
        pkgs_edit.setPlaceholderText(tr("e_g_numpy_pandas_matplotlib_scikit"))

        hint = QLabel(tr("separate_package_names_with_commas"))
        hint.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        layout.addRow(tr("preset_name") + ":", name_edit)
        layout.addRow(tr("packages") + ":", pkgs_edit)
        layout.addRow(hint)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dialog.accept)
        btns.rejected.connect(dialog.reject)
        layout.addRow(btns)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            pkgs_raw = pkgs_edit.text().strip()
            if name and pkgs_raw:
                pkgs = [p.strip() for p in pkgs_raw.split(",") if p.strip()]
                row = self.custom_presets_table.rowCount()
                self.custom_presets_table.insertRow(row)
                self.custom_presets_table.setItem(row, 0, QTableWidgetItem(name))
                self.custom_presets_table.setItem(row, 1, QTableWidgetItem(", ".join(pkgs)))

    def _edit_custom_preset(self):
        """Edit selected custom preset."""
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit
        row = self.custom_presets_table.currentRow()
        if row < 0:
            QMessageBox.information(self, tr("edit"), tr("please_select_a_preset_to_edit"))
            return
        old_name = self.custom_presets_table.item(row, 0).text()
        old_pkgs = self.custom_presets_table.item(row, 1).text()

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("edit_custom_preset"))
        dialog.setMinimumWidth(480)
        layout = QFormLayout(dialog)

        name_edit = QLineEdit(old_name)
        pkgs_edit = QLineEdit(old_pkgs)
        hint = QLabel(tr("separate_package_names_with_commas"))
        hint.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        layout.addRow(tr("preset_name") + ":", name_edit)
        layout.addRow(tr("packages") + ":", pkgs_edit)
        layout.addRow(hint)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dialog.accept)
        btns.rejected.connect(dialog.reject)
        layout.addRow(btns)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            pkgs_raw = pkgs_edit.text().strip()
            if name and pkgs_raw:
                self.custom_presets_table.setItem(row, 0, QTableWidgetItem(name))
                self.custom_presets_table.setItem(row, 1, QTableWidgetItem(pkgs_raw))

    def _remove_custom_preset(self):
        """Remove selected custom preset."""
        row = self.custom_presets_table.currentRow()
        if row < 0:
            QMessageBox.information(self, tr("remove_2"), tr("please_select_a_preset_to_remove"))
            return
        name = self.custom_presets_table.item(row, 0).text()
        reply = QMessageBox.question(self, tr("remove_preset"),
            tr("remove_preset_2").format(name=name), QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.custom_presets_table.removeRow(row)

    def _load_custom_categories(self):
        """Load custom categories from config."""
        custom_cats = self.config.get("custom_categories", [])
        self.custom_categories_list.setRowCount(len(custom_cats))
        for i, c in enumerate(custom_cats):
            self.custom_categories_list.setItem(i, 0, QTableWidgetItem(c.get("icon", "⭐")))
            self.custom_categories_list.setItem(i, 1, QTableWidgetItem(c.get("name", "")))

    def _save_custom_categories(self):
        """Save custom categories to config."""
        self.custom_categories_list.setCurrentItem(None)
        cats = []
        for row in range(self.custom_categories_list.rowCount()):
            icon_item = self.custom_categories_list.item(row, 0)
            name_item = self.custom_categories_list.item(row, 1)
            icon = icon_item.text().strip() if icon_item else "⭐"
            name = name_item.text().strip() if name_item else ""
            if name:
                cats.append({"icon": icon or "⭐", "name": name})
        self.config.set("custom_categories", cats)

    def _add_custom_category(self):
        """Add a new custom category."""
        row = self.custom_categories_list.rowCount()
        self.custom_categories_list.insertRow(row)
        self.custom_categories_list.setItem(row, 0, QTableWidgetItem("⭐"))
        self.custom_categories_list.setItem(row, 1, QTableWidgetItem(""))
        self.custom_categories_list.editItem(self.custom_categories_list.item(row, 1))

    def _remove_custom_category(self):
        """Remove selected custom category."""
        row = self.custom_categories_list.currentRow()
        if row >= 0:
            self.custom_categories_list.removeRow(row)
            self._save_custom_categories()
        else:
            QMessageBox.information(self, tr("info"), tr("select_a_category_to_remove"))

    def _make_category_combo(self, current_value="⭐ Custom"):
        """Create a category dropdown for catalog table."""
        combo = QComboBox()
        combo.setStyleSheet(
            f"background-color: {self._c()['input_bg']}; color: {self._c()['fg']}; border: 1px solid {self._c()['border']}; "
            f"padding: 3px; font-size: {self._c()['fs_small']}px;"
        )
        categories = self._get_all_categories()
        for cat in categories:
            combo.addItem(cat)
        # Set current
        idx = combo.findText(current_value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.addItem(current_value)
            combo.setCurrentIndex(combo.count() - 1)
        return combo

    def _load_custom_catalog(self):
        """Load custom catalog packages from config into the table."""
        custom_pkgs = self.config.get("custom_catalog", [])

        self.custom_catalog_table.setRowCount(len(custom_pkgs))
        for i, pkg in enumerate(custom_pkgs):
            self.custom_catalog_table.setItem(i, 0, QTableWidgetItem(pkg.get("name", "")))
            self.custom_catalog_table.setItem(i, 1, QTableWidgetItem(pkg.get("desc", "")))
            # Category as dropdown
            cat_combo = self._make_category_combo(pkg.get("category", "⭐ Custom"))
            self.custom_catalog_table.setCellWidget(i, 2, cat_combo)

    def _add_custom_catalog_pkg(self):
        """Add a new custom catalog package row."""
        row = self.custom_catalog_table.rowCount()
        self.custom_catalog_table.insertRow(row)
        self.custom_catalog_table.setItem(row, 0, QTableWidgetItem(""))
        self.custom_catalog_table.setItem(row, 1, QTableWidgetItem(""))
        cat_combo = self._make_category_combo("⭐ Custom")
        self.custom_catalog_table.setCellWidget(row, 2, cat_combo)
        self.custom_catalog_table.editItem(self.custom_catalog_table.item(row, 0))

    def _remove_custom_catalog_pkg(self):
        """Remove selected custom catalog package."""
        rows = self.custom_catalog_table.selectionModel().selectedRows()
        if rows:
            for r in sorted([r.row() for r in rows], reverse=True):
                self.custom_catalog_table.removeRow(r)
        else:
            row = self.custom_catalog_table.currentRow()
            if row >= 0:
                self.custom_catalog_table.removeRow(row)
            else:
                QMessageBox.information(self, tr("info"), tr("select_a_row_to_remove"))
                return
        self._save_custom_catalog()

    def _save_custom_catalog(self):
        """Save custom catalog table to config."""
        self.custom_catalog_table.setCurrentItem(None)

        pkgs = []
        for row in range(self.custom_catalog_table.rowCount()):
            name_item = self.custom_catalog_table.item(row, 0)
            desc_item = self.custom_catalog_table.item(row, 1)
            cat_widget = self.custom_catalog_table.cellWidget(row, 2)
            name = name_item.text().strip() if name_item else ""
            desc = desc_item.text().strip() if desc_item else ""
            if isinstance(cat_widget, QComboBox):
                cat = cat_widget.currentText()
            else:
                cat_item = self.custom_catalog_table.item(row, 2)
                cat = cat_item.text().strip() if cat_item else "⭐ Custom"
            if name or desc:
                pkgs.append({
                    "name": name,
                    "desc": desc,
                    "category": cat if cat else "⭐ Custom",
                })

        self.config.set("custom_catalog", pkgs)
        verify = self.config.get("custom_catalog", [])
        print(f"[DEBUG] Verify after save: {verify}")

    def _open_log_folder(self):
        """Open the log directory in file manager."""
        import os
        import subprocess
        from pathlib import Path
        # Try to get log dir from logger module, fall back to known path
        try:
            from src.utils.logger import get_log_dir
            log_dir = get_log_dir()
        except ImportError:
            import os
            log_dir = Path(os.environ.get("APPDATA", "~")) / "VenvStudio" / "logs"
            log_dir = log_dir.expanduser()
        log_dir.mkdir(parents=True, exist_ok=True)
        if get_platform() == "windows":
            os.startfile(str(log_dir))
        elif get_platform() == "macos":
            subprocess.Popen(["open", str(log_dir)], **subprocess_args())
        else:
            subprocess.Popen(["xdg-open", str(log_dir)], **subprocess_args())

    def _open_config_folder(self):
        """Open the config directory in file manager."""
        import os
        import subprocess
        config_dir = self.config.config_file_path.parent
        if get_platform() == "windows":
            os.startfile(str(config_dir))
        elif get_platform() == "macos":
            subprocess.Popen(["open", str(config_dir)], **subprocess_args())
        else:
            subprocess.Popen(["xdg-open", str(config_dir)], **subprocess_args())

    def _add_python_to_path(self):
        """Add a Python installation to system PATH automatically."""
        import subprocess

        platform = get_platform()

        # Collect all known Python paths from table
        python_paths = []
        for row in range(self.python_table.rowCount()):
            path_item = self.python_table.item(row, 1)
            ver_item = self.python_table.item(row, 0)
            if path_item and ver_item:
                exe_path = path_item.text()
                python_paths.append({
                    "version": ver_item.text(),
                    "exe": exe_path,
                    "folder": os.path.dirname(exe_path),
                })

        if not python_paths:
            QMessageBox.warning(self, tr("warning"), tr("no_python_installations_found_run_scan"))
            return

        # Let user choose which one
        items = [f"Python {p['version']}  —  {p['folder']}" for p in python_paths]
        item, ok = QInputDialog.getItem(
            self, "Add Python to PATH",
            "Select which Python to add to PATH:",
            items, 0, False,
        )
        if not ok or not item:
            return

        selected = python_paths[items.index(item)]
        folder = selected['folder']
        version = selected['version']

        if platform == "windows":
            scripts = os.path.join(folder, "Scripts")
            reply = QMessageBox.question(
                self, tr("confirm"),
                tr("add_to_user_path_a_terminal").format(folder=folder, scripts=scripts),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

            ps_cmd = (
                f'$userPath = [Environment]::GetEnvironmentVariable("Path", "User"); '
                f'$newPaths = @("{folder}", "{scripts}"); '
                f'foreach ($p in $newPaths) {{ '
                f'  if ($userPath -notlike "*$p*") {{ '
                f'    $userPath = "$userPath;$p" '
                f'  }} '
                f'}}; '
                f'[Environment]::SetEnvironmentVariable("Path", $userPath, "User")'
            )
            try:
                result = off_ui(subprocess.run,
                    ["powershell", "-Command", ps_cmd],
                    **subprocess_args(capture_output=True, text=True, timeout=15)
                )
                if result.returncode == 0:
                    QMessageBox.information(
                        self, "✅ " + tr("success"),
                        tr("python_added_to_user_path_restart").format(version=version, folder=folder, scripts=scripts)
                    )
                else:
                    QMessageBox.critical(self, tr("error"), tr("failed_to_update_path").format(stderr=result.stderr))
            except Exception as e:
                QMessageBox.critical(self, tr("error"), tr("failed_to_run_powershell").format(e=e))

        else:
            # Linux / macOS — write export line to shell config files
            export_line = f'export PATH="{folder}:$PATH"'

            # Detect shell config files
            home = Path.home()
            candidates = [home / ".bashrc", home / ".bash_profile", home / ".zshrc", home / ".profile"]
            existing = [str(p) for p in candidates if p.exists()]

            if not existing:
                existing = [str(home / ".bashrc")]  # fallback: create .bashrc

            # Let user pick which file
            file_choice, ok = QInputDialog.getItem(
                self, "Select Shell Config",
                f"Add  {export_line}  to which file?",
                existing, 0, False,
            )
            if not ok or not file_choice:
                return

            reply = QMessageBox.question(
                self, tr("confirm"),
                tr("append_to_run_source_or_restart").format(file_choice=file_choice, export_line=export_line, p2=file_choice),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

            try:
                config_file = Path(file_choice)
                existing_text = config_file.read_text(encoding="utf-8") if config_file.exists() else ""

                # Check if already present
                if folder in existing_text:
                    QMessageBox.information(
                        self, tr("already_in_path"),
                        tr("is_already_in_no_changes_made").format(folder=folder, file_choice=file_choice)
                    )
                    return

                with open(config_file, "a", encoding="utf-8") as f:
                    f.write(f"\n# Added by VenvStudio\n{export_line}\n")

                QMessageBox.information(
                    self, "✅ " + tr("success"),
                    tr("added_to_run_the_following_to").format(file_choice=file_choice, export_line=export_line, p2=file_choice)
                )
            except PermissionError:
                # Try pkexec as fallback
                import tempfile
                script = f'#!/bin/bash\necho "\n# Added by VenvStudio\n{export_line}" >> "{file_choice}"\n'
                with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as tmp:
                    tmp.write(script)
                    tmp_path = tmp.name
                os.chmod(tmp_path, 0o755)
                try:
                    result = off_ui(subprocess.run, ["pkexec", "bash", tmp_path], timeout=30, **subprocess_args())
                    if result.returncode == 0:
                        QMessageBox.information(self, "✅ " + tr("success"), tr("added_to_admin_run_source").format(file_choice=file_choice, p1=file_choice))
                    else:
                        QMessageBox.critical(self, tr("error"), tr("pkexec_failed_try_manually").format(export_line=export_line, file_choice=file_choice))
                finally:
                    try:
                        os.unlink(tmp_path)
                    except Exception:
                        pass
            except Exception as e:
                QMessageBox.critical(self, tr("error"), tr("failed_to_write_to").format(file_choice=file_choice, e=e))

    def _toggle_vs_cli(self):
        """Copy vs.bat/vs.py to venv base dir and add that dir to User PATH."""
        import shutil, subprocess

        venv_dir = str(self.config.get_venv_base_dir())
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        project_root = os.path.dirname(project_root)  # up to VenvStudio root

        vs_py_src = os.path.join(project_root, "vs.py")
        vs_bat_src = os.path.join(project_root, "vs.bat")

        if not os.path.isfile(vs_py_src):
            QMessageBox.critical(self, tr("error"), tr("vs_py_not_found_at").format(vs_py_src=vs_py_src))
            return

        # Copy vs.py and vs.bat to venv base dir
        vs_py_dst = os.path.join(venv_dir, "vs.py")
        vs_bat_dst = os.path.join(venv_dir, "vs.bat")

        try:
            shutil.copy2(vs_py_src, vs_py_dst)
            if os.path.isfile(vs_bat_src):
                shutil.copy2(vs_bat_src, vs_bat_dst)
            else:
                # Create vs.bat pointing to vs.py in same dir
                with open(vs_bat_dst, "w", encoding="utf-8") as f:
                    f.write(f'@echo off\npython "%~dp0vs.py" %*\n')
        except Exception as e:
            QMessageBox.critical(self, tr("error"), tr("failed_to_copy_cli_files").format(e=e))
            return

        if get_platform() == "windows":
            # Check if already in PATH
            ps_check = (
                f'$p = [Environment]::GetEnvironmentVariable("Path", "User"); '
                f'$p -like "*{venv_dir}*"'
            )
            result = off_ui(subprocess.run,
                ["powershell", "-Command", ps_check],
                **subprocess_args(capture_output=True, text=True, timeout=10)
            )
            already_in = "True" in result.stdout

            if already_in:
                QMessageBox.information(
                    self, tr("already_active"),
                    tr("vs_cli_is_already_active_directory").format(venv_dir=venv_dir)
                )
                return

            reply = QMessageBox.question(
                self, tr("enable_vs_cli"),
                tr("this_will_1_copy_vs_py").format(venv_dir=venv_dir),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

            ps_cmd = (
                f'$userPath = [Environment]::GetEnvironmentVariable("Path", "User"); '
                f'if ($userPath -notlike "*{venv_dir}*") {{ '
                f'  [Environment]::SetEnvironmentVariable("Path", "$userPath;{venv_dir}", "User") '
                f'}}; '
            )
            try:
                result = off_ui(subprocess.run,
                    ["powershell", "-Command", ps_cmd],
                    **subprocess_args(capture_output=True, text=True, timeout=15)
                )
                if result.returncode == 0:
                    self.config.set("vs_cli_enabled", True)
                    QMessageBox.information(
                        self, tr("success"),
                        tr("vs_cli_enabled_path_added_restart").format(venv_dir=venv_dir)
                    )
                else:
                    QMessageBox.critical(self, tr("error"), tr("failed_4").format(stderr=result.stderr))
            except Exception as e:
                QMessageBox.critical(self, tr("error"), tr("failed_5").format(e=e))
        else:
            self.config.set("vs_cli_enabled", True)
            QMessageBox.information(
                self, tr("enable_vs_cli"),
                tr("files_copied_to_add_to_bashrc").format(venv_dir=venv_dir, p1=venv_dir)
            )

    def _clear_all_data(self):
        """Remove all config, log, and cache files."""
        import shutil
        reply = QMessageBox.warning(
            self, tr("remove_all_data"),
            tr("this_will_delete_all_venvstudio_settings"),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        config_dir = self.config.config_file_path.parent
        try:
            # Close all logging handlers first (prevents WinError 32 on Windows)
            import logging
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                try:
                    handler.close()
                    root_logger.removeHandler(handler)
                except Exception:
                    pass
            # Also close any module-level loggers
            for name in list(logging.Logger.manager.loggerDict.keys()):
                lgr = logging.getLogger(name)
                for h in lgr.handlers[:]:
                    try:
                        h.close()
                        lgr.removeHandler(h)
                    except Exception:
                        pass
            # Remove config directory
            if config_dir.exists():
                # On Windows, retry with onerror handler for locked files
                import sys as _sys
                if _sys.platform == "win32":
                    import stat
                    def _remove_readonly(func, path, _):
                        os.chmod(path, stat.S_IWRITE)
                        func(path)
                    shutil.rmtree(str(config_dir), onerror=_remove_readonly)
                else:
                    shutil.rmtree(str(config_dir))
            QMessageBox.information(
                self, tr("done"),
                tr("all_data_removed_from_application_will").format(config_dir=config_dir)
            )
            from PySide6.QtWidgets import QApplication
            QApplication.instance().quit()
        except Exception as e:
            QMessageBox.critical(self, tr("error"), tr("failed_to_remove_data").format(e=e))

    def populate_vscode_envs(self, env_list):
        """Populate VS Code env selector from main window."""
        if not hasattr(self, "vscode_env_combo"):
            return
        if not hasattr(self, "vscode_env_combo"):
            return
        if not hasattr(self, "vscode_env_combo"):
            return
        self.vscode_env_combo.blockSignals(True)
        self.vscode_env_combo.clear()
        self.vscode_env_combo.addItem("-- " + tr("select_environment_2"), "")
        for name, path in env_list:
            self.vscode_env_combo.addItem(name, str(path))
        self.vscode_env_combo.blockSignals(False)

    def _toggle_builtin_categories(self, visible):
        """Show/hide built-in categories table."""
        self.builtin_cats_table.setVisible(visible)
