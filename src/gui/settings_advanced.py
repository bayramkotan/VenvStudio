"""VenvStudio - Settings: AdvancedMixin"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QSpinBox, QCheckBox, QGroupBox,
    QFormLayout, QFileDialog, QMessageBox, QScrollArea,
    QFrame, QFontComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QInputDialog, QDialog, QDialogButtonBox,
    QProgressBar, QListWidget, QListWidgetItem, QTextEdit,
)
from src.gui.styles import themed
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QFont, QColor
from src.utils.platform_utils import find_system_pythons, get_platform, subprocess_args
from src.utils.constants import APP_NAME, APP_VERSION
from src.utils.i18n import tr, trd
import os, subprocess, shutil
from pathlib import Path

from .settings_python_download import _UpdateCheckWorker


class AdvancedMixin:
    """Mixin for SettingsPage."""
    # ── Command Line install ────────────────────────────────────────────

    def _cli_target(self):
        """(shim_path, launch_target) for the current install kind."""
        import sys
        from pathlib import Path
        if getattr(sys, "frozen", False):
            target = os.environ.get("APPIMAGE") or sys.executable
        else:
            target = None  # pip install — entry point already on PATH
        if os.name == "nt":
            shim = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "VenvStudio" / "bin" / "venvstudio.cmd"
        else:
            shim = Path.home() / ".local" / "bin" / "venvstudio"
        return shim, target

    def _refresh_cli_status(self):
        import shutil as _sh
        lbl = getattr(self, "cli_status_label", None)
        if lbl is None:
            return
        found = _sh.which("venvstudio")
        if found:
            lbl.setText("✅ " + tr("on_path").format(found=found))
        else:
            lbl.setText("❌ " + tr("venvstudio_is_not_on_path"))

    def _install_cli_command(self):
        """Create a global 'venvstudio' command (VS Code's 'install code command' style).

        pip installs already ship a console entry point; this is mainly for
        frozen builds (AppImage / .exe) which have nothing on PATH.
        """
        import sys
        from PySide6.QtWidgets import QMessageBox
        shim, target = self._cli_target()

        if target is None:
            QMessageBox.information(
                self, tr("command_line"),
                tr("you_installed_venvstudio_with_pip_the"))
            self._refresh_cli_status()
            return

        try:
            shim.parent.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                from src.utils.platform_utils import (
                    powershell_quote, write_batch_script)
                write_batch_script(shim, f'@echo off\n"{target}" %*\n')
                # Add shim dir to the USER PATH persistently (no setx: it truncates >1024 chars)
                import subprocess as _sp
                _ps = (
                    "$p=[Environment]::GetEnvironmentVariable('Path','User');"
                    f"$d='{powershell_quote(shim.parent)}';"
                    "if($p -notlike ('*'+$d+'*')){[Environment]::SetEnvironmentVariable('Path', $p+';'+$d, 'User')}"
                )
                _sp.run(["powershell", "-NoProfile", "-Command", _ps],
                        **subprocess_args(capture_output=True, text=True, timeout=20))
                extra = "\n\nNote: open a NEW terminal for PATH changes to take effect."
            else:
                shim.write_text(f'#!/bin/sh\nexec "{target}" "$@"\n', encoding="utf-8")
                shim.chmod(0o755)
                on_path = str(shim.parent) in os.environ.get("PATH", "")
                extra = "" if on_path else (
                    f"\n\nNote: {shim.parent} is not on your PATH. Add it, e.g.:\n"
                    f"  fish:  fish_add_path {shim.parent}\n"
                    f"  bash:  echo 'export PATH=\"$HOME/.local/bin:$PATH\"' >> ~/.bashrc")
            QMessageBox.information(
                self, tr("command_line"),
                tr("created_launches_try_it_venvstudio_list").format(shim=shim, target=target, extra=extra))
        except Exception as e:
            QMessageBox.critical(self, tr("command_line"), tr("could_not_install_command").format(e=e))
        self._refresh_cli_status()

    def _check_for_updates(self):
        """Check PyPI for new version."""
        self.update_status_label.setText("🔍 " + tr("checking"))
        self.update_status_label.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")

        # Run in background thread
        self._update_worker = _UpdateCheckWorker(parent=self)
        self._update_worker.finished.connect(self._on_update_check_done)
        self._update_worker.start()

    def _on_update_check_done(self, result):
        """Handle update check result."""
        if result.get("error"):
            self.update_status_label.setText(f"⚠️ {result['error']}")
            self.update_status_label.setStyleSheet(f"color: {self._c()['accent']}; font-size: {self._c()['fs_small']}px;")
            return

        if result["update_available"]:
            self.update_status_label.setText(
                "🆕 " + tr("new_version_available_v_current_v").format(p0=result['latest_version'], p1=result['current_version'])
            )
            self.update_status_label.setStyleSheet(f"color: {self._c()['success']}; font-size: {self._c()['fs_small']}px;")

            reply = QMessageBox.question(
                self, "🆕 " + tr("update_available"),
                tr("venvstudio_v_is_available_you_have_2").format(p0=result['latest_version'], p1=result['current_version']),
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                from src.utils.platform_utils import open_url
                open_url(result["release_url"])
        else:
            self.update_status_label.setText(
                "✅ " + tr("you_re_up_to_date_v").format(p0=result['current_version'])
            )
            self.update_status_label.setStyleSheet(f"color: {self._c()['success']}; font-size: {self._c()['fs_small']}px;")

    def _export_settings(self):
        """Export settings to a JSON file."""
        import json
        filepath, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_settings"), "venvstudio_settings.json",
            tr("flt.json") + ";;" + tr("flt.all")
        )
        if not filepath:
            return
        try:
            # Read current config file
            config_path = self.config.config_file_path
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            QMessageBox.information(self, tr("success"), tr("settings_exported_to").format(filepath=filepath))
        except Exception as e:
            QMessageBox.critical(self, tr("error"), tr("failed_to_export").format(e=e))

    def _import_settings(self):
        """Import settings from a JSON file."""
        import json
        filepath, _ = QFileDialog.getOpenFileName(
            self, tr("dlg.import_settings"), "",
            tr("flt.json") + ";;" + tr("flt.all")
        )
        if not filepath:
            return
        reply = QMessageBox.question(
            self, tr("import_settings"),
            tr("this_will_overwrite_your_current_settings"),
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Write to config
            config_path = self.config.config_file_path
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.config.load()
            self._load_current_settings()
            QMessageBox.information(self, tr("success"), tr("settings_imported_some_changes_may_need"))
        except Exception as e:
            QMessageBox.critical(self, tr("error"), tr("failed_to_import").format(e=e))

    # ── Environment Export (from Settings page) ──

    def _pick_env_and_freeze(self):
        """Let user pick an environment, return (freeze_text, python_version) or (None, None)."""
        import subprocess
        from src.core.venv_manager import VenvManager
        from src.core.pip_manager import PipManager
        from src.utils.platform_utils import get_python_executable, subprocess_args

        vm = VenvManager(Path(self.config.get_venv_base_dir()))
        envs = vm.list_venvs()
        if not envs:
            QMessageBox.warning(self, tr("warning"), tr("no_environments_found"))
            return None, None

        env_names = [e.name for e in envs]
        name, ok = QInputDialog.getItem(
            self, "Select Environment",
            "Choose an environment to export:", env_names, 0, False
        )
        if not ok or not name:
            return None, None

        venv_path = vm.base_dir / name
        pm = PipManager(venv_path)
        freeze = pm.freeze()
        if not freeze:
            QMessageBox.warning(self, tr("warning"), tr("no_packages_in").format(name=name))
            return None, None

        py_ver = "3.12"
        try:
            exe = get_python_executable(venv_path)
            result = subprocess.run(
                [str(exe), "--version"],
                capture_output=True, timeout=10, **subprocess_args(text=True)
            )
            ver = (result.stdout.strip() or result.stderr.strip()).replace("Python ", "")
            py_ver = ".".join(ver.split(".")[:2])
        except Exception:
            pass
        return freeze, py_ver

    def _export_env_requirements(self):
        freeze, _ = self._pick_env_and_freeze()
        if not freeze:
            return
        filepath, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_requirements_txt"), "requirements.txt", tr("flt.text")
        )
        if filepath:
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(freeze)
                QMessageBox.information(self, "✅ " + tr("success"), tr("exported_to").format(filepath=filepath))
            except IOError as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def _export_env_dockerfile(self):
        freeze, py_ver = self._pick_env_and_freeze()
        if not freeze:
            return
        dockerfile = (
            f"# Auto-generated by VenvStudio\n"
            f"FROM python:{py_ver}-slim\nWORKDIR /app\n\n"
            f"COPY requirements.txt .\n"
            f"RUN pip install --no-cache-dir -r requirements.txt\n\n"
            f"COPY . .\n# CMD [\"python\", \"main.py\"]\n"
        )
        filepath, _ = QFileDialog.getSaveFileName(self, tr("dlg.export_dockerfile"), "Dockerfile", tr("flt.all"))
        if filepath:
            req_path = Path(filepath).parent / "requirements.txt"
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(dockerfile)
                with open(req_path, "w", encoding="utf-8") as f:
                    f.write(freeze)
                QMessageBox.information(self, "✅ " + tr("success"), tr("exported_2").format(filepath=filepath, req_path=req_path))
            except IOError as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def _export_env_docker_compose(self):
        freeze, py_ver = self._pick_env_and_freeze()
        if not freeze:
            return
        compose = (
            f"version: '3.8'\nservices:\n  app:\n    build: .\n"
            f"    ports:\n      - \"8000:8000\"\n    volumes:\n      - .:/app\n"
        )
        dockerfile = (
            f"FROM python:{py_ver}-slim\nWORKDIR /app\n"
            f"COPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\n"
            f"COPY . .\n"
        )
        filepath, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_compose"), "docker-compose.yml", tr("flt.yaml") + ";;" + tr("flt.all")
        )
        if filepath:
            base = Path(filepath).parent
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(compose)
                with open(base / "Dockerfile", "w", encoding="utf-8") as f:
                    f.write(dockerfile)
                with open(base / "requirements.txt", "w", encoding="utf-8") as f:
                    f.write(freeze)
                QMessageBox.information(self, "✅ " + tr("success"), tr("exported_3_files_to").format(base=base))
            except IOError as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def _export_env_pyproject(self):
        freeze, py_ver = self._pick_env_and_freeze()
        if not freeze:
            return
        deps = "\n".join(f'    "{l.strip()}",' for l in freeze.strip().splitlines()
                         if l.strip() and not l.startswith("#"))
        content = (
            f'[build-system]\nrequires = ["setuptools>=68.0", "wheel"]\n'
            f'build-backend = "setuptools.backends._legacy:_Backend"\n\n'
            f'[project]\nname = "myproject"\nversion = "0.1.0"\n'
            f'requires-python = ">={py_ver}"\ndependencies = [\n{deps}\n]\n'
        )
        filepath, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_pyproject"), "pyproject.toml", tr("flt.toml") + ";;" + tr("flt.all")
        )
        if filepath:
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "✅ " + tr("success"), tr("exported_to").format(filepath=filepath))
            except IOError as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def _export_env_conda_yml(self):
        freeze, py_ver = self._pick_env_and_freeze()
        if not freeze:
            return
        pip_deps = "\n".join(f"    - {l.strip()}" for l in freeze.strip().splitlines()
                             if l.strip() and not l.startswith("#"))
        content = (
            f"name: myenv\nchannels:\n  - defaults\n  - conda-forge\n"
            f"dependencies:\n  - python={py_ver}\n  - pip\n  - pip:\n{pip_deps}\n"
        )
        filepath, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_environment_yml"), "environment.yml", tr("flt.yaml") + ";;" + tr("flt.all")
        )
        if filepath:
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "✅ " + tr("success"), tr("exported_to").format(filepath=filepath))
            except IOError as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def _export_env_clipboard(self):
        freeze, _ = self._pick_env_and_freeze()
        if not freeze:
            return
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(freeze)
        count = len(freeze.strip().splitlines())
        QMessageBox.information(self, "✅ " + tr("copied_2"), tr("packages_copied_to_clipboard_2").format(count=count))

    def _save_settings(self):
        """Save all settings."""
        # Use batch mode to avoid writing JSON 30+ times
        self.config.begin_batch()
        # Theme
        if self.theme_cb.isChecked():
            new_theme = self.theme_combo.currentData()
        else:
            new_theme = "dark"
        old_theme = self.config.get("theme", "dark")
        self.config.set("theme", new_theme)
        if new_theme != old_theme:
            self.theme_changed.emit(new_theme)

        # Font — 3-level system
        _defaults = {
            "primary":   ("Segoe UI", 22),
            "secondary": ("Segoe UI", 13),
            "tertiary":  ("Segoe UI", 11),
        }
        for level_id, (def_family, def_size) in _defaults.items():
            cb = getattr(self, f"font_{level_id}_cb")
            combo = getattr(self, f"font_{level_id}_combo")
            spin = getattr(self, f"font_{level_id}_size")
            if cb.isChecked():
                self.config.set(f"font_{level_id}_family", combo.currentFont().family())
                self.config.set(f"font_{level_id}_size", spin.value())
            else:
                self.config.set(f"font_{level_id}_family", "")
                self.config.set(f"font_{level_id}_size", def_size)

        # Backward compat
        self.config.set("font_family", self.config.get("font_secondary_family", ""))
        self.config.set("font_size", self.config.get("font_secondary_size", 13))
        font_family = self.config.get("font_secondary_family", "") or "Segoe UI"
        font_size = self.config.get("font_secondary_size", 13)
        self.font_changed.emit(font_family, font_size)

        # Language
        new_lang = self.lang_combo.currentData()
        if not new_lang:
            new_lang = "en"
        old_lang = self.config.get("language", "en")
        self.config.set("language", new_lang)
        lang_changed = (new_lang != old_lang and self.lang_enabled_cb.isChecked())
        if lang_changed:
            self.language_changed.emit(new_lang)

        # Default Python
        # Default Python — only save if checkbox is enabled
        if self.default_py_cb.isChecked():
            self.config.set("default_python", self.default_python_combo.currentData() or "")
        else:
            self.config.set("default_python", "")

        # Venv directory
        new_dir = self.venv_dir_input.text()
        self.config.set_venv_base_dir(new_dir)

        # Shared package cache (pip/uv only)
        if hasattr(self, "shared_cache_cb"):
            self.config.set("shared_cache_enabled", self.shared_cache_cb.isChecked())
            _cache_path = self.shared_cache_input.text().strip()
            self.config.set("shared_cache_dir", _cache_path)

        # General
        self.config.set("auto_upgrade_pip", self.auto_pip_cb.isChecked())
        self.config.set("confirm_delete", self.confirm_delete_cb.isChecked())
        self.config.set("show_hidden_packages", self.show_hidden_cb.isChecked())
        self.config.set("show_commands", self.show_commands_cb.isChecked())
        # F135
        self.config.set("console_logging",
                        self.console_log_combo.currentData() or "auto")
        self.config.set("log_history_mb",
                        self.log_history_combo.currentData())
        self.config.set("check_updates", self.check_updates_cb.isChecked())
        self.config.set("save_window_geometry", self.save_window_cb.isChecked())

        # N52 (2026-08-19): three comments here sat above empty bodies, left
        # behind when the controls they described were removed. The worst of
        # them, "Package manager — only save if checkbox is enabled", capped an
        # UNCONDITIONAL write of "pip" to a key no UI could set to anything
        # else -- and that misleading pair sent the 2026-08-17 investigation
        # down a dead end for a whole round. The write is gone with the key
        # (see env_state.py, which no longer reads it either); the two bodiless
        # "Default Terminal" / "Default environment type" comments are dropped
        # because the code they belonged to lives further down this method.

        # Toolchain Manager Python checkbox
        if hasattr(self, "_tc_py_cb"):
            self.config.set("tc_py_cb_checked", self._tc_py_cb.isChecked())
        if self.terminal_cb.isChecked():
            self.config.set("default_terminal", self.terminal_combo.currentData())
        else:
            self.config.set("default_terminal", "")

        # Jupyter Working Directory
        if self.jupyter_workdir_cb.isChecked():
            self.config.set("jupyter_workdir", self.jupyter_workdir_combo.currentData() or "home")
            if self.jupyter_workdir_combo.currentData() == "custom":
                self.config.set("jupyter_workdir_custom", self.jupyter_custom_path_label.text())
            else:
                self.config.set("jupyter_workdir_custom", "")
        else:
            self.config.set("jupyter_workdir", "home")
            self.config.set("jupyter_workdir_custom", "")

        # Save custom terminals
        self._save_custom_terminals()

        # Save custom presets
        self._save_custom_presets()

        # Save custom categories
        self._save_custom_categories()

        # Save custom catalog
        self._save_custom_catalog()

        # End batch — single disk write for all settings
        self.config.end_batch()
        self.settings_saved.emit()
        QMessageBox.information(self, tr("settings"), tr("settings_saved_successfully"))

        if lang_changed:
            reply = QMessageBox.question(
                self, tr("restart_required"),
                tr("language_changed_venvstudio_needs_to_restart"),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply == QMessageBox.Yes:
                import sys, subprocess
                from PySide6.QtWidgets import QApplication
                # Find the main script
                main_script = sys.argv[0] if sys.argv else "main.py"
                subprocess.Popen([sys.executable, main_script], **subprocess_args())
                QApplication.instance().quit()

    def _reset_all(self):
        """Reset all settings to defaults."""
        reply = QMessageBox.warning(
            self, tr("reset_settings"),
            tr("reset_confirm"),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            from src.core.config_manager import DEFAULT_SETTINGS
            for key, value in DEFAULT_SETTINGS.items():
                self.config.set(key, value)
            self.config.set("custom_pythons", [])
            self._load_current_settings()
            self.theme_changed.emit("dark")
            QMessageBox.information(self, tr("settings"), tr("all_settings_reset_to_defaults"))

    def _reset_appearance(self):
        """Reset Appearance section to defaults."""
        self.theme_cb.setChecked(False)
        self.theme_combo.setEnabled(False)
        idx = self.theme_combo.findData("dark")
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        self.config.set("theme", "dark")
        self.theme_changed.emit("dark")
        self._reset_fonts()

    def _reset_language(self):
        """Reset Language section to defaults."""
        self.lang_enabled_cb.setChecked(False)
        idx = self.lang_combo.findData("en")
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        self.config.set("language", "en")

    def _reset_general(self):
        """Reset General section to defaults."""
        from src.core.config_manager import DEFAULT_SETTINGS
        general_keys = [
            "auto_upgrade_pip", "confirm_delete", "show_hidden_packages",
            "check_updates", "remember_window", "default_terminal",
            "show_commands", "console_logging", "log_history_mb",
        ]
        for key in general_keys:
            if key in DEFAULT_SETTINGS:
                self.config.set(key, DEFAULT_SETTINGS[key])
        self._load_current_settings()


    # ── Terminal Emulators ───────────────────────────────────────────────────────

    def _on_term_selector_toggled(self, checked: bool):
        if not checked:
            return
        # Refresh install status on open
        if not hasattr(self, 'term_stack') or not hasattr(self, 'term_selector'):
            return
        from src.core.cli_tools_manager import TERMINAL_APPS, get_terminal_version
        for i, (tid, tdata) in enumerate(TERMINAL_APPS.items()):
            ver = get_terminal_version(tid)
            suffix = f"  ✅ {ver.split()[0] if ver else ''}" if ver else ""
            self.term_selector.setItemText(i, f"{tdata['icon']} {tdata['name']}{suffix}")

    def _make_terminal_card(self, terminal_id: str, tdata: dict) -> "QWidget":
        """Build a card widget for a terminal emulator."""
        from PySide6.QtWidgets import (
            QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
        )
        from src.core.cli_tools_manager import get_terminal_version, install_terminal, uninstall_terminal

        c = self._c()
        card = QWidget()
        layout = QVBoxLayout(card)
        layout.setSpacing(8)
        layout.setContentsMargins(0, 8, 0, 8)

        # Status row
        ver = get_terminal_version(terminal_id)
        status_lbl = QLabel(
            "✅ " + tr("st.installed_version").format(ver=ver) if ver
            else "❌ " + tr("st.not_installed"))
        status_lbl.setStyleSheet(themed(f"color: {'#a6e3a1' if ver else '#f38ba8'}; font-size: {c['fs_tiny']}px;"))
        layout.addWidget(status_lbl)

        # Description
        desc_lbl = QLabel(trd({}, "tool", tdata.get("name", ""),
                              tdata["desc"]))
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(f"color: {c['fg_muted']}; font-size: {c['fs_tiny']}px;")
        layout.addWidget(desc_lbl)

        # Buttons row
        btn_row = QHBoxLayout()

        install_btn = QPushButton("⬇️ " + tr("install"))
        install_btn.setObjectName("secondary")
        install_btn.setEnabled(not bool(ver))

        uninst_btn = QPushButton("🗑 " + tr("uninstall"))
        uninst_btn.setObjectName("danger")
        uninst_btn.setEnabled(bool(ver))

        site_btn = QPushButton("🌐 " + tr("website"))
        site_btn.setObjectName("secondary")

        def _do_install(_, tid=terminal_id, ib=install_btn, ub=uninst_btn, sl=status_lbl):
            ib.setEnabled(False)
            ib.setText(tr("installing"))
            def _cb(msg):
                if hasattr(self, 'cli_log'):
                    self.cli_log.append(msg)
            ok, msg = install_terminal(tid, callback=_cb)
            if hasattr(self, 'cli_log'):
                self.cli_log.append(msg)
            new_ver = get_terminal_version(tid)
            if ok and new_ver:
                sl.setText("✅ " + tr("installed_3").format(new_ver=new_ver))
                sl.setStyleSheet(themed(f"color: #a6e3a1; font-size: {c['fs_tiny']}px;"))
                ib.setEnabled(False)
                ub.setEnabled(True)
                # Add to Default Terminal dropdown if not already there
                if hasattr(self, 'terminal_combo'):
                    from src.core.cli_tools_manager import TERMINAL_APPS
                    tdata = TERMINAL_APPS.get(tid, {})
                    if tdata and self.terminal_combo.findData(tid) < 0:
                        self.terminal_combo.addItem(tdata.get("name", tid), tid)
            else:
                ib.setEnabled(True)
            ib.setText("⬇️ " + tr("install"))
            self._on_term_selector_toggled(True)

        def _do_uninstall(_, tid=terminal_id, ib=install_btn, ub=uninst_btn, sl=status_lbl):
            ub.setEnabled(False)
            ub.setText(tr("uninstalling_3"))
            def _cb(msg):
                if hasattr(self, 'cli_log'):
                    self.cli_log.append(msg)
            ok, msg = uninstall_terminal(tid, callback=_cb)
            if hasattr(self, 'cli_log'):
                self.cli_log.append(msg)
            if ok:
                sl.setText("❌ " + tr("not_installed"))
                sl.setStyleSheet(themed(f"color: #f38ba8; font-size: {c['fs_tiny']}px;"))
                ib.setEnabled(True)
                ub.setEnabled(False)
                # Remove from Default Terminal dropdown
                if hasattr(self, 'terminal_combo'):
                    idx = self.terminal_combo.findData(tid)
                    if idx >= 0:
                        self.terminal_combo.removeItem(idx)
                # Update Install Terminal Emulators dropdown
                self._on_term_selector_toggled(True)
            else:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(None, tr("uninstall_failed_2"), msg)
                ub.setEnabled(True)
            ub.setText("🗑 " + tr("uninstall"))
            self._on_term_selector_toggled(True)

        def _open_site(_, url=tdata.get("url", "")):
            from src.utils.platform_utils import open_url
            open_url(url)

        install_btn.clicked.connect(_do_install)
        uninst_btn.clicked.connect(_do_uninstall)
        site_btn.clicked.connect(_open_site)

        btn_row.addWidget(install_btn)
        btn_row.addWidget(uninst_btn)
        btn_row.addWidget(site_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        return card

    # ── Noto Color Emoji install ─────────────────────────────────────────────

    def _install_noto_emoji(self):
        """Install Noto Color Emoji font via distro package manager."""
        import sys
        if sys.platform != "linux":
            return
        try:
            from PySide6.QtWidgets import QMessageBox

            def _detect_distro():
                try:
                    with open("/etc/os-release", "r", encoding="utf-8") as f:
                        data = f.read()
                    info = {}
                    for line in data.splitlines():
                        if "=" in line:
                            k, _, v = line.partition("=")
                            info[k.strip()] = v.strip().strip('"').strip("'")
                    like = (info.get("ID_LIKE", "") + " " + info.get("ID", "")).lower()
                    if "fedora" in like or "rhel" in like: return "fedora"
                    if "suse" in like or "opensuse" in like: return "suse"
                    if "ubuntu" in like or "debian" in like or "pardus" in like: return "debian"
                    if "arch" in like or "manjaro" in like or "cachyos" in like: return "arch"
                    if "alpine" in like: return "alpine"
                    return info.get("ID", "linux")
                except Exception:
                    return "linux"

            def _emoji_cmd(distro):
                return {
                    "fedora": "sudo dnf install -y google-noto-color-emoji-fonts",
                    "suse":   "sudo zypper install -y noto-coloremoji-fonts",
                    "debian": "sudo apt install -y fonts-noto-color-emoji",
                    "arch":   "sudo pacman -S --noconfirm noto-fonts-emoji",
                    "alpine": "sudo apk add font-noto-emoji",
                }.get(distro, "Install a package named 'fonts-noto-color-emoji'")

            distro = _detect_distro()
            install_cmd = _emoji_cmd(distro)
            if not install_cmd:
                QMessageBox.warning(self, tr("noto_color_emoji"),
                    tr("could_not_determine_install_command_for"))
                return

            reply = QMessageBox.question(
                self, tr("install_noto_color_emoji"),
                tr("this_will_run_admin_password_may").format(install_cmd=install_cmd),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
            )
            if reply != QMessageBox.Yes:
                return

            import subprocess
            subprocess.Popen(
                ["bash", "-c", install_cmd],
                start_new_session=True,
            **subprocess_args())
            QMessageBox.information(
                self, tr("noto_color_emoji"),
                tr("install_command_launched_in_background_restart")
            )
            # Don't show the startup warning again
            self.config.set("show_emoji_missing_warning", False)
        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, tr("error"), tr("failed_to_launch_install").format(e=e))

    # ── Shared Cache helpers ─────────────────────────────────────────────────

    def _on_shared_cache_toggled(self, checked: bool):
        """Enable/disable cache path controls based on toggle."""
        for w in (self.shared_cache_input, self._cache_browse_btn,
                  self._cache_reset_btn, self._cache_clear_btn):
            w.setEnabled(checked)

    def _browse_cache_dir(self):
        """Browse for shared cache directory."""
        from PySide6.QtWidgets import QFileDialog
        # B138: the path is passed correctly; what was missing is that it
        # may not exist yet. QFileDialog ignores a starting directory that
        # is not there, which looks exactly like the setting being ignored.
        from src.utils.platform_utils import browse_start_dir
        path = QFileDialog.getExistingDirectory(
            self, tr("dlg.select_shared_cache_dir"),
            browse_start_dir(self.shared_cache_input.text()),
        )
        if path:
            self.shared_cache_input.setText(path)

    def _reset_cache_dir(self):
        """Reset cache dir to default."""
        from src.utils.constants import DEFAULT_SHARED_CACHE_DIR
        self.shared_cache_input.setText(DEFAULT_SHARED_CACHE_DIR)

    def _clear_cache_dir(self):
        """Delete all files in the shared cache directory."""
        import shutil
        from PySide6.QtWidgets import QMessageBox
        cache_path = Path(self.shared_cache_input.text().strip() or "")
        if not cache_path.exists():
            QMessageBox.information(self, tr("clear_cache"), tr("cache_directory_does_not_exist_nothing"))
            return
        reply = QMessageBox.question(
            self, tr("clear_shared_cache"),
            tr("delete_all_cached_packages_from_this").format(cache_path=cache_path),
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                shutil.rmtree(cache_path, ignore_errors=True)
                cache_path.mkdir(parents=True, exist_ok=True)
                QMessageBox.information(self, tr("clear_cache"), "✅ " + tr("cache_cleared_successfully"))
            except Exception as e:
                QMessageBox.critical(self, tr("clear_cache"), tr("failed_to_clear_cache").format(e=e))

    def _load_cache_settings(self):
        """Load shared cache settings into UI widgets."""
        if not hasattr(self, "shared_cache_cb"):
            return
        from src.utils.constants import DEFAULT_SHARED_CACHE_DIR
        _enabled = self.config.get("shared_cache_enabled", False)
        _path = self.config.get("shared_cache_dir", "") or DEFAULT_SHARED_CACHE_DIR
        self.shared_cache_cb.setChecked(_enabled)
        self.shared_cache_input.setText(_path)
        self._on_shared_cache_toggled(_enabled)

    # ── Package Manager helpers ───────────────────────────────────────────────
