"""VenvStudio - Settings: AppearanceMixin"""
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
from src.utils.i18n import tr, trd, ui_text
import os, subprocess, shutil
from pathlib import Path
from src.gui.off_ui import off_ui


class AppearanceMixin:
    """Mixin for SettingsPage."""
    def _reset_fonts(self):
        """Reset all font settings to system defaults."""
        _defaults = {"primary": 22, "secondary": 13, "tertiary": 11}
        for level_id, def_size in _defaults.items():
            cb = getattr(self, f"font_{level_id}_cb")
            combo = getattr(self, f"font_{level_id}_combo")
            spin = getattr(self, f"font_{level_id}_size")
            cb.setChecked(False)
            combo.setEnabled(False)
            # N13: QFont(family_only) leaves pointSize at -1 (Qt's "unset"
            # marker), which triggers a QFont::setPointSize(-1) warning
            # internally. QFontComboBox itself only cares about the family,
            # but give the QFont a real size anyway (same default the spin
            # box below is about to get) so it's never in that unset state.
            _reset_font = QFont("Segoe UI")
            _reset_font.setPointSize(def_size)
            combo.setCurrentFont(_reset_font)
            spin.setEnabled(False)
            spin.setValue(def_size)
            self.config.set(f"font_{level_id}_family", "")
            self.config.set(f"font_{level_id}_size", def_size)
        self.config.set("font_family", "")
        self.config.set("font_size", 13)
        self.font_changed.emit("Segoe UI", 13)



    def _on_theme_cb_toggled(self, on):
        """Enable/disable theme combo and apply theme live.

        B184 fix: Previously this method called
        ``self.config.set("theme", "dark")`` whenever the checkbox was
        unchecked, which silently reset the theme on every Settings page
        load (because the checkbox starts unchecked by default). That
        caused View → Light Theme to be reverted on the next app start.
        We now leave the existing theme alone when the checkbox is
        unchecked — switching themes is the View menu's job.
        """
        self.theme_combo.setEnabled(on)
        if on:
            self._on_theme_live_preview()
        # else: do NOT reset the theme — keep whatever the user picked
        # via View menu or the previous Settings save.

    def _on_theme_live_preview(self, _idx=None):
        """Apply theme instantly when dropdown changes — no Save needed."""
        if not self.theme_cb.isChecked():
            return
        theme = self.theme_combo.currentData()
        if theme:
            self.config.set("theme", theme)
            self.theme_changed.emit(theme)
            self._refresh_styles()

    def _on_density_changed(self, _idx=None):
        """F55: spacing applies at once, like the theme dropdown above it.

        No checkbox guarding this one. The theme and font controls have one
        because an unticked box means "leave this alone, follow the system";
        spacing has no system to follow, so the control is always live and
        its value is always the answer.
        """
        _d = self.density_combo.currentData() or "normal"
        if _d == (self.config.get("ui_density", "normal") or "normal"):
            return
        self.config.set("ui_density", _d)
        from src.gui.styles import invalidate_style_cache
        invalidate_style_cache()
        self.theme_changed.emit(self.config.get("theme", "dark"))
        self._refresh_styles()

    def _open_theme_editor(self):
        """F55: the colour editor, with this window as the live preview."""
        from src.gui.theme_editor import ThemeEditorDialog

        def _repaint():
            self.theme_changed.emit("custom")
            self._refresh_styles()

        _dlg = ThemeEditorDialog(self, apply_cb=_repaint)
        if _dlg.exec():
            # Saved: the palette is already written and the window already
            # wears it -- _preview() did both on every change. All that is
            # left is to make the dropdown agree with what is on screen.
            _i = self.theme_combo.findData("custom")
            if _i >= 0:
                self.theme_combo.blockSignals(True)
                self.theme_combo.setCurrentIndex(_i)
                self.theme_combo.blockSignals(False)
                self.theme_cb.setChecked(True)
        _repaint()

    def _cli_log_append(self, text: str):
        # B181: cli_log widget may not exist on every code path that mixes
        # in AppearanceMixin (some entry points don't build the log pane).
        # Without this guard a stray Install click crashed the whole app
        # with AttributeError. Fall back to the application logger.
        if not hasattr(self, "cli_log") or self.cli_log is None:
            try:
                from src.utils.logger import get_logger
                get_logger("venvstudio.cli").info(text.strip())
            except Exception:
                pass
            return
        import html as _html
        c = self._c()
        for line in text.split("\n"):
            t = line.strip()
            if not t:
                continue
            escaped = _html.escape(t)
            if t.startswith("✅"):
                color = c['success']
            elif t.startswith("❌"):
                color = c['danger']
            elif t.startswith("⬇️") or t.startswith("📦"):
                color = c['accent']
            elif t.startswith("⚠️"):
                color = c.get('warning', '#f9e2af')
            else:
                color = c['fg']
            try:
                self.cli_log.append(f'<span style="color:{color};">{escaped}</span>')
            except Exception:
                pass

    def _make_cli_card(self, tool_id, title, desc, preset_label, presets, preset_key,
                        preset_descriptions=None):
        """Create a card widget for binary CLI tools (starship, oh-my-posh)."""
        from src.core.cli_tools_manager import is_tool_installed, get_tool_version
        card = QFrame()
        card.setObjectName(f"cli_card_{tool_id.replace('-','_')}")
        card.setStyleSheet(self._frame_style())
        self._theme_frames.append(card)
        layout = QVBoxLayout(card)
        layout.setSpacing(6)

        # Title + status
        header = QHBoxLayout()
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"font-weight: bold; font-size: {self._c()['fs_base']}px; color: {self._c()['fg']};")
        header.addWidget(title_lbl)

        installed = is_tool_installed(tool_id)
        version = get_tool_version(tool_id) or ""
        status_lbl = QLabel("\u2705 " + version if installed
                            else "\u274c " + tr("st.not_installed"))
        status_lbl.setStyleSheet(f"color: {self._c()['success'] if installed else self._c()['danger']}; font-size: {self._c()['fs_tiny']}px;")
        status_lbl.setObjectName(f"status_{tool_id.replace('-','_')}")
        header.addWidget(status_lbl)
        header.addStretch()
        layout.addLayout(header)

        desc_lbl = QLabel(desc)
        desc_lbl.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        # Preset selector + buttons
        controls = QHBoxLayout()
        controls.setSpacing(6)

        cb_key = f"cb_preset_{tool_id.replace('-','_')}"
        # Theme/preset is now a plain label + combo — no checkbox.
        # The old checkbox only enable/disabled the combo, which was
        # confusing because Configure already controls whether the
        # theme is actually applied. Removing it makes the flow obvious:
        # pick a theme, click Configure.
        preset_lbl = QLabel(preset_label)
        preset_lbl.setStyleSheet(f"font-size: {self._c()['fs_tiny']}px; color: {self._c()['fg']};")
        preset_lbl.setObjectName(cb_key)  # keep the same name for any external refs
        controls.addWidget(preset_lbl)

        combo = QComboBox()
        combo.setMaximumWidth(200)
        for p in presets:
            label = p
            if preset_descriptions and p in preset_descriptions:
                # The id stays the data; only the description is translated.
                label = (p + "  \u2014  "
                         + trd({}, "preset_desc", p, preset_descriptions[p]))
            combo.addItem(label, p)
        combo.setObjectName(f"preset_{tool_id.replace('-','_')}")
        # Always enabled — no checkbox to gate it any more
        controls.addWidget(combo)

        # Preset description label (updates on selection)
        desc_hint = None
        if preset_descriptions:
            desc_hint = QLabel("")
            desc_hint.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; font-style: italic;")
            desc_hint.setFixedHeight(16)

            def _update_preset_hint(idx, _dh=desc_hint, _c=combo, _pd=preset_descriptions):
                key = _c.itemData(idx)
                if key and key in _pd:
                    _dh.setText(trd({}, "preset_desc", key, _pd[key]))
                else:
                    _dh.setText("")

            combo.currentIndexChanged.connect(_update_preset_hint)
            _update_preset_hint(0)

        controls.addStretch()

        install_btn = QPushButton("\u2b07\ufe0f Install" if not installed else "\U0001f504 Reinstall")
        install_btn.setObjectName("secondary")
        install_btn
        install_btn.clicked.connect(lambda _, t=tool_id, sb=install_btn, sl=status_lbl: self._cli_install(t, sb, sl))
        controls.addWidget(install_btn)

        if installed:
            cfg_btn = QPushButton("⚙️ " + tr("configure_shell"))
            cfg_btn.setObjectName("secondary")
            cfg_btn
            cfg_btn.clicked.connect(lambda _, t=tool_id, c=combo, pk=preset_key: self._cli_configure(t, c, pk))
            controls.addWidget(cfg_btn)

            # Starship-specific: Edit Config + Test buttons
            if tool_id == "starship":
                edit_btn = QPushButton("📝 " + tr("edit_config"))
                edit_btn.setObjectName("secondary")
                edit_btn
                edit_btn.setToolTip(tr("open_starship_toml_inline_editor"))
                edit_btn.clicked.connect(self._open_starship_editor)
                controls.addWidget(edit_btn)

                test_btn = QPushButton("▶️ " + tr("test"))
                test_btn.setObjectName("secondary")
                test_btn
                test_btn.setToolTip(tr("open_a_terminal_to_test_your"))
                test_btn.clicked.connect(self._test_starship_in_terminal)
                controls.addWidget(test_btn)

            uninst_btn = QPushButton("🗑️ " + tr("uninstall"))
            uninst_btn.setObjectName("danger")
            uninst_btn.clicked.connect(lambda _, t=tool_id, sb=install_btn, sl=status_lbl: self._cli_uninstall(t, sb, sl))
            controls.addWidget(uninst_btn)

        else:
            # Not installed — show disabled Uninstall for consistency
            uninst_btn = QPushButton("🗑️ " + tr("uninstall"))
            uninst_btn.setObjectName("danger")
            uninst_btn.setEnabled(False)
            controls.addWidget(uninst_btn)

        layout.addLayout(controls)

        # Preset description below controls
        if desc_hint:
            layout.addWidget(desc_hint)

        return card

    def _make_pip_card(self, tool_id, title, desc):
        """Create a card widget for pip-based tools (rich, textual, prompt_toolkit)."""
        from src.core.cli_tools_manager import is_tool_installed, get_tool_version
        card = QFrame()
        card.setObjectName(f"pip_card_{tool_id.replace('-','_')}")
        card.setStyleSheet(self._frame_style())
        self._theme_frames.append(card)
        layout = QVBoxLayout(card)
        layout.setSpacing(6)

        header = QHBoxLayout()
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"font-weight: bold; font-size: {self._c()['fs_base']}px; color: {self._c()['fg']};")
        header.addWidget(title_lbl)

        # B214: one question, not two. is_tool_installed() is literally
        # `get_tool_version(tool) is not None`, so asking both ran the
        # lookup twice -- and for a tool that is NOT installed that meant
        # two `pip show` subprocesses, ~200 ms each, per card.
        version = get_tool_version(tool_id) or ""
        installed = bool(version)
        status_lbl = QLabel("✅ " + version if installed
                            else "❌ " + tr("st.not_installed"))
        status_lbl.setStyleSheet(f"color: {self._c()['success'] if installed else self._c()['danger']}; font-size: {self._c()['fs_tiny']}px;")
        header.addWidget(status_lbl)
        header.addStretch()

        install_btn = QPushButton(
            "⬇️ " + tr("install") if not installed
            else "🔄 " + tr("btn.reinstall"))
        install_btn.setObjectName("secondary")
        install_btn
        install_btn.clicked.connect(lambda _, t=tool_id, sb=install_btn, sl=status_lbl: self._cli_install(t, sb, sl))
        header.addWidget(install_btn)

        uninst_btn = QPushButton("🗑️ " + tr("uninstall"))
        uninst_btn.setObjectName("danger")
        uninst_btn.setEnabled(installed)
        uninst_btn.setVisible(True)
        uninst_btn.clicked.connect(lambda _, t=tool_id, sb=install_btn, sl=status_lbl: self._cli_uninstall(t, sb, sl))
        header.addWidget(uninst_btn)

        layout.addLayout(header)

        desc_lbl = QLabel(desc)
        desc_lbl.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        layout.addWidget(desc_lbl)
        return card

    def _cli_install(self, tool_id, btn, status_lbl):
        from src.core.cli_tools_manager import CliToolWorker
        btn.setEnabled(False)
        btn.setText("⏳ " + tr("installing"))
        # B181: cli_log may not be present in this view — clear only if it is
        if hasattr(self, "cli_log") and self.cli_log is not None:
            try:
                self.cli_log.clear()
            except Exception:
                pass
        self._cli_worker = CliToolWorker("install", tool_id, parent=self)
        self._cli_worker.progress.connect(self._cli_log_append)
        self._cli_worker.finished.connect(
            lambda ok, msg, b=btn, sl=status_lbl, t=tool_id: self._cli_done(ok, msg, b, sl, t)
        )
        self._cli_worker.start()

    def _cli_uninstall(self, tool_id, btn, status_lbl):
        from src.core.cli_tools_manager import CliToolWorker
        reply = QMessageBox.question(self, tr("uninstall"), tr("uninstall_4").format(tool_id=tool_id),
                                     QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        self._cli_worker = CliToolWorker("uninstall", tool_id, parent=self)
        self._cli_worker.progress.connect(self._cli_log_append)
        self._cli_worker.finished.connect(
            lambda ok, msg, b=btn, sl=status_lbl, t=tool_id: self._cli_done(ok, msg, b, sl, t)
        )
        self._cli_worker.start()

    def _cli_configure(self, tool_id, combo, preset_key):
        from src.core.cli_tools_manager import CliToolWorker
        theme = combo.currentData() or combo.currentText()
        self._cli_worker = CliToolWorker("configure", tool_id, {preset_key: theme}, parent=self)
        self._cli_worker.progress.connect(self._cli_log_append)
        self._cli_worker.finished.connect(
            lambda ok, msg: self._cli_log_append(msg)
        )
        self._cli_worker.start()


    def _open_starship_editor(self):
        """Open inline editor for starship.toml."""
        from src.core.cli_tools_manager import read_starship_toml, write_starship_toml, get_starship_toml_path
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPlainTextEdit, QPushButton, QLabel, QMessageBox
        from PySide6.QtGui import QFont

        dlg = QDialog(self)
        dlg.setWindowTitle("📝 " + tr("starship_config_editor_starship_toml"))
        dlg.resize(700, 500)
        dlg.setStyleSheet(
            themed(f"QDialog {{ background: {self._c()['bg']}; }}"
            f"QPlainTextEdit {{ background: {self._c()['sidebar']}; color: {self._c()['fg']}; border: 1px solid {self._c()['border']}; "
            f"border-radius: 4px; font-family: 'Consolas', 'JetBrains Mono', monospace; font-size: {self._c()['fs_small']}px; }}"
            f"QPushButton {{ padding: 6px 16px; border-radius: 4px; font-size: {self._c()['fs_small']}px; }}"
            f"QPushButton#save {{ background: {self._c()['success']}; color: {self._c()['accent_fg']}; font-weight: bold; }}"
            "QPushButton#save:hover { background: #94d89d; }"
            f"QPushButton#secondary {{ background: {self._c()['secondary']}; color: {self._c()['fg']}; }}"
            "QPushButton#secondary:hover { background: #45475a; }"
            f"QLabel {{ color: #6c7086; font-size: {self._c()['fs_tiny']}px; }}")
        )

        layout = QVBoxLayout(dlg)

        path_label = QLabel(f"📂 {get_starship_toml_path()}")
        layout.addWidget(path_label)

        editor = QPlainTextEdit()
        editor.setFont(QFont("Consolas", 12))
        editor.setPlainText(read_starship_toml())
        editor.setTabStopDistance(28)
        layout.addWidget(editor)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        reload_btn = QPushButton("🔄 " + tr("reload"))
        reload_btn.setObjectName("secondary")
        reload_btn.clicked.connect(lambda: editor.setPlainText(read_starship_toml()))
        btn_row.addWidget(reload_btn)

        open_folder_btn = QPushButton("📂 " + tr("open_folder"))
        open_folder_btn.setObjectName("secondary")
        open_folder_btn.clicked.connect(lambda: __import__("subprocess").Popen(
            ["explorer" if __import__("sys").platform == "win32" else "xdg-open",
             str(get_starship_toml_path().parent)]
        ))
        btn_row.addWidget(open_folder_btn)

        save_btn = QPushButton("💾 " + tr("save"))
        save_btn.setObjectName("save")
        def _do_save():
            if write_starship_toml(editor.toPlainText()):
                self._cli_log_append("✅ starship.toml saved")
                QMessageBox.information(dlg, tr("saved"), tr("starship_toml_saved_successfully_open_a"))
            else:
                QMessageBox.critical(dlg, tr("error"), tr("failed_to_save_starship_toml"))
        save_btn.clicked.connect(_do_save)
        btn_row.addWidget(save_btn)

        cancel_btn = QPushButton(tr("cancel"))
        cancel_btn.setObjectName("secondary")
        cancel_btn.clicked.connect(dlg.reject)
        btn_row.addWidget(cancel_btn)

        layout.addLayout(btn_row)
        dlg.exec()

    def _test_starship_in_terminal(self):
        """Open a terminal so user can see their Starship prompt in action."""
        import sys as _sys
        from src.core.cli_tools_manager import is_tool_installed
        if not is_tool_installed("starship"):
            QMessageBox.warning(self, tr("starship"), tr("starship_is_not_installed"))
            return
        try:
            if _sys.platform == "win32":
                import subprocess
                # Open PowerShell with starship init
                subprocess.Popen(
                    ["powershell", "-NoExit", "-Command",
                     "Invoke-Expression (&starship init powershell)"],
                    creationflags=0x00000010  # CREATE_NEW_CONSOLE
                )
            elif _sys.platform == "darwin":
                import subprocess
                subprocess.Popen(["open", "-a", "Terminal"])
            else:
                import subprocess
                for term in ["gnome-terminal", "konsole", "xfce4-terminal", "xterm"]:
                    import shutil
                    if shutil.which(term):
                        subprocess.Popen([term])
                        break
            self._cli_log_append("✅ Terminal opened — check your Starship prompt!")
        except Exception as e:
            QMessageBox.warning(self, tr("error"), tr("could_not_open_terminal").format(e=e))

    def _cli_done(self, ok, msg, btn, status_lbl, tool_id):
        from src.core.cli_tools_manager import (
            get_tool_version, invalidate_tool_version_cache, CliToolWorker)
        self._cli_log_append(msg)
        # B214: an install or uninstall just finished, so the remembered
        # version for THIS tool is the one thing that is now wrong. Forget
        # it, then ask once -- is_tool_installed() would have asked a
        # second time for the same answer.
        invalidate_tool_version_cache(tool_id)
        version = get_tool_version(tool_id) or ""
        installed = bool(version)
        status_lbl.setText("✅ " + version if installed
                           else "❌ " + tr("st.not_installed"))
        status_lbl.setStyleSheet(f"color: {self._c()['success'] if installed else self._c()['danger']}; font-size: {self._c()['fs_tiny']}px;")
        btn.setEnabled(True)
        btn.setText("🔄 " + tr("btn.reinstall") if installed
                    else "⬇️ " + tr("install"))

        # Auto-configure default theme right after a successful install of
        # oh-my-posh / starship. Without this the user had to manually click
        # Configure to get any visible effect — confusing because Install
        # downloaded everything but nothing changed in their shell.
        if ok and installed and tool_id in ("oh-my-posh", "starship"):
            try:
                # Find the theme combo this card uses
                combo_name = f"preset_{tool_id.replace('-','_')}"
                combo = self.findChild(QComboBox, combo_name)
                if combo is not None:
                    selected = combo.currentData() or combo.currentText().split("  —")[0].strip()
                else:
                    # Fallback defaults if combo somehow not found
                    selected = "jandedobbeleer" if tool_id == "oh-my-posh" else "Tokyo Night"
                preset_key = "theme" if tool_id == "oh-my-posh" else "preset"
                self._cli_log_append(f"⚙️ Auto-configuring {tool_id} with theme: {selected}")
                self._cli_worker_autocfg = CliToolWorker(
                    "configure", tool_id, {preset_key: selected}, parent=self
                )
                self._cli_worker_autocfg.progress.connect(self._cli_log_append)
                self._cli_worker_autocfg.finished.connect(
                    lambda _ok, _msg: self._cli_log_append(_msg + "\n   • Restart your terminal to see the new prompt")
                )
                self._cli_worker_autocfg.start()
            except Exception as _e:
                self._cli_log_append(f"⚠️ Auto-configure skipped: {_e}")

    def _install_nerd_font(self):
        from src.core.cli_tools_manager import CliToolWorker
        if not self.nerd_font_cb.isChecked():
            QMessageBox.information(self, tr("info"), tr("enable_the_font_checkbox_first_to"))
            return
        font_id   = self.nerd_font_combo.currentData()
        font_name = self.nerd_font_combo.currentText()
        # B181: cli_log may not be present
        if hasattr(self, "cli_log") and self.cli_log is not None:
            try:
                self.cli_log.clear()
            except Exception:
                pass
        self._cli_worker = CliToolWorker(
            "install_font", "font",
            {"font_id": font_id, "font_name": font_name},
            parent=self
        )
        self._cli_worker.progress.connect(self._cli_log_append)
        # F172: after the font installs successfully, offer to create a
        # terminal profile that uses it. Without this step, the prompt
        # icons render as boxes (□) because the user's default profile
        # still uses the old non-Nerd font.
        self._cli_worker.finished.connect(
            lambda ok, msg, fn=font_name: self._after_nerd_font_install(ok, msg, fn)
        )
        self._cli_worker.start()

    def _after_nerd_font_install(self, ok: bool, msg: str, font_name: str):
        """Called when Nerd Font installation finishes. On success, prompts
        the user to create a matching terminal profile (F172)."""
        self._cli_log_append(msg)
        if not ok:
            return
        try:
            from src.core.terminal_profile_setup import (
                detect_terminal, supported_terminals, create_nerd_font_profile,
            )
        except Exception as _ie:
            self._cli_log_append(f"⚠️ terminal_profile_setup unavailable: {_ie}")
            return

        # Nerd Font names usually have " Nerd Font" suffix when installed
        # via oh-my-posh / nerd-fonts release. Use the family the user picked.
        family = self._guess_nerd_font_family(font_name)

        terminal = detect_terminal()
        if terminal and terminal in supported_terminals():
            prompt = tr("msg.nerd_font_profile_prompt").format(
                family=family, terminal=terminal)
            reply = QMessageBox.question(self, tr("set_up_terminal_profile"), prompt,
                                         QMessageBox.Yes | QMessageBox.No,
                                         QMessageBox.Yes)
            if reply == QMessageBox.Yes:
                set_default = (QMessageBox.question(
                    self, tr("set_as_default_2"),
                    tr("make_venvstudio_posh_the_default_profile").format(terminal=terminal),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                ) == QMessageBox.Yes)
                ok2, msg2 = create_nerd_font_profile(
                    terminal=terminal,
                    font_family=family,
                    profile_name="VenvStudio Posh",
                    font_size=11,
                    set_default=set_default,
                )
                self._cli_log_append(msg2)
                QMessageBox.information(self, tr("terminal_profile"),
                                        msg2 if ok2 else f"❌ {msg2}")
        else:
            # Unknown / unsupported terminal — guide the user manually
            self._cli_log_append(
                f"ℹ️ Could not auto-detect a supported terminal. "
                f"Open your terminal preferences and set the font to: {family}"
            )

    def _guess_nerd_font_family(self, raw_name: str) -> str:
        """Convert a download/UI label like 'FiraCode' into the actual
        installed family name 'FiraCode Nerd Font'. Most nerd-fonts release
        zips install families with that exact suffix."""
        if not raw_name:
            return "Nerd Font"
        cleaned = raw_name.strip()
        # If user already typed "Foo Nerd Font", leave it alone
        if "nerd font" in cleaned.lower():
            return cleaned
        return f"{cleaned} Nerd Font"

    def _verify_pip_venv(self):
        """Check pip and venv for selected Python, offer to fix if missing."""
        import os, subprocess
        from src.utils.platform_utils import subprocess_args as sp_args, get_platform

        rows = self.python_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, tr("info"), tr("select_a_python_version_first"))
            return

        row = rows[0].row()
        version = self.python_table.item(row, 0).text()
        python_path = self.python_table.item(row, 1).text()
        is_windows = get_platform() == "windows"
        if is_windows:
            scripts_dir = os.path.join(os.path.dirname(python_path), "Scripts")
        else:
            # On Linux/macOS, python is already in /usr/bin or similar — no "bin" subdir
            scripts_dir = os.path.dirname(python_path)


        # ── pip check ──
        pip_version_str = ""
        pip_runnable = False
        try:
            result = off_ui(subprocess.run,
                [python_path, "-m", "pip", "--version"],
                **sp_args(capture_output=True, text=True, timeout=10)
            )
            if result.returncode == 0:
                pip_runnable = True
                pip_version_str = result.stdout.strip()
        except Exception:
            pass

        # ── venv check ──
        venv_available = False
        try:
            result = off_ui(subprocess.run,
                [python_path, "-c", "import venv; print(venv.__name__)"],
                **sp_args(capture_output=True, text=True, timeout=10)
            )
            if result.returncode == 0 and "venv" in result.stdout:
                venv_available = True
        except Exception:
            pass

        # Check if selected python is the system default (which python / which python3)
        scripts_in_path = False
        if is_windows:
            current_path = os.environ.get("PATH", "")
            path_sep = ";"
            scripts_in_path = scripts_dir.lower().rstrip("/\\") in [
                p.lower().rstrip("/\\") for p in current_path.split(path_sep)
            ]
        else:
            try:
                real_selected = os.path.realpath(python_path)
                default_in_path = False
                for cmd in ["python", "python3"]:
                    result = off_ui(subprocess.run,
                        ["which", cmd],
                        capture_output=True, timeout=5
                    , **subprocess_args(text=True))
                    if result.returncode == 0:
                        which_path = result.stdout.strip()
                        if os.path.realpath(which_path) == real_selected:
                            default_in_path = True
                            break
                scripts_in_path = default_in_path
            except Exception:
                pass

        pip_status = ("✅ " + tr("st.working") if pip_runnable
                      else "❌ " + tr("st.not_working"))
        venv_status = ("✅ " + tr("st.available") if venv_available
                       else "❌ " + tr("st.not_available"))
        path_status = ("✅ " + tr("st.yes") if scripts_in_path
                       else "⚠️ " + tr("st.not_in_session"))

        msg = tr("msg.python_check").format(
            version=version, path=python_path,
            pip=pip_status, venv=venv_status, scripts=path_status)
        if pip_runnable and pip_version_str:
            msg += "\n\n" + pip_version_str

        issues = []
        if not pip_runnable:
            issues.append(tr("msg.pip_not_working"))
        if not venv_available:
            if is_windows:
                issues.append(tr("msg.venv_missing_windows"))
            else:
                issues.append(tr("msg.venv_missing_unix"))
        if not scripts_in_path:
            issues.append(tr("msg.scripts_not_in_path"))

        if issues:
            msg += ("\n\n" + tr("msg.issues_found") + "\n"
                    + "\n".join("  * " + i for i in issues))
            fix_actions = []
            if not pip_runnable:
                fix_actions.append(tr("msg.fix_reinstall_pip"))
            if not venv_available and not is_windows:
                fix_actions.append(tr("msg.fix_install_venv"))

            if fix_actions:
                msg += "\n\n" + tr("msg.would_you_like_to_fix").format(
                    actions=", ".join(fix_actions))
                reply = QMessageBox.question(self, tr("pip_venv_status"), msg, QMessageBox.Yes | QMessageBox.No)
                if reply == QMessageBox.Yes:
                    if not pip_runnable:
                        self._fix_pip(python_path, version)
                    if not venv_available and not is_windows:
                        self._fix_venv()
            else:
                QMessageBox.warning(self, tr("pip_venv_status"), msg)
        else:
            QMessageBox.information(self, "✅ " + tr("pip_venv_ok"), msg)

    def _fix_venv(self):
        """Attempt to install python3-venv on Linux."""
        import subprocess, shutil
        if shutil.which("apt"):
            cmd = "sudo apt install -y python3-venv"
        elif shutil.which("pacman"):
            QMessageBox.information(self, "venv", tr("on_arch_venv_is_included_in"))
            return
        elif shutil.which("dnf"):
            cmd = "sudo dnf install -y python3-venv"
        else:
            QMessageBox.information(self, "venv", tr("please_install_python3_venv_using_your"))
            return
        try:
            subprocess.Popen(["sh", "-c", f"x-terminal-emulator -e '{cmd}' || xterm -e '{cmd}'"])
        except Exception as e:
            QMessageBox.warning(self, tr("venv_install"), tr("could_not_start_terminal_run_manually").format(e=e, cmd=cmd))

    def _fix_pip(self, python_path, version):
        """Reinstall pip for the given Python executable."""
        import subprocess
        from src.utils.platform_utils import subprocess_args as sp_args

        try:
            result = off_ui(subprocess.run,
                [python_path, "-m", "pip", "install", "--upgrade", "--force-reinstall", "pip"],
                **sp_args(capture_output=True, text=True, timeout=60)
            )
            if result.returncode == 0:
                QMessageBox.information(
                    self, tr("pip_fixed"),
                    ui_text("pip was reinstalled for Python {version}.\n\n"
                            "Open a new terminal and run: pip --version",
                            version=version)
                )
            else:
                err = result.stderr.strip() or result.stdout.strip()
                QMessageBox.critical(
                    self, tr("pip_fix_failed"),
                    ui_text("Could not reinstall pip.") + "\n\n" + err + "\n\n"
                    + ui_text("Try it yourself, as administrator:") + "\n"
                    '  "' + python_path + '" -m pip install --upgrade --force-reinstall pip'
                )
        except Exception as e:
            QMessageBox.critical(self, tr("error"), ui_text("Could not reinstall pip.") + "\n" + str(e))
        self._scan_pythons()

    def _set_python_default_unix(self, version, python_path, scope):
        """Set default Python on Linux/macOS using update-alternatives or symlinks."""
        import subprocess, shutil

        platform = get_platform()
        ver_short = ".".join(version.split(".")[:2])  # e.g. "3.12"
        ver_nodot = ver_short.replace(".", "")          # e.g. "312"

        if platform == "linux":
            # Use update-alternatives if available
            if shutil.which("update-alternatives"):
                priority = 100

                reply = QMessageBox.question(
                    self, tr("set_default_python"),
                    tr("register_python_as_system_default_python3").format(version=version, python_path=python_path, p2=ver_short.split('.')[-1], p3=python_path),
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply != QMessageBox.Yes:
                    return

                cmds = [
                    ["update-alternatives", "--install",
                     "/usr/bin/python3", "python3", python_path, str(priority)],
                    ["update-alternatives", "--install",
                     "/usr/bin/python", "python", python_path, str(priority)],
                    ["update-alternatives", "--set", "python3", python_path],
                    ["update-alternatives", "--set", "python", python_path],
                ]

                # N82 (Bayram, 2026-08-30): show what is about to run.
                #
                # update-alternatives changes which python the whole system
                # answers with -- among the most consequential things this
                # application does, and it was recorded nowhere. Both lines
                # are logged, since both are run.
                try:
                    from src.utils.logger import banner_command
                    for _c in cmds:
                        banner_command(
                            "sudo " + " ".join(_c),
                            context=f"Set default Python ({version})")
                except Exception:
                    pass

                success = True
                for cmd in cmds:
                    for sudo in [["pkexec"], ["sudo"]]:
                        try:
                            r = off_ui(subprocess.run,
                                sudo + cmd,
                                capture_output=True, timeout=30
                            , **subprocess_args(text=True))
                            if r.returncode == 0:
                                break
                        except (FileNotFoundError, subprocess.TimeoutExpired):
                            continue
                    else:
                        success = False
                        break

                if success:
                    QMessageBox.information(
                        self, "✅ " + tr("success"),
                        tr("python_set_as_system_default_verify").format(version=version)
                    )
                else:
                    QMessageBox.critical(
                        self, "❌ " + tr("failed"),
                        tr("could_not_set_default_python_try").format(python_path=python_path, p1=python_path)
                    )
            else:
                # No update-alternatives — create symlink in /usr/local/bin
                reply = QMessageBox.question(
                    self, tr("set_default_python"),
                    tr("create_symlinks_for_python_usr_local").format(version=version, python_path=python_path, p2=python_path),
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply != QMessageBox.Yes:
                    return

                script = (
                    f"ln -sf '{python_path}' /usr/local/bin/python3 && "
                    f"ln -sf '{python_path}' /usr/local/bin/python"
                )
                success = False
                for sudo in [["pkexec", "bash", "-c"], ["sudo", "bash", "-c"]]:
                    try:
                        r = off_ui(subprocess.run, sudo + [script], capture_output=True, timeout=30, **subprocess_args(text=True))
                        if r.returncode == 0:
                            success = True
                            break
                    except (FileNotFoundError, subprocess.TimeoutExpired):
                        continue

                if success:
                    QMessageBox.information(
                        self, "✅ " + tr("success"),
                        tr("symlinks_created_for_python_verify_python3").format(version=version)
                    )
                else:
                    QMessageBox.critical(
                        self, "❌ " + tr("failed"),
                        tr("could_not_create_symlinks_try_manually").format(python_path=python_path)
                    )

        elif platform == "macos":
            # macOS: symlink in /usr/local/bin
            reply = QMessageBox.question(
                self, tr("set_default_python"),
                tr("create_symlinks_for_python_usr_local").format(version=version, python_path=python_path, p2=python_path),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

            script = (
                f"ln -sf '{python_path}' /usr/local/bin/python3 && "
                f"ln -sf '{python_path}' /usr/local/bin/python"
            )
            try:
                r = off_ui(subprocess.run,
                    ["osascript", "-e",
                     f'do shell script "{script}" with administrator privileges'],
                    capture_output=True, timeout=60
                , **subprocess_args(text=True))
                if r.returncode == 0:
                    QMessageBox.information(
                        self, "✅ " + tr("success"),
                        tr("symlinks_created_for_python_verify_python3").format(version=version)
                    )
                else:
                    QMessageBox.critical(self, "❌ " + tr("failed"), tr("could_not_create_symlinks").format(stderr=r.stderr))
            except Exception as e:
                QMessageBox.critical(self, tr("error"), str(e))

    def _load_custom_terminals(self):
        """Load custom terminals from config into table."""
        terminals = self.config.get("custom_terminals", [])
        self.custom_term_table.setRowCount(0)
        for t in terminals:
            row = self.custom_term_table.rowCount()
            self.custom_term_table.insertRow(row)
            self.custom_term_table.setItem(row, 0, QTableWidgetItem(t.get("name", "")))
            self.custom_term_table.setItem(row, 1, QTableWidgetItem(t.get("command", "")))
            chk = QTableWidgetItem()
            chk.setCheckState(Qt.Checked if t.get("enabled", True) else Qt.Unchecked)
            self.custom_term_table.setItem(row, 2, chk)
            # Also add to terminal_combo if enabled
            if t.get("enabled", True):
                name = t.get("name", "")
                if self.terminal_combo.findData(f"custom:{name}") < 0:
                    self.terminal_combo.addItem(f"⚡ {name}", "custom:" + name)

    def _save_custom_terminals(self):
        """Save custom terminals from table to config."""
        terminals = []
        for row in range(self.custom_term_table.rowCount()):
            name = self.custom_term_table.item(row, 0).text() if self.custom_term_table.item(row, 0) else ""
            cmd = self.custom_term_table.item(row, 1).text() if self.custom_term_table.item(row, 1) else ""
            chk = self.custom_term_table.item(row, 2)
            enabled = chk.checkState() == Qt.Checked if chk else True
            if name and cmd:
                terminals.append({"name": name, "command": cmd, "enabled": enabled})
        self.config.set("custom_terminals", terminals)

    def _add_custom_terminal(self):
        """Add a new custom terminal."""
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("add_custom_terminal"))
        dialog.setMinimumWidth(480)
        layout = QFormLayout(dialog)

        name_edit = QLineEdit()
        name_edit.setPlaceholderText(tr("e_g_my_terminal"))
        cmd_edit = QLineEdit()
        cmd_edit.setPlaceholderText(tr("e_g_wt_d_path_cmd"))

        hint = QLabel(tr("variables_path_env_path_activate_activate"))
        hint.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")

        layout.addRow(tr("name_2") + ":", name_edit)
        layout.addRow(tr("command") + ":", cmd_edit)
        layout.addRow(hint)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dialog.accept)
        btns.rejected.connect(dialog.reject)
        layout.addRow(btns)

        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text().strip()
            cmd = cmd_edit.text().strip()
            if name and cmd:
                row = self.custom_term_table.rowCount()
                self.custom_term_table.insertRow(row)
                self.custom_term_table.setItem(row, 0, QTableWidgetItem(name))
                self.custom_term_table.setItem(row, 1, QTableWidgetItem(cmd))
                chk = QTableWidgetItem()
                chk.setCheckState(Qt.Checked)
                self.custom_term_table.setItem(row, 2, chk)
                # Add to combo
                self.terminal_combo.addItem(f"⚡ {name}", "custom:" + name)

    def _edit_custom_terminal(self):
        """Edit selected custom terminal."""
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit
        row = self.custom_term_table.currentRow()
        if row < 0:
            QMessageBox.information(self, tr("edit"), tr("please_select_a_terminal_to_edit"))
            return
        old_name = self.custom_term_table.item(row, 0).text()
        old_cmd = self.custom_term_table.item(row, 1).text()

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("edit_custom_terminal"))
        dialog.setMinimumWidth(480)
        layout = QFormLayout(dialog)

        name_edit = QLineEdit(old_name)
        cmd_edit = QLineEdit(old_cmd)
        hint = QLabel(tr("variables_path_env_path_activate_activate"))
        hint.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        layout.addRow(tr("name_2") + ":", name_edit)
        layout.addRow(tr("command") + ":", cmd_edit)
        layout.addRow(hint)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dialog.accept)
        btns.rejected.connect(dialog.reject)
        layout.addRow(btns)

        if dialog.exec() == QDialog.Accepted:
            new_name = name_edit.text().strip()
            new_cmd = cmd_edit.text().strip()
            if new_name and new_cmd:
                self.custom_term_table.setItem(row, 0, QTableWidgetItem(new_name))
                self.custom_term_table.setItem(row, 1, QTableWidgetItem(new_cmd))
                # Update combo
                idx = self.terminal_combo.findData(f"custom:{old_name}")
                if idx >= 0:
                    self.terminal_combo.setItemText(idx, f"⚡ {new_name}")
                    self.terminal_combo.setItemData(idx, f"custom:{new_name}")

    def _remove_custom_terminal(self):
        """Remove selected custom terminal."""
        row = self.custom_term_table.currentRow()
        if row < 0:
            QMessageBox.information(self, tr("remove_2"), tr("please_select_a_terminal_to_remove"))
            return
        name = self.custom_term_table.item(row, 0).text()
        reply = QMessageBox.question(self, tr("remove_terminal"),
            tr("remove").format(name=name), QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.custom_term_table.removeRow(row)
            idx = self.terminal_combo.findData(f"custom:{name}")
            if idx >= 0:
                self.terminal_combo.removeItem(idx)

    def _detect_terminals(self):
        """Scan for installed terminals on Linux, offer to install missing ones via pkexec."""
        import shutil

        ALL_TERMINALS = [
            ("GNOME Terminal", "gnome-terminal", "gnome-terminal"),
            ("Konsole", "konsole", "konsole"),
            ("Xfce4 Terminal", "xfce4-terminal", "xfce4-terminal"),
            ("Tilix", "tilix", "tilix"),
            ("Mate Terminal", "mate-terminal", "mate-terminal"),
            ("Alacritty", "alacritty", "alacritty"),
            ("Kitty", "kitty", "kitty"),
            ("xterm", "xterm", "xterm"),
        ]

        # Also add TERMINAL_APPS (WezTerm, Alacritty, Tabby, Ghostty, Hyper)
        try:
            from src.core.cli_tools_manager import TERMINAL_APPS, get_terminal_version
            import platform as _plat
            for tid, tdata in TERMINAL_APPS.items():
                ver = get_terminal_version(tid)
                if ver:
                    exe = tdata["check_cmd"][0]
                    # Avoid duplicates
                    if not any(d == tid for _, d, _ in ALL_TERMINALS):
                        ALL_TERMINALS.append((tdata["name"], tid, exe))
        except Exception:
            pass

        installed = [(label, data) for label, data, cmd in ALL_TERMINALS
                     if shutil.which(cmd) or (data in TERMINAL_APPS and get_terminal_version(data))]
        not_installed = [(label, data, cmd) for label, data, cmd in ALL_TERMINALS
                         if not shutil.which(cmd) and not (data in TERMINAL_APPS and get_terminal_version(data))]

        # Update dropdown — show only installed + System Default
        current_data = self.terminal_combo.currentData()
        self.terminal_combo.blockSignals(True)
        self.terminal_combo.clear()
        self.terminal_combo.addItem(tr("system_default"), "default")
        for label, data in installed:
            self.terminal_combo.addItem(f"✅ {label}", data)
        for label, data, _ in not_installed:
            self.terminal_combo.addItem("❌ " + tr("not_installed_2").format(label=label), data)
        # Restore selection
        idx = self.terminal_combo.findData(current_data)
        self.terminal_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.terminal_combo.blockSignals(False)

        if not installed:
            msg = tr("msg.no_supported_terminals")
        else:
            names = ", ".join(l for l, _ in installed)
            msg = tr("msg.found_list").format(names=names)

        if not not_installed:
            QMessageBox.information(self, tr("terminal_detection"),
                                    msg + tr("msg.all_terminals_installed"))
            return

        missing_names = "\n".join("  • " + l for l, _, _ in not_installed)
        reply = QMessageBox.question(
            self, tr("terminal_detection"),
            msg + tr("msg.not_installed_list").format(list=missing_names)
            + tr("msg.install_a_terminal"),
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        # Let user pick which one to install
        items = [l for l, _, _ in not_installed]
        from PySide6.QtWidgets import QInputDialog
        choice, ok = QInputDialog.getItem(
            self, "Install Terminal",
            "Select a terminal to install:",
            items, 0, False,
        )
        if not ok or not choice:
            return

        pkg = next((cmd for l, _, cmd in not_installed if l == choice), None)
        if not pkg:
            return

        # Try pkexec first, fallback to sudo
        import subprocess
        success = False
        for sudo_cmd in [["pkexec"], ["sudo"]]:
            try:
                result = off_ui(subprocess.run,
                    sudo_cmd + ["apt-get", "install", "-y", pkg],
                    capture_output=True, timeout=120,
                **subprocess_args(text=True))
                if result.returncode == 0:
                    success = True
                    break
            except (FileNotFoundError, subprocess.TimeoutExpired):
                continue

        if success:
            QMessageBox.information(
                self, "✅ " + tr("installed"),
                tr("installed_successfully_it_has_been_added").format(choice=choice),
            )
            self._detect_terminals()  # Refresh dropdown
        else:
            QMessageBox.critical(
                self, "❌ " + tr("failed"),
                tr("could_not_install_try_manually_sudo").format(choice=choice, pkg=pkg),
            )

    def _toggle_language(self, enabled):
        """Enable/disable language combo based on checkbox."""
        self.lang_combo.setEnabled(enabled)
