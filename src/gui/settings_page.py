"""
VenvStudio - Settings Page
Main SettingsPage class.
"""
from PySide6.QtWidgets import (
    QSizePolicy,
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
from src.utils.platform_utils import fit_button_width as _fit_w
from src.utils.constants import APP_NAME, APP_VERSION
from src.gui.flow_layout import FlowLayout
from src.gui.styles import plain
from src.utils.i18n import tr
from src.utils.platform_utils import fit_table_columns as _fit_cols
import os, subprocess, shutil
import sys
from pathlib import Path

# B71: NoScrollComboBox and LANGUAGES used to be DEFINED here as well as
# in settings_common.py -- byte-identical copies, so nothing had broken
# yet. settings_common.py's own docstring says it exists precisely so
# several mixins can share these; keeping a second copy in the class that
# imports those mixins defeats it. The copies are gone; this is the one
# definition now.
from .settings_common import NoScrollComboBox, LANGUAGES
from .settings_appearance import AppearanceMixin
from .settings_python import PythonMixin
from .settings_catalog import CatalogMixin
from .settings_advanced import AdvancedMixin
from .settings_toolchain import ToolchainMixin
# N45: EditorsMixin was never imported, so settings_editors.py had never
# run at all -- the copy of those methods further down this file was the
# only one anyone had ever seen.
from .settings_editors import EditorsMixin
from .settings_maintenance import MaintenanceMixin
from .settings_python_download import (
    _DownloadWorker, _UpdateCheckWorker, _FetchWorker, PythonDownloadDialog
)

"""
VenvStudio - Settings Page
Full settings panel: Language, Theme, Font, Python Management, Paths, General
"""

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

import os
from pathlib import Path
from src.gui.icon_font import plain

class _RefreshOnOpenComboBox(QComboBox):
    """ComboBox that rebuilds its items each time it is opened.

    The detected-Python table is populated asynchronously, so a combo built
    from it during setup can be empty or stale. Refilling on open keeps it
    correct without polling.
    """

    def __init__(self, refill, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self._refill = refill

    def wheelEvent(self, event):
        event.ignore()

    def showPopup(self):
        try:
            self._refill()
        except Exception:
            pass
        super().showPopup()






class SettingsPage(AppearanceMixin, PythonMixin, CatalogMixin, AdvancedMixin,
                   ToolchainMixin, EditorsMixin, MaintenanceMixin, QWidget):
    """Full settings page with all configuration options."""

    theme_changed = Signal(str)
    font_changed = Signal(str, int)
    language_changed = Signal(str)
    settings_saved = Signal()

    """Full settings page with all configuration options."""

    # Signals
    theme_changed = Signal(str)
    font_changed = Signal(str, int)
    language_changed = Signal(str)
    settings_saved = Signal()

    def _c(self) -> dict:
        """Return current theme color palette with font hierarchy."""
        from src.gui.styles import get_colors
        return get_colors(
            self.config.get("theme", "dark"),
            self.config.get("font_secondary_size", 13) or self.config.get("font_size", 13),
            self.config.get("font_primary_size", 22),
            self.config.get("font_tertiary_size", 11),
        )

    def _table_style(self, font_size=13):
        c = self._c()
        return (
            f"QTableWidget {{ background-color: {c['card']}; color: {c['fg']}; "
            f"gridline-color: {c['border']}; font-size: {font_size}px; }}"
            f"QTableWidget::item:selected {{ background-color: {c['active']}; color: {c['fg']}; }}"
            f"QTableWidget QLineEdit {{ background-color: {c['input_bg']}; color: {c['fg']}; "
            f"border: 2px solid {c['accent']}; padding: 2px 4px; font-size: {font_size}px; }}"
            f"QComboBox {{ background-color: {c['input_bg']}; color: {c['fg']}; "
            f"border: 1px solid {c['border']}; padding: 3px; font-size: {self._c()['fs_small']}px; }}"
            f"QHeaderView::section {{ background-color: {c['sidebar']}; color: {c['fg_muted']}; "
            f"border: none; border-bottom: 1px solid {c['border']}; padding: 4px; }}"
        )

    def _log_style(self):
        c = self._c()
        return (
            f"QTextEdit {{ background: {c['sidebar']}; color: {c['fg']}; "
            f"border: 1px solid {c['border']}; border-radius: 6px; "
            f"font-family: 'Cascadia Code', 'JetBrains Mono', monospace; font-size: {self._c()['fs_small']}px; }}"
        )

    def _frame_style(self):
        c = self._c()
        return (
            f"QFrame {{ background: {c['card']}; border: 1px solid {c['border']}; "
            f"border-radius: 8px; padding: 12px; }}"
        )

    def _refresh_styles(self):
        """Re-apply theme-dependent inline styles on every child widget.

        Strategy: don't keep a hardcoded list of widgets to update — that
        was the original B183 bug, where new widgets added later didn't
        get refreshed. Instead, sweep ALL descendants and rewrite any
        inline stylesheet that contains a stale theme colour from the
        previous palette.

        How it works:
        1. Build a map of OLD palette colours (recorded before this call)
           → NEW palette colours from `self._c()`.
        2. For each child widget, if its inline stylesheet contains an
           old colour, replace it with the new one in-place. The new
           stylesheet is then re-applied.
        3. Tables, log areas and frames also get their canonical style
           re-applied (they have helpers that read live colours).

        This keeps the maintenance burden at zero — adding a new card,
        button, combo or input never needs an update here as long as it
        uses ``self._c()`` for its colours.
        """
        try:
            from PySide6.QtWidgets import QFrame, QWidget, QTableWidget
            new_c = self._c()
            old_c = getattr(self, "_last_palette", None)

            # 1) Tables and the CLI log area — always refreshable via helpers
            tables = [
                ("builtin_cats_table", 12),
                ("custom_categories_list", 13),
                ("builtin_presets_table", 12),
                ("custom_presets_table", 13),
                ("custom_catalog_table", 13),
                ("custom_terminals_table", 13),
            ]
            for attr, size in tables:
                w = getattr(self, attr, None)
                if w is not None:
                    try:
                        w.setStyleSheet(self._table_style(size))
                    except RuntimeError:
                        pass
            if hasattr(self, "cli_log") and self.cli_log is not None:
                try:
                    self.cli_log.setStyleSheet(self._log_style())
                except RuntimeError:
                    pass

            # 2) Re-apply frame style on tracked CLI/pip cards
            for frame in getattr(self, "_theme_frames", []):
                try:
                    frame.setStyleSheet(self._frame_style())
                except RuntimeError:
                    pass

            # 3) Sweep — for every widget whose inline stylesheet contains
            #    an OLD palette colour, swap it for the NEW one. This
            #    handles QLabel, QPushButton, QComboBox, QLineEdit,
            #    QListWidget, QSpinBox, QGroupBox, QFrame, QCheckBox,
            #    QToolButton — anything Qt knows about.
            if old_c:
                # Build replacement map for actual colour-string occurrences
                # (skip non-colour keys like fs_base, fs_small, etc.)
                colour_keys = [k for k, v in old_c.items()
                               if isinstance(v, str) and v.startswith("#")]
                replacements = []
                for k in colour_keys:
                    old_v = old_c.get(k)
                    new_v = new_c.get(k)
                    if old_v and new_v and old_v != new_v:
                        replacements.append((old_v.lower(), new_v))
                        replacements.append((old_v.upper(), new_v))
                if replacements:
                    for w in self.findChildren(QWidget):
                        try:
                            ss = w.styleSheet()
                            if not ss:
                                continue
                            new_ss = ss
                            changed = False
                            for old_v, new_v in replacements:
                                if old_v in new_ss:
                                    new_ss = new_ss.replace(old_v, new_v)
                                    changed = True
                            if changed:
                                w.setStyleSheet(new_ss)
                        except RuntimeError:
                            pass  # widget deleted

            # 4) Remember current palette so the next switch knows what
            #    colours to swap out.
            self._last_palette = {k: v for k, v in new_c.items()
                                  if isinstance(v, str) and v.startswith("#")}
        except Exception:
            pass

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self._theme_frames = []  # CLI/pip card frame attribute names
        # B183: remember the palette currently in use so the *next* call to
        # _refresh_styles knows which colours to swap out of inline stylesheets.
        try:
            self._last_palette = {k: v for k, v in self._c().items()
                                  if isinstance(v, str) and v.startswith("#")}
        except Exception:
            self._last_palette = None
        self._setup_ui()
        self._load_current_settings()
        self._load_cache_settings()

    # ── Helper: ℹ️ info button ──────────────────────────────────────────────
    def _make_info_btn(self, tooltip: str):
        """Return a small ℹ️ QToolButton that shows a tooltip on hover/click."""
        from PySide6.QtWidgets import QToolButton
        from PySide6.QtCore import QSize
        btn = QToolButton()
        btn.setText("ℹ️")
        btn.setToolTip(tooltip)
        btn.setToolTipDuration(8000)
        btn.setFixedSize(QSize(26, 26))
        btn.setCursor(Qt.WhatsThisCursor)
        btn.setStyleSheet(
            f"QToolButton {{ border: none; background: transparent; "
            f"font-size: {self._c()['fs_small']}px; }}"
            f"QToolButton:hover {{ background: {self._c()['border']}; border-radius: 4px; }}"
        )
        # Also show a QMessageBox on click for accessibility
        btn.clicked.connect(lambda: __import__('PySide6.QtWidgets', fromlist=['QToolTip']).QToolTip.showText(
            btn.mapToGlobal(btn.rect().bottomLeft()), tooltip, btn, btn.rect(), 6000
        ))
        return btn

    def _make_section_reset_btn(self, label: str, callback):
        """Return a small 'Reset' QPushButton for a settings section."""
        btn = QPushButton(f"↩️ {label}")
        btn.setObjectName("secondary")
        btn.setToolTip(tr("reset_to_defaults").format(p0=label.lower()))
        btn.clicked.connect(callback)
        return btn

    def _make_group_title_row(self, icon_title: str, tooltip: str, reset_label: str = None, reset_fn=None):
        """
        Returns (outer_widget, inner_layout) — a QWidget with a horizontal
        header row (icon+title | stretch | ℹ️ [Reset]) to place above a section.
        The outer_widget should be added to the scroll layout; then add the
        QGroupBox immediately after.
        """
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)

        title_lbl = QLabel(icon_title)
        title_lbl.setStyleSheet(
            f"font-size: {self._c()['fs_base']}px; font-weight: bold; color: {self._c()['fg']};"
        )
        row.addWidget(title_lbl)
        row.addStretch()

        info_btn = self._make_info_btn(tooltip)
        row.addWidget(info_btn)

        if reset_label and reset_fn:
            reset_btn = self._make_section_reset_btn(reset_label, reset_fn)
            row.addWidget(reset_btn)

        wrapper = QWidget()
        wrapper.setProperty("section", icon_title)
        wrapper.setLayout(row)
        wrapper.setContentsMargins(0, 4, 0, 0)
        return wrapper



    def _setup_ui(self):
        # Scrollable content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        self._setup_appearance_section(layout)
        self._setup_language_section(layout)
        self._setup_python_ui_section(layout)
        self._setup_toolchain_ui_section(layout)
        self._setup_cliops_section(layout)
        self._setup_vscode_ui_section(layout)
        self._setup_catalog_ui_section(layout)
        self._setup_maintenance_section(layout)
        self._setup_diagnostics_section(layout)
        self._setup_general_section(layout)
        self._setup_launch_section(layout)

        scroll.setWidget(container)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # ── SAVE / RESET BUTTONS (scroll dışında, üstte sabit) ──
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(24, 14, 24, 14)
        btn_layout.setSpacing(10)

        title = QLabel(tr("settings_title"))
        title.setObjectName("header")
        title.setToolTip(tr("customize_venvstudio"))
        btn_layout.addWidget(title)
        btn_layout.addStretch()

        reset_all_btn = QPushButton(tr("reset_defaults"))
        reset_all_btn.setObjectName("danger")
        reset_all_btn.setFixedHeight(36)
        reset_all_btn.clicked.connect(self._reset_all)
        btn_layout.addWidget(reset_all_btn)

        save_btn = QPushButton(plain(f"💾 {tr('save_settings')}"))
        save_btn.setObjectName("primary")
        save_btn.setFixedHeight(36)
        save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(save_btn)

        main_layout.addLayout(btn_layout)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background-color: {self._c()['border']}; max-height: 1px;")
        main_layout.addWidget(sep)

        # F65: the page is five screens long and had nothing but a scroll bar
        # to say what is on it.
        self._scroll = scroll
        self._sections = self._find_sections(layout)
        self.section_list = QListWidget()
        self.section_list.setObjectName("sections")
        self.section_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.section_list.setTextElideMode(Qt.ElideRight)
        for name, _widget in self._sections:
            self.section_list.addItem(name)
            self.section_list.item(self.section_list.count() - 1).setToolTip(name)
        self.section_list.setFixedWidth(max(170, min(
            250, self.section_list.sizeHintForColumn(0) + 40)))
        self.section_list.currentRowChanged.connect(self._on_section_picked)
        scroll.verticalScrollBar().valueChanged.connect(self._follow_scroll)
        self._show_row(0)

        body = QHBoxLayout()
        body.setSpacing(0)
        body.addWidget(self.section_list)
        body.addWidget(scroll, 1)
        main_layout.addLayout(body, 1)

    @staticmethod
    def _find_sections(layout) -> list:
        """(name, widget) for each part of the page, top to bottom."""
        found = []
        for i in range(layout.count()):
            widget = layout.itemAt(i).widget()
            if widget is None:
                continue
            name = widget.property("section") or (
                widget.title() if isinstance(widget, QGroupBox) else "")
            if name:
                found.append((name, widget))
        # A heading row followed by a box that repeats it is one section.
        return [s for i, s in enumerate(found) if i == 0 or s[0] != found[i - 1][0]]

    def resizeEvent(self, event):
        """The list of sections gives way before the page scrolls sideways."""
        super().resizeEvent(event)
        need = self._scroll.widget().minimumSizeHint().width() + 14
        self.section_list.setVisible(
            self.width() - self.section_list.width() >= need)

    def sections(self) -> list:
        from src.gui.palette import _bare
        return [(_bare(name), widget) for name, widget in self._sections]

    def _show_row(self, row: int) -> None:
        self.section_list.blockSignals(True)
        self.section_list.setCurrentRow(row)
        self.section_list.blockSignals(False)

    def _on_section_picked(self, row: int) -> None:
        if 0 <= row < len(self._sections):
            self.show_section(self._sections[row][1])

    def show_section(self, widget) -> None:
        """Scroll so that this section is at the top."""
        self._scroll.widget().adjustSize()
        bar = self._scroll.verticalScrollBar()
        bar.blockSignals(True)
        bar.setValue(max(0, widget.y() - 16))
        bar.blockSignals(False)
        self._scroll.widget().move(self._scroll.widget().x(), -bar.value())
        for row, (_name, other) in enumerate(self._sections):
            if other is widget:
                self._show_row(row)

    def _follow_scroll(self, value: int) -> None:
        """Mark the section being read."""
        bar = self._scroll.verticalScrollBar()
        if value >= bar.maximum() > 0:
            self._show_row(len(self._sections) - 1)
            return
        row = 0
        for i, (_name, widget) in enumerate(self._sections):
            if widget.y() <= value + 80:
                row = i
        self._show_row(row)

    # ── CLI/TUI Tools helpers ─────────────────────────────────────────────────

    def _setup_appearance_section(self, layout):
        # ── 1. APPEARANCE ──
        layout.addWidget(self._make_group_title_row(
            f"🎨 {tr('appearance')}",
            tr("settings_appearance_desc"),
            tr("reset_appearance"), self._reset_appearance,
        ))
        appearance_group = QGroupBox()
        appearance_layout = QVBoxLayout()
        appearance_layout.setSpacing(10)
        appearance_layout.setContentsMargins(8, 8, 8, 8)

        # B269: 110 was measured against the English labels. "Interface and
        # Menus" fits; the Turkish "Arayuz ve Menuler" is 135 pixels wide and
        # was cut. The number stays as a FLOOR -- it is what keeps the rows
        # aligned -- and the widest label in THIS language raises it.
        LABEL_W = 110  # fixed label width for alignment
        try:
            _fm = self.fontMetrics()
            _labels = [tr("theme"), tr("spacing"),
                       tr("font_headings") + ":", tr("font_ui") + ":",
                       tr("font_details") + ":"]
            LABEL_W = max([LABEL_W] + [_fm.horizontalAdvance(_s) + 14
                                       for _s in _labels])
        except Exception:
            pass
        ROW_H   = 32   # fixed height for all row widgets

        def _make_row(label_text, widget_layout):
            """Create a labeled row without QFormLayout (no platform divider line)."""
            row_w = QWidget()
            row_h = QHBoxLayout(row_w)
            row_h.setContentsMargins(0, 0, 0, 0)
            row_h.setSpacing(8)
            lbl = QLabel(label_text)
            lbl.setFixedWidth(LABEL_W)
            lbl.setFixedHeight(ROW_H)
            lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            lbl.setStyleSheet(f"color: {self._c()['fg']}; font-size: {self._c()['fs_base']}px;")
            row_h.addWidget(lbl)
            row_h.addLayout(widget_layout)
            return row_w

        # Theme row
        theme_row = QHBoxLayout()
        theme_row.setSpacing(6)
        self.theme_cb = QCheckBox()
        self.theme_cb.setChecked(False)
        self.theme_cb.setFixedHeight(ROW_H)
        self.theme_cb.toggled.connect(lambda on: self._on_theme_cb_toggled(on))
        theme_row.addWidget(self.theme_cb)
        self.theme_combo = NoScrollComboBox()
        self.theme_combo.setFixedHeight(ROW_H)
        from src.gui.styles import THEME_OPTIONS, theme_label
        for theme_id, _english in THEME_OPTIONS:
            self.theme_combo.addItem(theme_label(theme_id), theme_id)
        self.theme_combo.setEnabled(False)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_live_preview)
        theme_row.addWidget(self.theme_combo, 1)
        # F55: the fourteen built-in themes are somebody else's taste.
        self.theme_edit_btn = QPushButton("🎛️  " + tr("customise"))
        self.theme_edit_btn.setObjectName("secondary")
        self.theme_edit_btn.setFixedHeight(ROW_H)
        self.theme_edit_btn.setToolTip(
            tr("start_from_any_theme_and_change"))
        self.theme_edit_btn.clicked.connect(self._open_theme_editor)
        theme_row.addWidget(self.theme_edit_btn)
        appearance_layout.addWidget(_make_row(tr("theme"), theme_row))

        # F55: density. Deliberately next to the theme and above the font
        # controls, because it is the other half of "how much fits on
        # screen" and people look for it here.
        _dens_row = QHBoxLayout()
        _dens_row.setSpacing(6)
        self.density_combo = NoScrollComboBox()
        self.density_combo.setFixedHeight(ROW_H)
        from src.gui.styles import DENSITY_OPTIONS
        for _did, _dlabel in DENSITY_OPTIONS:
            self.density_combo.addItem(tr("dens." + _did), _did)
        self.density_combo.setToolTip(
            tr("how_much_space_around_rows_buttons"))
        self.density_combo.currentIndexChanged.connect(self._on_density_changed)
        _dens_row.addWidget(self.density_combo, 1)
        appearance_layout.addWidget(_make_row(tr("spacing"), _dens_row))

        # ── 3-Level Font System ──
        # The label and the hint are built here and handed to _make_row()
        # further down, which is why extract.py did not see them: they go
        # through the dictionaries by name instead. N29 phase 2b.
        font_levels = [
            ("primary",   tr("font_headings"), tr("font_headings_hint"),  22),
            ("secondary", tr("font_ui"),       tr("font_ui_hint"),        13),
            ("tertiary",  tr("font_details"),  tr("font_details_hint"),   11),
        ]
        for level_id, label, hint, default_size in font_levels:
            row = QHBoxLayout()
            row.setSpacing(6)
            row.setContentsMargins(0, 0, 0, 0)

            cb = QCheckBox()
            cb.setChecked(False)
            cb.setFixedHeight(ROW_H)
            cb.setFixedWidth(24)
            row.addWidget(cb)

            font_combo = QFontComboBox()
            font_combo.setEnabled(False)
            font_combo.setFocusPolicy(Qt.StrongFocus)
            font_combo.setFixedHeight(ROW_H)
            cb.toggled.connect(font_combo.setEnabled)
            row.addWidget(font_combo, 1)

            size_spin = QSpinBox()
            size_spin.setRange(8, 48)
            size_spin.setValue(default_size)
            size_spin.setSuffix(" px")
            size_spin.setEnabled(False)
            size_spin.setFixedWidth(75)
            size_spin.setFixedHeight(ROW_H)
            cb.toggled.connect(size_spin.setEnabled)
            row.addWidget(size_spin)

            hint_lbl = QLabel(hint)
            hint_lbl.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; font-style: italic;")
            hint_lbl.setFixedHeight(ROW_H)
            hint_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            hint_lbl.setToolTip(hint)
            hint_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            row.addWidget(hint_lbl, 1)

            setattr(self, f"font_{level_id}_cb", cb)
            setattr(self, f"font_{level_id}_combo", font_combo)
            setattr(self, f"font_{level_id}_size", size_spin)

            appearance_layout.addWidget(_make_row(label + ":", row))

        # Reset Fonts button
        reset_row = QHBoxLayout()
        reset_font_btn = QPushButton("↩️ " + tr("reset_fonts_to_default"))
        reset_font_btn.setObjectName("secondary")
        reset_font_btn.setToolTip(tr("reset_all_font_settings_to_system"))
        reset_font_btn.clicked.connect(self._reset_fonts)
        reset_row.addWidget(reset_font_btn)
        reset_row.addStretch()
        appearance_layout.addLayout(reset_row)

        # UI Scale info
        scale_label = QLabel(tr("ui_scaling_follows_your_system_display"))
        scale_label.setWordWrap(True)
        scale_label.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        appearance_layout.addWidget(scale_label)

        appearance_group.setLayout(appearance_layout)
        layout.addWidget(appearance_group)


    def _setup_language_section(self, layout):
        # ── 2. LANGUAGE ──
        layout.addWidget(self._make_group_title_row(
            f"🌍 {tr('language')}",
            tr("settings_language_desc"),
            tr("reset_language"), self._reset_language,
        ))
        lang_group = QGroupBox()
        lang_layout = QFormLayout()
        lang_layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
        lang_layout.setSpacing(12)

        lang_row = QHBoxLayout()
        self.lang_enabled_cb = QCheckBox()
        self.lang_enabled_cb.setChecked(False)
        self.lang_enabled_cb.toggled.connect(self._toggle_language)
        lang_row.addWidget(self.lang_enabled_cb)

        self.lang_combo = NoScrollComboBox()
        for code, name in LANGUAGES.items():
            self.lang_combo.addItem(f"{name}", code)
        self.lang_combo.setEnabled(False)
        lang_row.addWidget(self.lang_combo, 1)

        lang_layout.addRow(f"{tr('interface_language')}", lang_row)

        lang_note = QLabel(tr("language_note"))
        lang_note.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        lang_layout.addRow("", lang_note)

        lang_group.setLayout(lang_layout)
        layout.addWidget(lang_group)


    def _setup_python_ui_section(self, layout):
        # ── 3. PYTHON VERSIONS ──
        layout.addWidget(self._make_group_title_row(
            f"🐍 {tr('python_versions')}",
            tr("settings_python_desc"),
        ))
        python_group = QGroupBox()
        python_layout = QVBoxLayout()
        python_layout.setSpacing(12)

        python_info = QLabel(tr("python_info"))
        python_info.setWordWrap(True)
        python_info.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        python_layout.addWidget(python_info)

        # Python versions table
        from src.gui.widgets import RowTable
        self.python_table = RowTable()
        self.python_table.setColumnCount(3)
        self.python_table.setHorizontalHeaderLabels([tr("version"), tr("path"), tr("source")])
        self.python_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.python_table.setColumnWidth(0, 100)
        self.python_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.python_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Fixed)
        self.python_table.setColumnWidth(2, 130)
        _fit_cols(self.python_table)  # B269
        self.python_table.verticalHeader().setVisible(False)
        self.python_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.python_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.python_table.setSelectionMode(QTableWidget.SingleSelection)
        self.python_table.setMaximumHeight(180)
        self.python_table.setTextElideMode(Qt.ElideMiddle)
        self.python_table.setWordWrap(False)
        python_layout.addWidget(self.python_table)

        # Python action buttons
        # B262: wraps. As one row this asked for 1,211 px, and Settings was
        # cut off on the right in any window narrower than that.
        py_btn_layout = FlowLayout()

        download_py_btn = QPushButton("⬇️ " + tr("download_python"))
        download_py_btn.setObjectName("secondary")
        download_py_btn.setToolTip(tr("download_standalone_python_from_python_build"))
        download_py_btn.clicked.connect(self._download_python)
        py_btn_layout.addWidget(download_py_btn)

        scan_btn = QPushButton(f"🔍 {tr('scan_system')}")
        scan_btn.setObjectName("secondary")
        scan_btn.clicked.connect(self._scan_pythons)
        py_btn_layout.addWidget(scan_btn)

        add_py_btn = QPushButton(f"+ {tr('add_custom_path')}")
        add_py_btn.setObjectName("secondary")
        add_py_btn.clicked.connect(self._add_custom_python)
        py_btn_layout.addWidget(add_py_btn)

        remove_py_btn = QPushButton(tr("remove_selected"))
        remove_py_btn.setObjectName("danger")
        remove_py_btn.clicked.connect(self._remove_custom_python)
        py_btn_layout.addWidget(remove_py_btn)

        set_user_btn = QPushButton("👤 " + tr("set_user_default"))
        set_user_btn.setObjectName("secondary")
        set_user_btn.setToolTip(tr("add_selected_python_to_user_path"))
        set_user_btn.clicked.connect(lambda: self._set_python_default("user"))
        py_btn_layout.addWidget(set_user_btn)

        set_system_btn = QPushButton("🖥️ " + tr("set_system_default"))
        set_system_btn.setObjectName("secondary")
        set_system_btn.setToolTip(tr("add_selected_python_to_system_path"))
        set_system_btn.clicked.connect(lambda: self._set_python_default("system"))
        py_btn_layout.addWidget(set_system_btn)

        verify_btn = QPushButton(plain("🔍 " + tr("verify_pip_venv")))
        verify_btn.setObjectName("secondary")
        verify_btn.setToolTip(tr("check_if_pip_and_venv_are"))
        verify_btn.clicked.connect(self._verify_pip_venv)
        py_btn_layout.addWidget(verify_btn)

        python_layout.addLayout(py_btn_layout)

        # Default Python
        default_py_layout = QHBoxLayout()
        default_py_label = QLabel(f"{tr('default_python')}")
        default_py_layout.addWidget(default_py_label)

        self.default_py_cb = QCheckBox()
        self.default_py_cb.setChecked(False)
        self.default_py_cb.toggled.connect(lambda on: self.default_python_combo.setEnabled(on))
        default_py_layout.addWidget(self.default_py_cb)

        self.default_python_combo = NoScrollComboBox()
        self.default_python_combo.addItem(tr("system_default"), "")
        self.default_python_combo.setEnabled(False)
        default_py_layout.addWidget(self.default_python_combo, 1)
        python_layout.addLayout(default_py_layout)

        python_group.setLayout(python_layout)
        layout.addWidget(python_group)

        # ── 4. PATHS ──
        layout.addWidget(self._make_group_title_row(
            f"📂 {tr('paths')}",
            tr("settings_paths_desc"),
        ))
        paths_group = QGroupBox()
        paths_layout = QFormLayout()
        paths_layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
        paths_layout.setSpacing(12)

        # Venv base dir
        venv_dir_layout = QHBoxLayout()
        self.venv_dir_input = QLineEdit()
        self.venv_dir_input.setReadOnly(True)
        venv_dir_layout.addWidget(self.venv_dir_input, 1)

        browse_btn = QPushButton(tr("browse_3"))
        browse_btn.setObjectName("secondary")
        _fit_w(browse_btn, 100)
        browse_btn.clicked.connect(self._browse_venv_dir)
        venv_dir_layout.addWidget(browse_btn)

        reset_dir_btn = QPushButton(tr("reset"))
        reset_dir_btn.setObjectName("secondary")
        _fit_w(reset_dir_btn, 70)
        reset_dir_btn.clicked.connect(self._reset_venv_dir)
        venv_dir_layout.addWidget(reset_dir_btn)

        paths_layout.addRow(tr("environment_directory") + ":", venv_dir_layout)

        path_info = QLabel(tr("all_new_virtual_environments_will_be"))
        path_info.setWordWrap(True)
        path_info.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        paths_layout.addRow("", path_info)

        # ── Shared Package Cache ──────────────────────────────────────────────
        from src.utils.constants import DEFAULT_SHARED_CACHE_DIR

        _cache_header = QHBoxLayout()
        self.shared_cache_cb = QCheckBox(tr("enable_shared_package_cache_pip_uv"))
        self.shared_cache_cb.setToolTip(
            tr("when_enabled_pip_and_uv_will")
        )
        _cache_header.addWidget(self.shared_cache_cb)
        _cache_header.addStretch()
        paths_layout.addRow(_cache_header)

        _cache_path_layout = QHBoxLayout()
        self.shared_cache_input = QLineEdit()
        self.shared_cache_input.setPlaceholderText(DEFAULT_SHARED_CACHE_DIR)
        self.shared_cache_input.setReadOnly(True)
        self.shared_cache_input.setEnabled(False)
        _cache_path_layout.addWidget(self.shared_cache_input, 1)

        self._cache_browse_btn = QPushButton(tr("browse_3"))
        self._cache_browse_btn.setObjectName("secondary")
        _fit_w(self._cache_browse_btn, 100)
        self._cache_browse_btn.setEnabled(False)
        self._cache_browse_btn.clicked.connect(self._browse_cache_dir)
        _cache_path_layout.addWidget(self._cache_browse_btn)

        self._cache_reset_btn = QPushButton(tr("reset"))
        self._cache_reset_btn.setObjectName("secondary")
        _fit_w(self._cache_reset_btn, 70)
        self._cache_reset_btn.setEnabled(False)
        self._cache_reset_btn.clicked.connect(self._reset_cache_dir)
        _cache_path_layout.addWidget(self._cache_reset_btn)

        self._cache_clear_btn = QPushButton(tr("clear_cache"))
        self._cache_clear_btn.setObjectName("danger")
        _fit_w(self._cache_clear_btn, 130)
        self._cache_clear_btn.setEnabled(False)
        self._cache_clear_btn.setToolTip(tr("delete_all_cached_packages_from_the"))
        self._cache_clear_btn.clicked.connect(self._clear_cache_dir)
        _cache_path_layout.addWidget(self._cache_clear_btn)

        paths_layout.addRow(tr("cache_directory") + ":", _cache_path_layout)

        _cache_note = QLabel(
            tr("shared_cache_speeds_up_repeated_installs")
        )
        _cache_note.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        _cache_note.setWordWrap(True)
        paths_layout.addRow("", _cache_note)

        # Toggle enables/disables cache path controls
        self.shared_cache_cb.toggled.connect(self._on_shared_cache_toggled)

        # ── pipx default Python ──────────────────────────────────────
        _pipx_py_layout = QHBoxLayout()

        # Guard checkbox, same pattern as "Default Python for new
        # environments": scrolling through Settings with the wheel could
        # otherwise land on a combo and silently change its value. The combo
        # stays disabled until the checkbox is ticked.
        self.pipx_py_cb = QCheckBox()
        self.pipx_py_cb.setChecked(False)
        self.pipx_py_cb.setToolTip(
            tr("tick_to_change_the_pipx_interpreter")
        )
        self.pipx_py_cb.toggled.connect(
            lambda on: self.pipx_python_combo.setEnabled(on))
        _pipx_py_layout.addWidget(self.pipx_py_cb)
        _pipx_py_layout.addWidget(QLabel(tr("pipx_python")))

        self.pipx_python_combo = _RefreshOnOpenComboBox(
            lambda: self._load_pipx_python_choices())
        self.pipx_python_combo.setEnabled(False)
        self.pipx_python_combo.addItem(tr("system_default_2"), "")
        self.pipx_python_combo.setToolTip(
            tr("python_used_when_pipx_installs_an")
        )
        self.pipx_python_combo.currentIndexChanged.connect(
            self._on_pipx_python_changed)
        _pipx_py_layout.addWidget(self.pipx_python_combo, 1)
        # Single-argument addRow so the guard checkbox sits in the far
        # left column, lining up with "Enable shared package cache" and the
        # Nerd Fonts / CLI-TUI rows rather than floating mid-row.
        paths_layout.addRow(_pipx_py_layout)

        _pipx_py_note = QLabel(
            tr("applies_to_apps_installed_into_the")
        )
        _pipx_py_note.setStyleSheet(
            f"color: {self._c()['fg_muted']}; "
            f"font-size: {self._c()['fs_tiny']}px;"
        )
        _pipx_py_note.setWordWrap(True)
        paths_layout.addRow("", _pipx_py_note)

        self._load_pipx_python_choices()

        # ── Conda Channels (B38) ────────────────────
        # Above the mirrors on purpose: a channel is WHICH repository to
        # look in, a mirror is only which copy of conda-forge to fetch it
        # from. Reading them in the other order makes the mirror list look
        # like the thing that decides what is available, which it is not.
        _chan_label = QLabel(tr("cnd.channels"))
        # B269 again: a QFormLayout sizes its label column from the
        # widest label it already has, so a longer translation of a
        # NEW label is simply cut off. Measured headless: "Conda
        # channels" needed 92 px and was given 80. Both labels ask
        # for the width their own text needs.
        for _lbl in (_chan_label,):
            _lbl.setMinimumWidth(
                _lbl.fontMetrics().horizontalAdvance(_lbl.text()) + 10)
        _chan_box = QVBoxLayout()

        self.conda_channel_list = QListWidget()
        self.conda_channel_list.setFixedHeight(110)
        self.conda_channel_list.setToolTip(tr("cnd.channels_tip"))
        _chan_box.addWidget(self.conda_channel_list)

        _chan_btns = FlowLayout()
        for _txt, _w, _fn, _obj in (
            (tr("add") + "...", 110, self._add_conda_channel, "secondary"),
            (tr("move_up"), 110, self._move_conda_channel_up, "secondary"),
            (tr("move_down"), 120, self._move_conda_channel_down, "secondary"),
            (tr("remove_2"), 110, self._remove_conda_channel, "secondary"),
            (tr("defaults"), 110, self._reset_conda_channels, "secondary"),
        ):
            _b = QPushButton(_txt)
            _b.setObjectName(_obj)
            _fit_w(_b, _w)
            _b.clicked.connect(_fn)
            _chan_btns.addWidget(_b)
        _chan_box.addLayout(_chan_btns)

        paths_layout.addRow(_chan_label, _chan_box)

        _chan_note = QLabel(tr("cnd.channels_note"))
        _chan_note.setStyleSheet(
            f"color: {self._c()['fg_muted']}; "
            f"font-size: {self._c()['fs_tiny']}px;"
        )
        _chan_note.setWordWrap(True)
        paths_layout.addRow("", _chan_note)

        self._load_conda_channels()

        # ── Conda Mirrors ───────────────────────────────────────────────
        _mirror_label = QLabel(tr("conda_mirrors"))
        _mirror_label.setMinimumWidth(
            _mirror_label.fontMetrics().horizontalAdvance(
                _mirror_label.text()) + 10)
        _mirror_box = QVBoxLayout()

        self.conda_mirror_list = QListWidget()
        self.conda_mirror_list.setFixedHeight(120)
        self.conda_mirror_list.setToolTip(
            tr("conda_forge_mirrors_tried_top_to")
        )
        _mirror_box.addWidget(self.conda_mirror_list)

        _mirror_btns = FlowLayout()
        for _txt, _w, _fn, _obj in (
            (tr("add") + "...", 110, self._add_conda_mirror, "secondary"),
            (tr("move_up"), 110, self._move_conda_mirror_up, "secondary"),
            (tr("move_down"), 120, self._move_conda_mirror_down, "secondary"),
            (tr("remove_2"), 110, self._remove_conda_mirror, "secondary"),
            (tr("defaults"), 110, self._reset_conda_mirrors, "secondary"),
        ):
            _b = QPushButton(_txt)
            _b.setObjectName(_obj)
            # Keep the row even, but never below what the label needs.
            _fit_w(_b, _w)
            _b.clicked.connect(_fn)
            _mirror_btns.addWidget(_b)
        _mirror_box.addLayout(_mirror_btns)

        paths_layout.addRow(_mirror_label, _mirror_box)

        _mirror_note = QLabel(
            tr("used_for_conda_environments_only_tried")
        )
        _mirror_note.setStyleSheet(
            f"color: {self._c()['fg_muted']}; "
            f"font-size: {self._c()['fs_tiny']}px;"
        )
        _mirror_note.setWordWrap(True)
        paths_layout.addRow("", _mirror_note)

        self._load_conda_mirrors()

        # ── PM Custom Paths ──────────────────────────────────────────────────
        # Each row: [checkbox] [label] [QLineEdit (read-only)] [Browse] [Reset]
        # Disabled by default; checkbox enables editing + saves immediately.
        _pm_sep = QFrame()
        _pm_sep.setFrameShape(QFrame.HLine)
        _pm_sep.setStyleSheet(
            f"background: {self._c()['border']}; max-height: 1px; margin: 6px 0;"
        )
        paths_layout.addRow(_pm_sep)

        _pm_title = QLabel("📦 " + tr("package_manager_custom_paths"))
        _pm_title.setStyleSheet(
            f"color: {self._c()['fg']}; font-size: {self._c()['fs_small']}px; font-weight: bold;"
        )
        paths_layout.addRow(_pm_title)

        _pm_desc = QLabel(
            tr("by_default_each_tool_stores_environments")
        )
        _pm_desc.setWordWrap(True)
        _pm_desc.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;"
        )
        paths_layout.addRow(_pm_desc)

        def _make_pm_path_row(config_key_enabled, config_key_path, default_hint):
            """Build a checkbox+lineedit+browse+reset row for a PM path override."""
            row = QHBoxLayout()
            cb = QCheckBox()
            cb.setChecked(bool(self.config.get(config_key_enabled, False)))
            row.addWidget(cb)

            edit = QLineEdit()
            # B139 (Bayram: Custom Paths does not work). The field was
            # read-only, so typing a path into it did nothing and there was
            # no sign of why -- it looks like an editable box because it is
            # one everywhere else in this window. Measured in his config:
            # conda_envs_dir_enabled and pipx_home_enabled were both True
            # with no path stored beside either, which is a box that was
            # ticked and then typed into.
            #
            # An override with no path is also silently ignored downstream
            # (_get_config_path_override requires both), so the setting
            # appeared to do nothing at every step.
            edit.setEnabled(False)
            edit.setPlaceholderText(default_hint)
            _saved_path = self.config.get(config_key_path, "") or ""
            if _saved_path:
                edit.setText(_saved_path)
            row.addWidget(edit, 1)

            browse_btn = QPushButton(tr("browse_2"))
            browse_btn.setObjectName("secondary")
            _fit_w(browse_btn, 90)
            browse_btn.setEnabled(False)
            row.addWidget(browse_btn)

            reset_btn = QPushButton(tr("reset"))
            reset_btn.setObjectName("secondary")
            _fit_w(reset_btn, 65)
            reset_btn.setEnabled(False)
            row.addWidget(reset_btn)

            def _on_cb_toggled(on):
                edit.setEnabled(on)
                browse_btn.setEnabled(on)
                reset_btn.setEnabled(on)
                self.config.set(config_key_enabled, on)
                if on and not edit.text().strip():
                    # B139: ticking the box on its own changes nothing until
                    # a path is there, and nothing said so. Put the cursor
                    # where the answer goes.
                    edit.setFocus()
                if not on:
                    # Disable → clear override
                    self.config.set(config_key_path, "")
                    edit.clear()
                self.config.save()

            def _on_browse():
                from src.utils.platform_utils import browse_start_dir
                folder = QFileDialog.getExistingDirectory(
                    self, tr("dlg.select_directory"), browse_start_dir(edit.text()) or str(Path.home())
                )
                if folder:
                    edit.setText(folder)
                    self.config.set(config_key_path, folder)
                    self.config.save()

            def _on_reset():
                edit.clear()
                self.config.set(config_key_path, "")
                self.config.save()

            def _on_edited():
                """Save what was typed, once the user has finished typing.

                B139: editingFinished rather than textChanged -- the latter
                fires on every keystroke and would write a dozen half-paths
                to disk while someone types one.
                """
                _t = edit.text().strip()
                self.config.set(config_key_path, _t)
                self.config.save()
                if _t and not Path(_t).is_dir():
                    edit.setToolTip(tr("this_directory_does_not_exist_yet").format(t=_t))
                else:
                    edit.setToolTip("")

            cb.toggled.connect(_on_cb_toggled)
            edit.editingFinished.connect(_on_edited)
            browse_btn.clicked.connect(_on_browse)
            reset_btn.clicked.connect(_on_reset)

            # Restore enabled state on load
            if cb.isChecked():
                edit.setEnabled(True)
                if not _saved_path:
                    # B139: ticked with nothing beside it -- which is the
                    # state Bayram's config was actually in, for two of the
                    # three rows. The override does nothing in that state and
                    # said so nowhere.
                    edit.setPlaceholderText(
                        tr("enabled_but_no_path_set_the"))
                browse_btn.setEnabled(True)
                reset_btn.setEnabled(True)

            return row

        # B139 (Bayram, on Windows, shown three POSIX paths). These hints
        # were hard-coded strings, so a Windows user was told the default
        # lives in ~/.cache/pypoetry/virtualenvs -- a directory that does not
        # exist on Windows.
        #
        # platform_utils already carries three helpers written for exactly
        # this, and its own comment says so: "These three helpers exist so
        # the UI can show the real default WITHOUT consulting the user's
        # override". They were never called from here.
        from src.utils.platform_utils import (
            get_default_poetry_venvs_path as _gd_poetry,
            get_default_pipx_home as _gd_pipx,
            get_default_conda_envs_dir as _gd_conda,
        )

        # Poetry virtualenvs path
        _poetry_row = _make_pm_path_row(
            "poetry_venvs_path_enabled",
            "poetry_venvs_path",
            f"{_gd_poetry()}  (platform default)",
        )
        paths_layout.addRow("🎭 " + tr("poetry_virtualenvs") + ":", _poetry_row)

        # Pipx home path
        _pipx_row = _make_pm_path_row(
            "pipx_home_enabled",
            "pipx_home",
            f"{_gd_pipx()}  (platform default)",
        )
        paths_layout.addRow("📦 " + tr("pipx_home") + ":", _pipx_row)

        # Conda envs dir
        _conda_row = _make_pm_path_row(
            "conda_envs_dir_enabled",
            "conda_envs_dir",
            f"{_gd_conda()}  (platform default)",
        )
        paths_layout.addRow("🐍 " + tr("conda_envs_dir") + ":", _conda_row)

        _pm_note = QLabel(
            tr("changes_take_effect_immediately_for_new")
        )
        _pm_note.setWordWrap(True)
        _pm_note.setStyleSheet(
            f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;"
        )
        paths_layout.addRow("", _pm_note)

        paths_group.setLayout(paths_layout)
        layout.addWidget(paths_group)

    # ── pipx Python helpers ───────────────────────────────────────

    def _load_pipx_python_choices(self):
        """Fill the pipx interpreter combo from the detected Python list."""
        _combo = getattr(self, "pipx_python_combo", None)
        if _combo is None:
            return
        _saved = ""
        try:
            _saved = self.config.get("pipx_python", "") or ""
        except Exception:
            pass
        _combo.blockSignals(True)
        _combo.clear()
        _combo.addItem(tr("system_default_2"), "")
        _seen = set()
        try:
            for _row in range(self.python_table.rowCount()):
                _ver_item = self.python_table.item(_row, 0)
                _path_item = self.python_table.item(_row, 1)
                if not _ver_item or not _path_item:
                    continue
                _path = _path_item.text().strip()
                if not _path or _path in _seen:
                    continue
                _seen.add(_path)
                _combo.addItem(
                    f"Python {_ver_item.text().strip()}  —  {_path}", _path)
        except Exception:
            pass
        if not _seen:
            # The table is filled asynchronously and can still be empty on
            # first paint, which made a perfectly valid saved interpreter
            # show up as "(not detected)". Scan directly in that case.
            try:
                for _ver, _path in (find_system_pythons() or []):
                    if not _path or _path in _seen:
                        continue
                    _seen.add(_path)
                    _combo.addItem(
                        f"Python {_ver}  —  {_path}" if _ver else _path,
                        _path)
            except Exception:
                pass
        if _saved:
            _idx = _combo.findData(_saved)
            if _idx >= 0:
                _combo.setCurrentIndex(_idx)
            else:
                # Saved interpreter is no longer in the detected list (moved
                # or uninstalled); keep showing it so the setting is visible
                # rather than silently falling back to the system default.
                _combo.addItem(tr("not_detected_2").format(saved=_saved), _saved)
                _combo.setCurrentIndex(_combo.count() - 1)
        _combo.blockSignals(False)

    def _on_pipx_python_changed(self, _idx):
        """Persist the pipx interpreter choice."""
        _combo = getattr(self, "pipx_python_combo", None)
        if _combo is None:
            return
        _path = _combo.currentData() or ""
        try:
            self.config.set("pipx_python", _path)
        except Exception:
            return
        # Write it into the pipx marker too, so installs pick it up without
        # waiting for the environment to be re-created.
        try:
            self._write_pipx_marker_python(_path)
        except Exception:
            pass

    def _write_pipx_marker_python(self, python_path: str):
        """Update python_path inside the existing pipx marker file."""
        import json as _json
        import subprocess as _sp
        from pathlib import Path as _P
        from src.utils.platform_utils import (
            get_pipx_home as _gph, subprocess_args as _sa,
        )
        _home = _gph()
        if not _home:
            return
        _marker = _P(_home) / ".venvstudio_env"
        if not _marker.exists():
            return
        with open(_marker, "r", encoding="utf-8") as _f:
            _data = _json.load(_f)
        if python_path:
            _data["python_path"] = python_path
            try:
                _pv = _sp.run([python_path, "--version"],
                              capture_output=True, timeout=5,
                              **_sa(text=True))
                _ver = (_pv.stdout.strip()
                        or _pv.stderr.strip()).replace("Python ", "")
                if _ver:
                    _data["python_version"] = _ver
            except Exception:
                pass
        else:
            _data.pop("python_path", None)
        with open(_marker, "w", encoding="utf-8") as _f:
            _json.dump(_data, _f, indent=2)

    # ── Conda mirror list helpers ──────────────────────────────────

    # ── B38: conda channels ───────────────────────

    def _channel_items(self) -> list:
        return [self.conda_channel_list.item(i).text()
                for i in range(self.conda_channel_list.count())]

    def _load_conda_channels(self):
        try:
            from src.core.micromamba_installer import get_conda_channels
            _channels = get_conda_channels()
        except Exception:
            _channels = []
        self.conda_channel_list.clear()
        for _c in _channels:
            self.conda_channel_list.addItem(_c)

    def _save_conda_channels(self):
        try:
            self.config.set("conda_channels", self._channel_items())
        except Exception:
            pass

    def _add_conda_channel(self):
        from PySide6.QtWidgets import QInputDialog
        _name, _ok = QInputDialog.getText(
            self, tr("cnd.add_title"), tr("cnd.add_prompt"))
        _name = (_name or "").strip().rstrip("/")
        if not _ok or not _name:
            return
        # A channel is a NAME ("bioconda") or a full URL for a private one.
        # Both are legitimate, so the only thing refused is a space -- which
        # would silently become two channels on the command line.
        if " " in _name:
            QMessageBox.warning(self, tr("cnd.add_title"),
                                tr("cnd.channel_no_spaces"))
            return
        if _name in self._channel_items():
            QMessageBox.information(self, tr("already_listed"),
                                    tr("cnd.channel_already"))
            return
        self.conda_channel_list.addItem(_name)
        self._save_conda_channels()

    def _move_conda_channel_up(self):
        _row = self.conda_channel_list.currentRow()
        if _row <= 0:
            return
        _item = self.conda_channel_list.takeItem(_row)
        self.conda_channel_list.insertItem(_row - 1, _item)
        self.conda_channel_list.setCurrentRow(_row - 1)
        self._save_conda_channels()

    def _move_conda_channel_down(self):
        _row = self.conda_channel_list.currentRow()
        if _row < 0 or _row >= self.conda_channel_list.count() - 1:
            return
        _item = self.conda_channel_list.takeItem(_row)
        self.conda_channel_list.insertItem(_row + 1, _item)
        self.conda_channel_list.setCurrentRow(_row + 1)
        self._save_conda_channels()

    def _remove_conda_channel(self):
        _row = self.conda_channel_list.currentRow()
        if _row < 0:
            return
        # conda-forge is where almost everything actually comes from, and an
        # empty list would send micromamba out with --override-channels and
        # nowhere to look. The last channel stays.
        if self.conda_channel_list.count() <= 1:
            QMessageBox.information(self, tr("cnd.channels"),
                                    tr("cnd.channel_last"))
            return
        self.conda_channel_list.takeItem(_row)
        self._save_conda_channels()

    def _reset_conda_channels(self):
        try:
            from src.core.micromamba_installer import DEFAULT_CONDA_CHANNELS
            _defaults = list(DEFAULT_CONDA_CHANNELS)
        except Exception:
            _defaults = ["conda-forge"]
        self.conda_channel_list.clear()
        for _c in _defaults:
            self.conda_channel_list.addItem(_c)
        self._save_conda_channels()

    def _load_conda_mirrors(self):
        """Fill the list widget from settings (or the built-in defaults)."""
        try:
            from src.core.micromamba_installer import get_conda_mirrors
            _mirrors = get_conda_mirrors()
        except Exception:
            _mirrors = []
        self.conda_mirror_list.clear()
        for _m in _mirrors:
            self.conda_mirror_list.addItem(_m)

    def _save_conda_mirrors(self):
        """Persist the current list order to settings."""
        _mirrors = [
            self.conda_mirror_list.item(i).text()
            for i in range(self.conda_mirror_list.count())
        ]
        try:
            self.config.set("conda_mirrors", _mirrors)
        except Exception:
            pass

    def _add_conda_mirror(self):
        from PySide6.QtWidgets import QInputDialog
        _url, _ok = QInputDialog.getText(
            self, tr("cnd.add_mirror_title"), tr("cnd.add_mirror_prompt"),
            text="https://",
        )
        _url = (_url or "").strip().rstrip("/")
        if not _ok or not _url:
            return
        if not _url.startswith(("http://", "https://")):
            QMessageBox.warning(self, tr("invalid_url"),
                                tr("the_mirror_url_must_start_with"))
            return
        _existing = [
            self.conda_mirror_list.item(i).text()
            for i in range(self.conda_mirror_list.count())
        ]
        if _url in _existing:
            QMessageBox.information(self, tr("already_listed"),
                                    tr("that_mirror_is_already_in_the"))
            return
        self.conda_mirror_list.addItem(_url)
        self._save_conda_mirrors()

    def _move_conda_mirror_up(self):
        _row = self.conda_mirror_list.currentRow()
        if _row <= 0:
            return
        _item = self.conda_mirror_list.takeItem(_row)
        self.conda_mirror_list.insertItem(_row - 1, _item)
        self.conda_mirror_list.setCurrentRow(_row - 1)
        self._save_conda_mirrors()

    def _move_conda_mirror_down(self):
        _row = self.conda_mirror_list.currentRow()
        if _row < 0 or _row >= self.conda_mirror_list.count() - 1:
            return
        _item = self.conda_mirror_list.takeItem(_row)
        self.conda_mirror_list.insertItem(_row + 1, _item)
        self.conda_mirror_list.setCurrentRow(_row + 1)
        self._save_conda_mirrors()

    def _remove_conda_mirror(self):
        _row = self.conda_mirror_list.currentRow()
        if _row < 0:
            return
        if self.conda_mirror_list.count() <= 1:
            QMessageBox.warning(self, tr("cannot_remove"),
                                tr("at_least_one_mirror_must_remain"))
            return
        self.conda_mirror_list.takeItem(_row)
        self._save_conda_mirrors()

    def _reset_conda_mirrors(self):
        try:
            from src.core.micromamba_installer import DEFAULT_CONDA_MIRRORS
        except Exception:
            return
        self.conda_mirror_list.clear()
        for _m in DEFAULT_CONDA_MIRRORS:
            self.conda_mirror_list.addItem(_m)
        self._save_conda_mirrors()

        # B122: the mirror preference is a separate thing from this list --
        # a file written the first time conda-forge's CDN could not be
        # reached, read on every install after, and with no expiry. Someone
        # who moves to a network where the CDN works again has no other way
        # to say so, and Defaults is where they would look.
        try:
            from src.core.micromamba_installer import forget_mirror_preference
            if forget_mirror_preference():
                try:
                    self.status_label.setText(
                        "✓ " + tr("mirrors_reset_and_the_saved_preference"))
                except Exception:
                    pass
        except Exception:
            pass


    # B71: _setup_toolchain_ui_section and _setup_cliops_section lived
    # here AND in ToolchainMixin, and this class's copies won -- so the
    # mixin's had never run. The live bodies have been moved into
    # settings_toolchain.py, where the file always said they belonged.
    # Nothing is defined here twice any more.

    def _setup_general_section(self, layout):
        # ── 6. GENERAL ──
        layout.addWidget(self._make_group_title_row(
            f"⚙️ {tr('general')}",
            tr("settings_general_desc"),
            tr("reset_general"), self._reset_general,
        ))
        general_group = QGroupBox(f"⚙️ {tr('general')}")
        general_layout = QFormLayout()
        general_layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
        general_layout.setSpacing(10)

        self.auto_pip_cb = QCheckBox(tr("auto_upgrade_pip"))
        general_layout.addRow(self.auto_pip_cb)

        self.confirm_delete_cb = QCheckBox(tr("confirm_delete"))
        general_layout.addRow(self.confirm_delete_cb)

        self.show_hidden_cb = QCheckBox(tr("show_hidden_packages"))
        general_layout.addRow(self.show_hidden_cb)

        # ── Log history size ────────────────────────────────────────────
        _log_row = QHBoxLayout()

        # Guard checkbox, same pattern as the other combos on this page:
        # scrolling through Settings must not change a value by accident.
        self.log_history_cb = QCheckBox()
        self.log_history_cb.setChecked(False)
        self.log_history_cb.setToolTip(
            tr("tick_to_change_how_much_log"))
        self.log_history_cb.toggled.connect(
            lambda on: self.log_history_combo.setEnabled(on))
        _log_row.addWidget(self.log_history_cb)
        _log_row.addWidget(QLabel(tr("log_history")))

        self.log_history_combo = NoScrollComboBox()
        self.log_history_combo.setEnabled(False)
        for _mb, _label in (
            (12, "12 MB  \u2014  about six weeks (default)"),
            (50, "50 MB  \u2014  a few months"),
            (200, "200 MB  \u2014  long-running debugging"),
            (500, "500 MB  \u2014  keep almost everything"),
        ):
            self.log_history_combo.addItem(_label, _mb)
        self.log_history_combo.setToolTip(
            tr("total_size_of_venvstudio_log_and")
        )
        _log_row.addWidget(self.log_history_combo, 1)
        general_layout.addRow(_log_row)

        _log_note = QLabel(
            tr("logs_rotate_automatically_and_never_exceed")
        )
        _log_note.setStyleSheet(
            f"color: {self._c()['fg_muted']}; "
            f"font-size: {self._c()['fs_tiny']}px;"
        )
        _log_note.setWordWrap(True)
        general_layout.addRow("", _log_note)

        self.show_commands_cb = QCheckBox(tr("show_equivalent_commands"))
        self.show_commands_cb.setToolTip(
            tr("show_the_terminal_command_behind_each")
        )
        general_layout.addRow(self.show_commands_cb)

        # F135: the console half of the same question. Separate control,
        # because "show me the command" and "mirror the whole log into my
        # terminal" are different wants and were tangled in one env var.
        self.console_log_combo = NoScrollComboBox()
        # "auto" / "on" / "off" are written into the config and read back
        # by findData; they are identifiers, not words on screen.
        self.console_log_combo.addItem(
            tr("automatic_on_when_started_from_a"), "auto")
        self.console_log_combo.addItem(tr("always_on"), "on")
        self.console_log_combo.addItem(tr("always_off"), "off")
        self.console_log_combo.setToolTip(
            tr("whether_the_log_is_mirrored_to")
        )
        general_layout.addRow(tr("console_log") + ":", self.console_log_combo)

        self.check_updates_cb = QCheckBox(tr("check_updates"))
        general_layout.addRow(self.check_updates_cb)

        self.save_window_cb = QCheckBox(tr("remember_window"))
        general_layout.addRow(self.save_window_cb)

        # ── Desktop Shortcut ──
        shortcut_btn = QPushButton("🖥️  " + tr("create_shortcut"))
        shortcut_btn.setObjectName("secondary")
        shortcut_btn.setToolTip(tr("create_a_shortcut_on_your_desktop"))
        shortcut_btn.clicked.connect(self._create_desktop_shortcut_from_settings)
        general_layout.addWidget(shortcut_btn)

        general_group.setLayout(general_layout)
        layout.addWidget(general_group)




    # ── Editor Integration ────────────────────────────────────────────────
    #
    # N45 (Bayram, 2026-08-27): these six methods used to be defined HERE as
    # well as in EditorsMixin, and a class's own method wins over a mixin's --
    # so settings_editors.py has been dead code ever since it was split out.
    # Its own docstring says "moved from settings_page.py"; the move happened,
    # the deletion did not.
    #
    # The symptom was a whole feature quietly not existing: the Default-editor
    # column added to the mixin never appeared, because this copy (five
    # columns, no Default) was the one running. Two copies of a decision, for
    # the fifth time in one session -- and the only reliable cure is to keep
    # one.
    #
    # Now inherited from EditorsMixin:
    #   _setup_vscode_ui_section, _get_editor_venv_dir, _refresh_editor_list,
    #   _register_editor, _unregister_editor, _register_all_editors

    def _setup_catalog_ui_section(self, layout):
        # ── 7. CUSTOM CATEGORIES ──
        cat_mgr_group = QGroupBox("📂 " + tr("custom_categories"))
        cat_mgr_layout = QVBoxLayout()
        cat_mgr_layout.setSpacing(8)

        # Show built-in categories checkbox
        self.show_builtin_cats_cb = QCheckBox(tr("show_built_in_categories_editable_changes"))
        self.show_builtin_cats_cb.setChecked(False)
        self.show_builtin_cats_cb.toggled.connect(self._toggle_builtin_categories)
        cat_mgr_layout.addWidget(self.show_builtin_cats_cb)

        # Built-in categories (hidden by default, editable)
        from src.gui.widgets import RowTable
        self.builtin_cats_table = RowTable()
        self.builtin_cats_table.setStyleSheet(self._table_style(12))
        self.builtin_cats_table.setColumnCount(3)
        self.builtin_cats_table.setHorizontalHeaderLabels([tr("icon"), tr("category_name"), tr("packages")])
        self.builtin_cats_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.builtin_cats_table.setColumnWidth(0, 50)
        self.builtin_cats_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.builtin_cats_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Fixed)
        self.builtin_cats_table.setColumnWidth(2, 80)
        _fit_cols(self.builtin_cats_table)  # B269
        self.builtin_cats_table.setMaximumHeight(200)
        self.builtin_cats_table.verticalHeader().setVisible(False)
        self.builtin_cats_table.verticalHeader().setDefaultSectionSize(26)
        self.builtin_cats_table.setVisible(False)
        self.builtin_cats_table.setStyleSheet(self._table_style(12))
        self.builtin_cats_table.setStyleSheet(self._table_style(12))
        # Populate built-in
        from src.utils.constants import PACKAGE_CATALOG
        self.builtin_cats_table.setRowCount(len(PACKAGE_CATALOG))
        for i, cat_name in enumerate(PACKAGE_CATALOG):
            cat_data = PACKAGE_CATALOG[cat_name]
            icon = cat_data.get("icon", "")
            pkg_count = len(cat_data.get("packages", []))
            self.builtin_cats_table.setItem(i, 0, QTableWidgetItem(icon))
            self.builtin_cats_table.setItem(i, 1, QTableWidgetItem(cat_name))
            count_item = QTableWidgetItem(str(pkg_count))
            count_item.setFlags(count_item.flags() & ~Qt.ItemIsEditable)
            self.builtin_cats_table.setItem(i, 2, count_item)
        cat_mgr_layout.addWidget(self.builtin_cats_table)

        cat_mgr_info = QLabel(tr("add_your_own_categories_below_these"))
        cat_mgr_info.setWordWrap(True)
        cat_mgr_info.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        cat_mgr_layout.addWidget(cat_mgr_info)

        from src.gui.widgets import RowTable
        self.custom_categories_list = RowTable()
        self.custom_categories_list.setStyleSheet(self._table_style(13))
        self.custom_categories_list.setColumnCount(2)
        self.custom_categories_list.setHorizontalHeaderLabels([tr("icon"), tr("category_name")])
        self.custom_categories_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        self.custom_categories_list.setColumnWidth(0, 60)
        self.custom_categories_list.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.custom_categories_list.setMaximumHeight(120)
        self.custom_categories_list.setSelectionBehavior(QTableWidget.SelectRows)
        self.custom_categories_list.setSelectionMode(QTableWidget.SingleSelection)
        self.custom_categories_list.verticalHeader().setVisible(False)
        self.custom_categories_list.verticalHeader().setDefaultSectionSize(28)
        self.custom_categories_list.setStyleSheet(self._table_style(13))
        cat_mgr_layout.addWidget(self.custom_categories_list)

        cat_mgr_btns = FlowLayout()
        add_category_btn = QPushButton("+ " + tr("add_category"))
        add_category_btn.setObjectName("secondary")
        add_category_btn.clicked.connect(self._add_custom_category)
        cat_mgr_btns.addWidget(add_category_btn)

        remove_category_btn = QPushButton(tr("remove_category"))
        remove_category_btn.setObjectName("danger")
        remove_category_btn.clicked.connect(self._remove_custom_category)
        cat_mgr_btns.addWidget(remove_category_btn)

        cat_mgr_layout.addLayout(cat_mgr_btns)
        cat_mgr_group.setLayout(cat_mgr_layout)
        layout.addWidget(cat_mgr_group)

        # ── PRESET MANAGER ──
        preset_group = QGroupBox("⚡ " + tr("preset_manager"))
        preset_layout = QVBoxLayout()
        preset_layout.setSpacing(8)

        preset_info = QLabel(tr("add_edit_or_remove_package_presets"))
        preset_info.setWordWrap(True)
        preset_info.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        preset_layout.addWidget(preset_info)

        # Built-in presets (read-only)
        self.show_builtin_presets_cb = QCheckBox(tr("show_built_in_presets_read_only"))
        self.show_builtin_presets_cb.setChecked(False)
        self.show_builtin_presets_cb.toggled.connect(self._toggle_builtin_presets)
        preset_layout.addWidget(self.show_builtin_presets_cb)

        from src.gui.widgets import RowTable
        self.builtin_presets_table = RowTable(0, 2)
        self.builtin_presets_table.setHorizontalHeaderLabels([tr("preset_name"), tr("packages")])
        self.builtin_presets_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.builtin_presets_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.builtin_presets_table.setMaximumHeight(150)
        self.builtin_presets_table.verticalHeader().setVisible(False)
        self.builtin_presets_table.verticalHeader().setDefaultSectionSize(26)
        self.builtin_presets_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.builtin_presets_table.setVisible(False)
        self.builtin_presets_table.setStyleSheet(self._table_style(12))
        from src.utils.constants import PRESETS
        self.builtin_presets_table.setRowCount(len(PRESETS))
        for i, (name, pkgs) in enumerate(PRESETS.items()):
            self.builtin_presets_table.setItem(i, 0, QTableWidgetItem(name))
            self.builtin_presets_table.setItem(i, 1, QTableWidgetItem(", ".join(pkgs)))
        preset_layout.addWidget(self.builtin_presets_table)

        # Custom presets table
        custom_preset_lbl = QLabel(tr("custom_presets"))
        custom_preset_lbl.setStyleSheet(f"color: {self._c()['fg']}; font-size: {self._c()['fs_small']}px; font-weight: bold;")
        preset_layout.addWidget(custom_preset_lbl)

        from src.gui.widgets import RowTable
        self.custom_presets_table = RowTable(0, 2)
        self.custom_presets_table.setHorizontalHeaderLabels([tr("preset_name"), tr("packages_comma_separated")])
        self.custom_presets_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.custom_presets_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.custom_presets_table.setMaximumHeight(160)
        self.custom_presets_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.custom_presets_table.setSelectionMode(QTableWidget.SingleSelection)
        self.custom_presets_table.verticalHeader().setVisible(False)
        self.custom_presets_table.verticalHeader().setDefaultSectionSize(28)
        self.custom_presets_table.setStyleSheet(self._table_style(13))
        preset_layout.addWidget(self.custom_presets_table)

        preset_btn_row = FlowLayout()
        add_preset_btn = QPushButton("➕ " + tr("add_preset"))
        add_preset_btn.setObjectName("secondary")
        add_preset_btn.clicked.connect(self._add_custom_preset)
        edit_preset_btn = QPushButton("✏️ " + tr("edit"))
        edit_preset_btn.setObjectName("secondary")
        edit_preset_btn.clicked.connect(self._edit_custom_preset)
        del_preset_btn = QPushButton("🗑️ " + tr("remove_2"))
        del_preset_btn.setObjectName("danger")
        del_preset_btn.clicked.connect(self._remove_custom_preset)
        preset_btn_row.addWidget(add_preset_btn)
        preset_btn_row.addWidget(edit_preset_btn)
        preset_btn_row.addWidget(del_preset_btn)
        preset_layout.addLayout(preset_btn_row)

        preset_group.setLayout(preset_layout)
        layout.addWidget(preset_group)

        # ── 8. CUSTOM CATALOG PACKAGES ──
        catalog_group = QGroupBox("📚 " + tr("custom_catalog_packages"))
        catalog_layout = QVBoxLayout()
        catalog_layout.setSpacing(10)

        catalog_info = QLabel(tr("add_custom_packages_category_column_uses"))
        catalog_info.setWordWrap(True)
        catalog_info.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        catalog_layout.addWidget(catalog_info)

        from src.gui.widgets import RowTable
        self.custom_catalog_table = RowTable()
        self.custom_catalog_table.setStyleSheet(self._table_style(13))
        self.custom_catalog_table.setColumnCount(3)
        self.custom_catalog_table.setHorizontalHeaderLabels([tr("package_name"), tr("description"), tr("category_2")])
        self.custom_catalog_table.setStyleSheet(self._table_style(13))
        self.custom_catalog_table.verticalHeader().setDefaultSectionSize(34)
        self.custom_catalog_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.custom_catalog_table.setSelectionMode(QTableWidget.SingleSelection)
        self.custom_catalog_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.custom_catalog_table.setColumnWidth(0, 160)
        self.custom_catalog_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.custom_catalog_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Interactive)
        self.custom_catalog_table.setColumnWidth(2, 200)
        _fit_cols(self.custom_catalog_table)  # B269
        self.custom_catalog_table.verticalHeader().setVisible(False)
        self.custom_catalog_table.setMaximumHeight(200)
        catalog_layout.addWidget(self.custom_catalog_table)

        cat_btn_layout = FlowLayout()
        add_cat_btn = QPushButton("+ " + tr("add_package"))
        add_cat_btn.setObjectName("secondary")
        add_cat_btn.clicked.connect(self._add_custom_catalog_pkg)
        cat_btn_layout.addWidget(add_cat_btn)

        remove_cat_btn = QPushButton(tr("remove_selected"))
        remove_cat_btn.setObjectName("danger")
        remove_cat_btn.clicked.connect(self._remove_custom_catalog_pkg)
        cat_btn_layout.addWidget(remove_cat_btn)

        catalog_layout.addLayout(cat_btn_layout)
        catalog_group.setLayout(catalog_layout)
        layout.addWidget(catalog_group)


    def _setup_diagnostics_section(self, layout):
        # ── 8. DIAGNOSTICS & LOGGING ──
        diag_group = QGroupBox("🔧 " + tr("diagnostics"))
        diag_layout = QVBoxLayout()

        diag_btn_layout = FlowLayout()
        open_log_btn = QPushButton("📄 " + tr("open_log_folder"))
        open_log_btn.setObjectName("secondary")
        open_log_btn.clicked.connect(self._open_log_folder)
        diag_btn_layout.addWidget(open_log_btn)

        open_config_btn = QPushButton("📁 " + tr("open_config_folder"))
        open_config_btn.setObjectName("secondary")
        open_config_btn.clicked.connect(self._open_config_folder)
        diag_btn_layout.addWidget(open_config_btn)

        add_path_btn = QPushButton("🔗 " + tr("add_python_to_system_path"))
        add_path_btn.setObjectName("secondary")
        add_path_btn.clicked.connect(self._add_python_to_path)
        diag_btn_layout.addWidget(add_path_btn)

        add_vs_path_btn = QPushButton("🖥️ " + tr("enable_vs_cli_commands"))
        add_vs_path_btn.setObjectName("secondary")
        add_vs_path_btn.clicked.connect(self._toggle_vs_cli)
        diag_btn_layout.addWidget(add_vs_path_btn)

        diag_layout.addLayout(diag_btn_layout)

        # Second row — destructive actions
        diag_btn_layout2 = FlowLayout()
        clear_all_btn = QPushButton(
            plain("🗑️ " + tr("remove_all_settings_cache")))
        clear_all_btn.setObjectName("danger")
        clear_all_btn.clicked.connect(self._clear_all_data)
        diag_btn_layout2.addWidget(clear_all_btn)

        export_settings_btn = QPushButton("📤 " + tr("export_settings"))
        export_settings_btn.setObjectName("secondary")
        export_settings_btn.clicked.connect(self._export_settings)
        diag_btn_layout2.addWidget(export_settings_btn)

        # Environment Export button (also in Settings for discoverability)
        from PySide6.QtWidgets import QMenu as _QMenu
        env_export_btn = QPushButton("📤 " + tr("export_environment"))
        env_export_btn.setObjectName("secondary")
        env_export_btn.setToolTip(tr("export_selected_environment_s_packages_in"))
        env_export_menu = _QMenu(env_export_btn)
        env_export_menu.addAction("📄 requirements.txt", self._export_env_requirements)
        env_export_menu.addAction("🐳 Dockerfile", self._export_env_dockerfile)
        env_export_menu.addAction("🐳 docker-compose.yml", self._export_env_docker_compose)
        env_export_menu.addAction("📦 pyproject.toml", self._export_env_pyproject)
        env_export_menu.addAction("🐍 environment.yml (Conda)", self._export_env_conda_yml)
        env_export_menu.addSeparator()
        env_export_menu.addAction("📋 " + tr("copy_to_clipboard"), self._export_env_clipboard)
        env_export_btn.setMenu(env_export_menu)
        diag_btn_layout2.addWidget(env_export_btn)

        import_settings_btn = QPushButton("📥 " + tr("import_settings"))
        import_settings_btn.setObjectName("secondary")
        import_settings_btn.clicked.connect(self._import_settings)
        diag_btn_layout2.addWidget(import_settings_btn)

        diag_layout.addLayout(diag_btn_layout2)
        diag_group.setLayout(diag_layout)
        layout.addWidget(diag_group)


    def _create_desktop_shortcut_from_settings(self):
        """Delegate to MainWindow._create_desktop_shortcut."""
        try:
            parent = self.parent()
            while parent is not None:
                if hasattr(parent, '_create_desktop_shortcut'):
                    parent._create_desktop_shortcut()
                    return
                parent = parent.parent() if hasattr(parent, 'parent') else None
        except Exception:
            pass
        # Fallback: call directly
        try:
            from src.gui.main_window import MainWindow
            import sys
            for widget in __import__('PySide6.QtWidgets', fromlist=['QApplication']).QApplication.topLevelWidgets():
                if hasattr(widget, '_create_desktop_shortcut'):
                    widget._create_desktop_shortcut()
                    return
        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, tr("error"), str(e))

    def _setup_launch_section(self, layout):
        # ── Command Line ──
        cli_group = QGroupBox("⌨️ " + tr("command_line"))
        cli_layout = QVBoxLayout()
        cli_layout.setSpacing(8)

        cli_info = QLabel(
            tr("use_venvstudio_from_the_terminal_code")
        )
        cli_info.setWordWrap(True)
        cli_info.setTextFormat(Qt.RichText)
        cli_layout.addWidget(cli_info)

        # B83 (Bayram, 2026-09-07: "settings altinda 2 tane terminal
        # dropdown'u var! Bir tane themes altinda digeri en altlara dogru").
        #
        # There were TWO independent terminal settings, each with its own
        # widget, its own config key and no knowledge of the other:
        #
        #   this one    terminal_type_combo  -> key "terminal_type"
        #   Themes one  terminal_combo       -> key "default_terminal"
        #
        # Both were platform-aware, so both looked right; the user set one
        # and the other kept its own answer. This one is gone. The Themes
        # one survives because its list is not hardcoded -- it comes from
        # TERMINAL_APPS and includes terminals the user added themselves,
        # which a fixed list cannot. get_configured_terminal() still reads
        # "terminal_type" as a fallback so nobody's existing choice is lost.

        cli_row = QHBoxLayout()
        self.cli_status_label = QLabel("")
        self.cli_status_label.setStyleSheet(f"font-size: {self._c()['fs_small']}px;")
        cli_row.addWidget(self.cli_status_label, 1)

        cli_install_btn = QPushButton("🔗 " + tr("install_venvstudio_command"))
        cli_install_btn.setObjectName("secondary")
        cli_install_btn.clicked.connect(self._install_cli_command)
        cli_row.addWidget(cli_install_btn)

        cli_layout.addLayout(cli_row)
        cli_group.setLayout(cli_layout)
        layout.addWidget(cli_group)
        self._refresh_cli_status()

        about_group = QGroupBox(tr("about_3").format(app_name=APP_NAME))
        about_layout = QVBoxLayout()
        about_layout.setSpacing(8)

        about_text = QLabel(
            tr("h3_v_h3_p_lightweight_python").format(app_name=APP_NAME, app_version=APP_VERSION, p2=get_platform().title())
        )
        about_text.setWordWrap(True)
        about_text.setTextFormat(Qt.RichText)
        about_layout.addWidget(about_text)

        update_row = QHBoxLayout()
        self.update_status_label = QLabel("")
        self.update_status_label.setStyleSheet(f"font-size: {self._c()['fs_small']}px;")
        update_row.addWidget(self.update_status_label, 1)

        check_update_btn = QPushButton("🔄 " + tr("check_outdated"))
        check_update_btn.setObjectName("secondary")
        check_update_btn.clicked.connect(self._check_for_updates)
        update_row.addWidget(check_update_btn)

        about_layout.addLayout(update_row)
        about_group.setLayout(about_layout)
        layout.addWidget(about_group)


