"""VenvStudio - Settings: EditorsMixin"""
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
from src.utils.i18n import tr, ui_text
from src.utils.platform_utils import fit_table_columns as _fit_cols
import os, subprocess, shutil
from pathlib import Path


class EditorsMixin:
    """Mixin for SettingsPage: Editor Integration section (VS Code, Cursor, Windsurf, Zed, PyCharm...)."""

    # ─────────────────────────────────────────────────────────────────────
    # UI section builders (moved from settings_page.py)
    # ─────────────────────────────────────────────────────────────────────

    def _setup_vscode_ui_section(self, layout):
        # ── 6. EDITOR INTEGRATION (VS Code, Cursor, Windsurf, Zed, PyCharm...) ──
        ed_group = QGroupBox("📝 " + tr("editor_integration"))
        ed_layout = QVBoxLayout()
        ed_layout.setSpacing(10)

        info = QLabel(
            tr("register_venvstudio_s_default_venv_folder")
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;"
        )
        ed_layout.addWidget(info)

        # Venv directory row: shows what will be registered
        dir_row = QHBoxLayout()
        dir_lbl = QLabel("📁 " + tr("venv_directory"))
        dir_lbl.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px; "
            f"border: none; padding: 0;"
        )
        dir_row.addWidget(dir_lbl)
        self._ed_venv_dir_lbl = QLabel(tr("detecting"))
        self._ed_venv_dir_lbl.setStyleSheet(
            f"color: {self._c()['accent']}; font-size: {self._c()['fs_small']}px; "
            f"border: none; padding: 0; "
            f"font-family: Consolas, monospace;"
        )
        dir_row.addWidget(self._ed_venv_dir_lbl, 1)
        refresh_btn = QPushButton("🔄")
        refresh_btn.setToolTip(tr("re_detect_installed_editors"))
        refresh_btn.setFixedWidth(36)
        refresh_btn.clicked.connect(self._refresh_editor_list)
        dir_row.addWidget(refresh_btn)

        reg_all_btn = QPushButton(tr("register_all_installed"))
        reg_all_btn.setObjectName("secondary")
        reg_all_btn.clicked.connect(self._register_all_editors)
        dir_row.addWidget(reg_all_btn)
        ed_layout.addLayout(dir_row)

        # Editor list table
        from src.gui.widgets import RowTable
        self._ed_table = RowTable()
        self._ed_table.setStyleSheet(self._table_style(12))
        self._ed_table.setColumnCount(6)
        # N45: "Default" sits next to the editor name, not out at the far
        # right. The fixed columns already came to 650px before it was added,
        # so a sixth one on the end fell off the edge of the panel — and the
        # answer to "which editor opens my files" belongs beside the name
        # anyway, not past two action buttons.
        self._ed_table.setHorizontalHeaderLabels(
            [tr("editor"), tr("default"), tr("status"), tr("current_path"), "", ""]
        )
        hdr = self._ed_table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.Fixed)
        self._ed_table.setColumnWidth(0, 150)
        hdr.setSectionResizeMode(1, QHeaderView.Fixed)
        # 140, not 120: at 120 the button rendered "Make Defau..." — a cell has
        # margins of its own, so the column has to be wider than the button.
        self._ed_table.setColumnWidth(1, 140)
        hdr.setSectionResizeMode(2, QHeaderView.Fixed)
        self._ed_table.setColumnWidth(2, 100)
        hdr.setSectionResizeMode(3, QHeaderView.Stretch)
        hdr.setSectionResizeMode(4, QHeaderView.Fixed)
        self._ed_table.setColumnWidth(4, 120)
        hdr.setSectionResizeMode(5, QHeaderView.Fixed)
        self._ed_table.setColumnWidth(5, 120)
        # B269: "Set Default" fits 140, "Varsayilan Yap" does not, and a
        # button in a cell is clipped by the COLUMN rather than by its own
        # minimum width -- which is why fit_button_width did not save it.
        _fit_cols(self._ed_table)
        self._ed_table.verticalHeader().setVisible(False)
        self._ed_table.verticalHeader().setDefaultSectionSize(42)
        self._ed_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._ed_table.setSelectionMode(QTableWidget.NoSelection)
        self._ed_table.setMinimumHeight(280)
        ed_layout.addWidget(self._ed_table)

        # Help line
        help_lbl = QLabel(
            tr("registering_writes_to_the_editor_s")
        )
        help_lbl.setWordWrap(True)
        help_lbl.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; "
            f"font-style: italic;"
        )
        ed_layout.addWidget(help_lbl)

        ed_group.setLayout(ed_layout)
        layout.addWidget(ed_group)

        # Initial population — deferred so base_dir is available
        from PySide6.QtCore import QTimer
        QTimer.singleShot(100, self._refresh_editor_list)

    # ─────────────────────────────────────────────────────────────────────
    # Editor integration — helpers
    # ─────────────────────────────────────────────────────────────────────

    def _get_editor_venv_dir(self) -> str:
        """Best-effort resolution of the current default venv directory.
        Tries multiple sources so this works even before VenvManager is ready.
        """
        # 1. config (most reliable — this is what Settings writes)
        try:
            if hasattr(self, "config") and self.config:
                base = self.config.get("default_path", "") or self.config.get("base_dir", "")
                if base:
                    import os
                    return os.path.expanduser(str(base))
        except Exception:
            pass
        # 2. VenvManager — may fail on first call; guard heavily
        try:
            from src.core.venv_manager import VenvManager
            vm = VenvManager()
            if getattr(vm, "base_dir", None):
                return str(vm.base_dir)
        except Exception:
            pass
        # 3. Reasonable default
        import os
        return os.path.expanduser("~/venv")

    def _refresh_editor_list(self):
        """Detect installed editors and fill the table."""
        try:
            from src.core.editor_integration import detect_editors, current_registered_path
        except Exception as e:
            self._ed_venv_dir_lbl.setText(tr("error_3").format(e=e))
            return

        editors = detect_editors()
        self._ed_table.setRowCount(len(editors))

        venv_dir = self._get_editor_venv_dir()
        self._ed_venv_dir_lbl.setText(venv_dir or f"({ui_text('not set')})")

        c = self._c()
        _default_id = ""
        try:
            if hasattr(self, "config") and self.config:
                _default_id = self.config.get("default_editor", "") or ""
        except Exception:
            _default_id = ""

        for row, ed in enumerate(editors):
            # Col 0: icon + name
            name_item = QTableWidgetItem(f"{ed.icon}  {ed.name}")
            self._ed_table.setItem(row, 0, name_item)

            # Col 1: default-editor marker (N45, Bayram 2026-08-27)
            #
            # "Open in Editor" used to take the first entry that resolved on
            # PATH, so on a machine with three editors the user had no say in
            # which one opened. Registering and opening are different questions
            # -- you may register every editor you own and still want files to
            # land in one of them.
            if ed.id == _default_id:
                def_lbl = QLabel("★️ " + tr("default"))
                def_lbl.setAlignment(Qt.AlignCenter)
                def_lbl.setStyleSheet(
                    f"color: {c['accent']}; font-weight: bold; border: none;")
                self._ed_table.setCellWidget(row, 1, def_lbl)
            else:
                # "Set Default" rather than "Make Default": same meaning, two
                # characters shorter, and it stops fighting the column width.
                def_btn = QPushButton(tr("set_default"))
                def_btn.setObjectName("secondary")
                def_btn.setMinimumWidth(124)
                def_btn.setEnabled(ed.installed)
                def_btn.setToolTip(
                    tr("hint.open_files_with").format(name=ed.name)
                    if ed.installed else
                    tr("hint.not_installed_name").format(name=ed.name))
                def_btn.clicked.connect(
                    lambda _=None, e=ed: self._set_default_editor(e))
                self._ed_table.setCellWidget(row, 1, def_btn)

            # Col 2: installed / not-found badge
            if ed.installed:
                status_item = QTableWidgetItem("● " + tr("st.installed"))
                status_item.setForeground(QColor(themed("#a6e3a1")))  # green
            else:
                status_item = QTableWidgetItem("○ " + tr("st.not_found"))
                status_item.setForeground(QColor(themed("#6c7086")))  # dim
            status_item.setTextAlignment(Qt.AlignCenter)
            self._ed_table.setItem(row, 2, status_item)

            # Col 3: current registered path (or "(not registered)")
            current = current_registered_path(ed) if ed.installed else None
            if current:
                path_item = QTableWidgetItem(current)
                path_item.setForeground(QColor(c["accent"]))
            else:
                path_item = QTableWidgetItem(
                    tr("st.not_registered") if ed.installed else ""
                )
                path_item.setForeground(QColor(c["fg_muted"]))
            self._ed_table.setItem(row, 3, path_item)

            # Col 4: Register button (disabled if editor not installed)
            reg_btn = QPushButton(tr("register"))
            reg_btn.setEnabled(ed.installed)
            reg_btn.setMinimumWidth(110)
            reg_btn.setToolTip(
                ed.note if ed.note else
                tr("hint.register_venv_dir_with").format(name=ed.name)
            )
            reg_btn.clicked.connect(lambda _=None, e=ed: self._register_editor(e))
            self._ed_table.setCellWidget(row, 4, reg_btn)

            # Col 5: Unregister button
            unreg_btn = QPushButton(tr("unregister_2"))
            unreg_btn.setEnabled(ed.installed and current is not None)
            unreg_btn.setObjectName("danger")
            unreg_btn.setMinimumWidth(110)
            unreg_btn.clicked.connect(lambda _=None, e=ed: self._unregister_editor(e))
            self._ed_table.setCellWidget(row, 5, unreg_btn)

        # The buttons exist only now, so the columns are measured again --
        # this is the pass that caught "initimi kaldir" (B269).
        _fit_cols(self._ed_table)

    def _register_editor(self, editor):
        """Register with one editor."""
        from src.core.editor_integration import register
        from PySide6.QtWidgets import QMessageBox
        from pathlib import Path
        import logging

        _lg = logging.getLogger("venvstudio.settings.editor")
        venv_dir = Path(self._get_editor_venv_dir())
        _lg.info(f"_register_editor: {editor.id} → {venv_dir}")

        # Create dir if it doesn't exist — editors need a real directory to scan
        if not venv_dir.exists():
            try:
                venv_dir.mkdir(parents=True, exist_ok=True)
                _lg.info(f"created venv dir: {venv_dir}")
            except Exception as e:
                QMessageBox.warning(
                    self, tr("failed_6").format(name=editor.name),
                    tr("venv_directory_doesn_t_exist_and").format(venv_dir=venv_dir, e=e)
                )
                return

        try:
            result = register(editor, venv_dir)
        except Exception as e:
            _lg.exception("register raised")
            QMessageBox.critical(
                self, tr("error_4").format(name=editor.name),
                f"{type(e).__name__}: {e}"
            )
            return

        _lg.info(f"register result: ok={result.ok} msg={result.message}")
        if result.ok:
            QMessageBox.information(self, tr("registered").format(name=editor.name), result.message)
        else:
            QMessageBox.warning(self, tr("failed_6").format(name=editor.name), result.message)
        self._refresh_editor_list()

    def _unregister_editor(self, editor):
        """Unregister from one editor, with confirmation."""
        from src.core.editor_integration import unregister
        from PySide6.QtWidgets import QMessageBox

        reply = QMessageBox.question(
            self,
            tr("unregister").format(name=editor.name),
            tr("remove_venvstudio_s_entries_from_settings").format(name=editor.name),
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            result = unregister(editor)
        except Exception as e:
            QMessageBox.critical(
                self, tr("error_4").format(name=editor.name),
                f"{type(e).__name__}: {e}"
            )
            return

        if result.ok:
            QMessageBox.information(self, tr("unregistered").format(name=editor.name), result.message)
        else:
            QMessageBox.warning(self, tr("failed_6").format(name=editor.name), result.message)
        self._refresh_editor_list()

    def _set_default_editor(self, editor):
        """Remember which editor VenvStudio should open files with."""
        from PySide6.QtWidgets import QMessageBox
        try:
            self.config.set("default_editor", editor.id)
            self.config.save()
            # B74: Learn's "Open in Editor" button now carries the editor's
            # NAME, and that name is cached -- resolving it scans PATH for
            # every known editor, 3.3 ms a time, once per snippet card.
            # Changing the default here is the one moment the cached answer
            # becomes wrong, so it is dropped here rather than left to expire
            # on restart. A stale label would say one editor and open
            # another, which is the whole thing B74 was about.
            try:
                from src.core.editor_integration import clear_editor_name_cache
                clear_editor_name_cache()
            except Exception:
                pass
        except Exception as e:
            QMessageBox.warning(
                self, tr("could_not_save_2"),
                tr("the_default_editor_setting_could_not").format(e=e))
            return
        self._refresh_editor_list()

    def _register_all_editors(self):
        """Bulk register with every installed editor."""
        from src.core.editor_integration import register_all
        from PySide6.QtWidgets import QMessageBox
        from pathlib import Path

        venv_dir = Path(self._get_editor_venv_dir())
        if not venv_dir.exists():
            try:
                venv_dir.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                QMessageBox.warning(
                    self, tr("venv_directory_error"),
                    tr("could_not_create").format(venv_dir=venv_dir, e=e)
                )
                return

        results = register_all(venv_dir)
        if not results:
            QMessageBox.information(
                self, tr("no_editors"),
                tr("no_supported_editors_detected_on_this")
            )
            return

        ok = [r for r in results if r.ok]
        fail = [r for r in results if not r.ok]
        msg_parts = []
        if ok:
            msg_parts.append(
                "Registered successfully:\n" +
                "\n".join(f"  ✓ {r.editor_id}: {r.message}" for r in ok)
            )
        if fail:
            msg_parts.append(
                "\nFailed:\n" +
                "\n".join(f"  ✗ {r.editor_id}: {r.message}" for r in fail)
            )
        QMessageBox.information(
            self, tr("register_all_results"), "\n".join(msg_parts)
        )
        self._refresh_editor_list()
