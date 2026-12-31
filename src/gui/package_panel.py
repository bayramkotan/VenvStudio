"""
VenvStudio - Package Management Panel
Full featured: cancel, catalog status, command hints, apply changes toggle

Tab construction, launcher logic, environment state, package operations,
export, and misc callbacks live in the corresponding mixin files
(launcher_ui.py, launcher_run.py, launcher_shortcuts.py, tab_builders.py,
env_state.py, package_ops.py, package_export.py, package_misc.py); this
file holds __init__, config/theme helpers, cache helpers, and _setup_ui.

`_EnvSizeWorker`, `WorkerThread`, `CommandHintDialog` live in
package_panel_common.py and are re-exported below so
`from src.gui.package_panel import WorkerThread` (used elsewhere in the
codebase) keeps working unchanged.
"""

from src.core.venv_manager_common import _fmt_path
from src.gui.styles import themed
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLineEdit,
    QTabWidget, QCheckBox, QFileDialog, QMessageBox,
    QTextEdit, QComboBox, QProgressBar, QFrame, QScrollArea,
    QGridLayout, QGroupBox, QSizePolicy, QDialog, QDialogButtonBox,
    QToolButton, QMenu, QAbstractItemView, QApplication,
    QPlainTextEdit,
)
from PySide6.QtCore import Qt, QThread, Signal, QSize, QProcess, QTimer
from PySide6.QtGui import QFont, QColor, QIcon

from src.core.pip_manager import PipManager
from src.core.venv_manager import VenvManager
from src.core.config_manager import ConfigManager
from src.gui.styles import get_colors
from src.utils.constants import (
    PACKAGE_CATALOG, PRESETS, COMMAND_HINTS,
    PRESET_DESCRIPTIONS, LAUNCHER_TOOLTIPS, UI_TOOLTIPS,
)
from src.utils.i18n import tr, trd, ui_text
from src.utils.platform_utils import get_platform, get_python_executable, subprocess_args, open_terminal_at
from src.utils.platform_utils import fit_button_width as _fit_w

from pathlib import Path
import subprocess
import os
import sys

from .package_panel_common import _EnvSizeWorker, WorkerThread, CommandHintDialog  # noqa: F401 (re-exported)
from .launcher_ui import LauncherUIMixin
from .launcher_run import LauncherRunMixin
from .launcher_shortcuts import LauncherShortcutsMixin
from .tab_builders import TabBuildersMixin
from .env_state import EnvStateMixin
from .package_ops import PackageOpsMixin
from .package_export import PackageExportMixin
from .package_misc import PackageMiscMixin


class PackagePanel(LauncherUIMixin, LauncherRunMixin, LauncherShortcutsMixin,
                    TabBuildersMixin, EnvStateMixin, PackageOpsMixin,
                    PackageExportMixin, PackageMiscMixin, QWidget):
    """Package management panel with catalog browsing and pip operations."""
    env_refresh_requested = Signal(int)  # pkg_count (-1 = unknown, refresh from cache)
    # N9: emitted when the user clicks "Create New Environment..." in
    # package_ops.py's compatibility dialog. PackagePanel has no
    # reference back to MainWindow (constructed with only config=...,
    # no parent=), so it can't call _new_env() directly -- same reason
    # env_refresh_requested exists as a signal instead of a direct call.
    new_environment_requested = Signal()
    # N38: emitted when the user clicks a Learn-linked package name on
    # a Preset card (tab_builders.py). Same cross-class reason as
    # new_environment_requested above -- PackagePanel can't reach
    # MainWindow's _switch_page()/learn_page directly.
    learn_topic_requested = Signal(str)  # topic_title

    def __init__(self, parent=None, config=None):
        super().__init__(parent)
        self.pip_manager = None
        self.current_worker = None
        self.installed_package_names = set()
        self._launcher_py_version_cache: dict = {}  # venv_path -> tuple
        self._catalog_initial_state = {}  # Track original checkbox states
        self.config = config  # ConfigManager — for Jupyter workdir etc.

        # ── In-memory cache — reduces repeated disk I/O ──────────────────
        # Invalidated only after install/uninstall/remove operations
        self._cfg_cache: dict = {}          # ConfigManager values
        self._vm_cache: object = None       # VenvManager instance
        self._vm_cache_base: str = ""       # base_dir used for cached vm
        self._system_tool_cache: dict = {}  # icon_key -> bool (is_installed)
        # B183: snapshot the palette currently in use so the *next* call to
        # apply_theme can detect which colour strings to swap out.
        try:
            self._last_palette = {k: v for k, v in self._c().items()
                                  if isinstance(v, str) and v.startswith("#")}
        except Exception:
            self._last_palette = None
        self._setup_ui()
        # Stub widgets — replaced when lazy tabs are built
        # These ensure code outside tab-build never crashes on attribute access
        if not hasattr(self, 'packages_table'):
            from PySide6.QtWidgets import QTableWidget as _TW
            self.packages_table = _TW()
        if not hasattr(self, 'pkg_count_label'):
            from PySide6.QtWidgets import QLabel as _QL
            self.pkg_count_label = _QL()
        if not hasattr(self, 'catalog_table'):
            from PySide6.QtWidgets import QTableWidget as _TW2
            self.catalog_table = _TW2()
        if not hasattr(self, 'category_combo'):
            from PySide6.QtWidgets import QComboBox as _CB
            self.category_combo = _CB()
        if not hasattr(self, 'manual_input'):
            from PySide6.QtWidgets import QPlainTextEdit as _PTE
            self.manual_input = _PTE()
        if not hasattr(self, 'manual_info_label'):
            from PySide6.QtWidgets import QLabel as _QL2
            self.manual_info_label = _QL2()
        if not hasattr(self, 'output_log'):
            from PySide6.QtWidgets import QTextEdit as _TE
            self.output_log = _TE()

    # ── Cache helpers ────────────────────────────────────────────────────────

    def _get_config(self, key: str, default=None):
        """Get a config value from cache, loading from ConfigManager once."""
        if key not in self._cfg_cache:
            if self.config is not None:
                self._cfg_cache[key] = self.config.get(key, default)
            else:
                try:
                    from src.core.config_manager import ConfigManager
                    self._cfg_cache[key] = ConfigManager().get(key, default)
                except Exception:
                    return default
        return self._cfg_cache[key]

    def _get_venv_manager(self, base_dir=None):
        """Return cached VenvManager, creating it only if base_dir changed."""
        if base_dir is None:
            base_dir = str(self._get_config_base_dir())
        if self._vm_cache is None or self._vm_cache_base != str(base_dir):
            from src.core.venv_manager import VenvManager
            # B175 cache fix: VenvManager.__init__ calls base_dir.mkdir(),
            # so it must receive a Path, not a str. Without this, every
            # _save_all_cache call raised "'str' object has no attribute
            # 'mkdir'" silently — pkg_list cache was never written and
            # every env switch fell back to a fresh `pip list` subprocess.
            self._vm_cache = VenvManager(Path(base_dir))
            self._vm_cache_base = str(base_dir)
        return self._vm_cache

    def _get_config_base_dir(self):
        """Return venv base dir from config (cached)."""
        if self.config is not None:
            return self.config.get_venv_base_dir()
        try:
            from src.core.config_manager import ConfigManager
            return ConfigManager().get_venv_base_dir()
        except Exception:
            from pathlib import Path
            return Path.home() / "venv"

    def _invalidate_cache(self):
        """Call after install/uninstall/env-switch to force fresh data."""
        self._cfg_cache.clear()
        self._vm_cache = None
        self._vm_cache_base = ""
        self._system_tool_cache.clear()

    def apply_theme(self, theme: str = "dark"):
        """Update hardcoded colors when theme changes."""
        # B262: this read one of two fixed tables, Mocha or Latte, so the bar
        # kept Catppuccin's colours under the other eleven themes. The keys
        # below are the ones those tables had, filled from the real palette.
        p = self._c()
        c = {
            "bar_bg": p['sidebar'], "bar_border": p['border'],
            "combo_bg": p['input_bg'], "combo_fg": p['fg'],
            "combo_border": p['accent'], "py_ver": p['success'],
            "muted": p['fg_muted'], "info": p['fg_muted'],
            "sep": p['border'],
        }

        if hasattr(self, "env_bar"):
            self.env_bar.setStyleSheet(
                # By name, not by class: QLabel inherits QFrame, so "QFrame"
                # drew this line under every word in the bar as well.
                f"#envBar {{ background-color: {c['bar_bg']}; "
                f"border-bottom: 1px solid {c['bar_border']}; }}"
            )
        if hasattr(self, "env_selector"):
            self.env_selector.setStyleSheet(
                f"QComboBox {{ font-size: 14px; font-weight: bold; padding: 4px 12px;"
                f"  background-color: {c['combo_bg']}; color: {c['combo_fg']};"
                f"  border: 2px solid {c['combo_border']}; border-radius: 6px; }}"
                f"QComboBox:hover {{ border-color: {c['combo_border']}; }}"
                f"QComboBox QAbstractItemView {{"
                f"  background-color: {c['combo_bg']}; color: {c['combo_fg']};"
                f"  selection-background-color: {c['combo_border']}; selection-color: {c['combo_bg']};"
                f"  font-size: 14px; font-weight: bold; border: 1px solid {c['combo_border']}; }}"
            )
        if hasattr(self, "python_version_label"):
            self.python_version_label.setStyleSheet(
                f"font-size: 15px; font-weight: bold; color: {c['py_ver']}; padding-left: 8px;"
            )
        if hasattr(self, "env_pkg_count"):
            self.env_pkg_count.setStyleSheet(
                f"color: {c['muted']}; font-size: {self._c()['fs_small']}px; font-weight: bold;"
            )
        if hasattr(self, "env_cmd_label"):
            self.env_cmd_label.setStyleSheet(
                themed("color: #f9e2af; "
                f"font-family: Consolas, 'JetBrains Mono', monospace; "
                f"font-size: {self._c()['fs_small']}px; font-weight: bold; "
                f"background: {self._c()['sidebar']}; "
                f"border: 1px solid {self._c()['border']}; border-radius: 6px; "
                f"padding: 6px 10px;")
            )
        info_style = f"color: {c['info']}; font-size: {self._c()['fs_tiny']}px;"
        sep_style  = f"color: {c['sep']}; font-size: {self._c()['fs_tiny']}px;"
        for attr in ("env_path_label", "env_disk_label", "env_backend_label", "env_last_used_label"):
            if hasattr(self, attr):
                getattr(self, attr).setStyleSheet(info_style)
        for attr in ("_info_sep1", "_info_sep2", "_info_sep3"):
            if hasattr(self, attr):
                getattr(self, attr).setStyleSheet(sep_style)
        if hasattr(self, "status_label"):
            self.status_label.setStyleSheet(f"color: {c['muted']}; font-size: {self._c()['fs_small']}px;")
        if hasattr(self, "pkg_count_label"):
            self.pkg_count_label.setStyleSheet(f"color: {c['muted']};")
        if hasattr(self, "_legend_label"):
            self._legend_label.setStyleSheet(f"color: {c['muted']}; font-size: {self._c()['fs_tiny']}px;")

        # B183: generic sweep — replace stale palette colours in inline
        # stylesheets across every child widget. Without this, tabs (Launch,
        # Installed, Catalog, Presets, Manual Install) and their cards stay
        # in the previous theme's colours after a switch. We track the last
        # set of colours we used so the next call knows what to swap.
        try:
            from PySide6.QtWidgets import QWidget
            new_palette = self._c()
            old_palette = getattr(self, "_last_palette", None)
            if old_palette:
                # One pass. Replacing role by role rewrote its own output:
                # when the new border happened to equal the old background,
                # the next role turned the border into the new background.
                table = {}
                for k, v_old in old_palette.items():
                    v_new = new_palette.get(k)
                    if (isinstance(v_old, str) and v_old.startswith("#")
                            and isinstance(v_new, str) and v_new):
                        table.setdefault(v_old.lower(), v_new)
                import re as _re
                _hex = _re.compile(r"#[0-9a-fA-F]{6}\b")
                for w in self.findChildren(QWidget):
                    try:
                        ss = w.styleSheet()
                        new_ss = _hex.sub(
                            lambda m: table.get(m.group(0).lower(), m.group(0)),
                            ss) if ss else ss
                        if new_ss != ss:
                            w.setStyleSheet(new_ss)
                    except RuntimeError:
                        pass
            # Snapshot current palette for next switch
            self._last_palette = {k: v for k, v in new_palette.items()
                                  if isinstance(v, str) and v.startswith("#")}
        except Exception:
            pass

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Environment selector at top (2-row bar)
        self.env_bar = QFrame()
        self.env_bar.setObjectName("envBar")
        self.env_bar.setMinimumHeight(90)
        self.env_bar.setMaximumHeight(90)
        self.env_bar.setStyleSheet(
            themed("#envBar { background-color: " + self._c()['sidebar'] + "; "
            "border-bottom: 1px solid #313244; }")
        )
        env_bar_outer = QVBoxLayout(self.env_bar)
        env_bar_outer.setContentsMargins(16, 6, 16, 4)
        env_bar_outer.setSpacing(2)

        # ── Row 1: Environment selector + Python version ──
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        # B45: the caption changes with what is selected. Calling a
        # project "Environment:" is simply wrong, and the two are
        # managed differently enough that the difference matters.
        env_lbl = QLabel(tr("environment"))
        self.env_caption_label = env_lbl
        env_lbl.setStyleSheet(f"font-weight: bold; font-size: {self._c()['fs_base']}px;")
        row1.addWidget(env_lbl)

        self.env_selector = QComboBox()
        self.env_selector.setMinimumWidth(120)
        self.env_selector.setMaximumWidth(500)
        self.env_selector.setFixedHeight(34)
        self.env_selector.setSizePolicy(
            self.env_selector.sizePolicy().horizontalPolicy(),
            self.env_selector.sizePolicy().verticalPolicy()
        )
        # Disable mouse wheel scrolling on env selector to prevent accidental switches
        # wheelEvent enabled — scroll to switch environments
        # B183: previously hardcoded Catppuccin Mocha colours (#1e1e2e,
        # #cdd6f4, #89b4fa) which made the selector look dark even when
        # the user picked a light theme. Use palette colours so it adapts.
        _c = self._c()
        _bg = _c.get("input_bg", "#1e1e2e")
        _fg = _c.get("fg", "#cdd6f4")
        _accent = _c.get("accent", "#89b4fa")
        _accent_hover = _c.get("accent_hover", _c.get("accent", "#b4befe"))
        self.env_selector.setStyleSheet(
            "QComboBox {"
            "  font-size: 14px; font-weight: bold; padding: 4px 12px;"
            f"  background-color: {_bg}; color: {_fg};"
            f"  border: 2px solid {_accent}; border-radius: 6px;"
            "}"
            f"QComboBox:hover {{ border-color: {_accent_hover}; }}"
            "QComboBox::drop-down { border: none; width: 30px; }"
            "QComboBox QAbstractItemView {"
            f"  background-color: {_bg}; color: {_fg};"
            f"  selection-background-color: {_accent}; selection-color: {_bg};"
            "  font-size: 14px; font-weight: bold;"
            f"  border: 1px solid {_accent};"
            "}"
        )
        self.env_selector.addItem(tr("select_environment"), "")
        self.env_selector.setToolTip(trd(UI_TOOLTIPS, "tip", "env_selector", ""))
        self.env_selector.currentIndexChanged.connect(self._on_env_selector_changed)
        row1.addWidget(self.env_selector)

        # Python version label (bold, large)
        self.python_version_label = QLabel("")
        self.python_version_label.setStyleSheet(
            themed("font-size: 15px; font-weight: bold; color: #a6e3a1; padding-left: 8px;")
        )
        row1.addWidget(self.python_version_label)

        # N74 (Bayram, 2026-08-28): the glyph and the width both differ by
        # platform.
        #
        # U+1F5A5 renders as a tidy monochrome monitor in Segoe UI Symbol on
        # Windows, but Noto Color Emoji draws it as a full-colour picture that
        # sits oddly among monochrome controls -- and, being wider, it pushed
        # the label out to "Open Termi". A terminal prompt reads the same
        # everywhere and costs no font luck.
        from src.utils.platform_utils import terminal_icon as _term_icon
        self._env_bar_terminal_btn = QPushButton(f"{_term_icon()}{tr('open_terminal')}")
        self._env_bar_terminal_btn.setObjectName("secondary")
        _fit_w(self._env_bar_terminal_btn, 110)
        self._env_bar_terminal_btn.setToolTip(trd(UI_TOOLTIPS, "tip", "btn_open_terminal", "Open terminal with this environment activated"))
        self._env_bar_terminal_btn.clicked.connect(self._open_terminal_here)
        self._env_bar_terminal_btn.setEnabled(False)
        row1.addWidget(self._env_bar_terminal_btn)

        # F118. The Environments page has had Open Folder on its right-click
        # menu for a while; the Packages page, which is where the user spends
        # the time, had no way to reach the folder at all. Same action, same
        # resolved path -- pipx and poetry keep their environments somewhere
        # the name on screen does not tell you, which is exactly when "show me
        # where this actually is" is worth a click.
        #
        # Plain folder glyph, not a colour emoji: the same font trap the
        # terminal button above documents.
        self._env_bar_folder_btn = QPushButton(f"📁 {tr('open_folder')}")
        self._env_bar_folder_btn.setObjectName("secondary")
        _fit_w(self._env_bar_folder_btn, 110)
        self._env_bar_folder_btn.setToolTip(
            tr("open_env_folder_tip"))
        self._env_bar_folder_btn.clicked.connect(self._open_env_folder_here)
        self._env_bar_folder_btn.setEnabled(False)
        row1.addWidget(self._env_bar_folder_btn)

        self.env_pkg_count = QLabel("")
        self.env_pkg_count.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px; font-weight: bold; padding-left: 12px;")

        # ── Live command strip ──────────────────────────────────────────────
        # The log already boxes every command VenvStudio runs, but the log is
        # not where people look. This puts the last one in the header, next to
        # the env details, so the answer to "what did that button just do?" is
        # always on screen and one click from the clipboard.
        row1.addSpacing(16)

        self.env_cmd_label = QLabel("")
        self.env_cmd_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.env_cmd_label.setStyleSheet(
            themed("color: #f9e2af; "
            f"font-family: Consolas, 'JetBrains Mono', monospace; "
            f"font-size: {self._c()['fs_small']}px; font-weight: bold; "
            f"background: {self._c()['sidebar']}; "
            f"border: 1px solid {self._c()['border']}; border-radius: 6px; "
            f"padding: 6px 10px;")
        )
        # Ceiling so a long command cannot squeeze the env controls on a
        # narrow window; the text is elided before this bites, and the full
        # command is in the tooltip and on the clipboard either way.
        self.env_cmd_label.setMaximumWidth(720)
        self.env_cmd_label.setVisible(False)
        # No stretch factor: the label sizes to its (already elided) text, so
        # hiding it gives the row back to the addStretch() below instead of
        # redistributing space among the env widgets and spreading them out.
        row1.addWidget(self.env_cmd_label)

        # Plain word, not a clipboard emoji: the UI font has no glyph for it
        # and it rendered as an empty box (same trap as the Skip Mirror and
        # Move Up/Down buttons).
        self.env_cmd_copy_btn = QPushButton(tr("copy"))
        self.env_cmd_copy_btn.setObjectName("secondary")
        _fit_w(self.env_cmd_copy_btn, 70)
        self.env_cmd_copy_btn.setToolTip(tr("copy_this_command"))
        self.env_cmd_copy_btn.setVisible(False)
        self.env_cmd_copy_btn.clicked.connect(self._copy_env_cmd)
        row1.addWidget(self.env_cmd_copy_btn)

        # Keeps the row's spare width in one place. Without it the env combo,
        # Python version and Open Terminal button stretched to fill the row
        # whenever no command was showing.
        row1.addStretch()

        env_bar_outer.addLayout(row1)

        # ── Row 2: Info bar — path | disk size | backend | last used ──
        row2 = QHBoxLayout()
        row2.setSpacing(12)
        row2.setContentsMargins(0, 2, 0, 2)

        info_style = f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;"
        separator_style = f"color: {self._c()['border']}; font-size: {self._c()['fs_tiny']}px;"

        self.env_path_label = QLabel("")
        self.env_path_label.setStyleSheet(info_style)
        # B45: no ENV/PROJECT badge here. The caption above the dropdown says
        # "Project:" or "Environment:" already, and repeating it two
        # centimetres below is the same fact twice -- Bayram's point when the
        # caption started changing by itself.
        # Here rather than in the row above, which needs its width for the
        # buttons: in French and Japanese it did not fit a 1024 window.
        self.env_pkg_count.setStyleSheet(info_style)
        row2.addWidget(self.env_pkg_count)
        row2.addWidget(self.env_path_label)

        self._info_sep1 = QLabel("│")
        self._info_sep1.setStyleSheet(separator_style)
        row2.addWidget(self._info_sep1)

        self.env_disk_label = QLabel("")
        self.env_disk_label.setStyleSheet(info_style)
        row2.addWidget(self.env_disk_label)

        self._info_sep2 = QLabel("│")
        self._info_sep2.setStyleSheet(separator_style)
        row2.addWidget(self._info_sep2)

        self.env_backend_label = QLabel("")
        self.env_backend_label.setStyleSheet(info_style)
        row2.addWidget(self.env_backend_label)

        self._info_sep3 = QLabel("│")
        self._info_sep3.setStyleSheet(separator_style)
        row2.addWidget(self._info_sep3)

        self.env_last_used_label = QLabel("")
        self.env_last_used_label.setStyleSheet(info_style)
        row2.addWidget(self.env_last_used_label)

        row2.addStretch()

        # Hide info row initially
        self._info_labels = [
            self.env_path_label, self.env_disk_label,
            self.env_backend_label, self.env_last_used_label,
            self._info_sep1, self._info_sep2, self._info_sep3,
        ]
        for lbl in self._info_labels:
            lbl.setVisible(False)

        env_bar_outer.addLayout(row2)

        # Wrap env_bar in scroll area for low-resolution / small window support
        from PySide6.QtWidgets import QScrollArea as _QSA
        _env_bar_scroll = _QSA()
        _env_bar_scroll.setWidget(self.env_bar)
        _env_bar_scroll.setWidgetResizable(True)
        _env_bar_scroll.setFixedHeight(96)
        _env_bar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        _env_bar_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        _env_bar_scroll.setFrameShape(QFrame.NoFrame)
        layout.addWidget(_env_bar_scroll)

        self.tabs = QTabWidget()
        self.tabs.setUsesScrollButtons(False)

        # Tab definitions — widgets built lazily on first visit
        self._tab_defs = [
            ("launcher",  f"🚀 {tr('app_launcher')}",   None, trd(UI_TOOLTIPS, "tip", "tab_launch", "")),
            ("installed", f"📦 {tr('installed')}",       None, trd(UI_TOOLTIPS, "tip", "tab_installed", "")),
            ("catalog",   f"🛒 {tr('catalog')}",         None, trd(UI_TOOLTIPS, "tip", "tab_catalog", "")),
            ("presets",   f"⚡ {tr('presets')}",         None, trd(UI_TOOLTIPS, "tip", "tab_presets", "")),
            ("manual",    f"⌨️ {tr('manual_install')}",  None, trd(UI_TOOLTIPS, "tip", "tab_manual", "")),
        ]
        self._tab_built = {}

        # Add placeholder tabs immediately
        #
        # B204: these are the same placeholders _update_tabs_for_env_type
        # puts back when it rebuilds the bar, and they carry the tab key so
        # _ensure_tab_built can tell which tab a bar position belongs to.
        self._tab_placeholders = {}
        for i, (key, label, widget, tooltip) in enumerate(self._tab_defs):
            self.tabs.addTab(self._tab_placeholder(key), label)
            self.tabs.setTabToolTip(i, tooltip)

        # Build launcher tab immediately (first visible tab)
        self._ensure_tab_built(0)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tabs)

        # Status bar with cancel button
        self.status_bar = QFrame()
        self.status_bar.setFixedHeight(44)
        status_layout = QHBoxLayout(self.status_bar)
        status_layout.setContentsMargins(12, 4, 12, 4)

        self.status_label = QLabel(tr("select_env_for_packages"))
        self.status_label.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_small']}px;")
        status_layout.addWidget(self.status_label, 1)

        self.cancel_btn = QPushButton(f"⛔ {tr('cancel')}")
        self.cancel_btn.setObjectName("danger")
        _fit_w(self.cancel_btn, 100)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel_operation)
        status_layout.addWidget(self.cancel_btn)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(200)
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 0)
        status_layout.addWidget(self.progress_bar)

        layout.addWidget(self.status_bar)

    def _append_log(self, text: str):
        """Append colored HTML lines to output log.

        B31: lines are also collected into `_log_run_lines`, so the run can be
        written to the per-environment history when it finishes. Collecting
        here rather than at the source means every producer is covered without
        each having to remember.
        """
        if not hasattr(self, "_log_run_lines"):
            self._log_run_lines = []
        for _l in text.split("\n"):
            self._log_run_lines.append(_l.rstrip())

        def _escape(s):
            """Simple HTML escape — avoids 'import html' which PyInstaller may exclude."""
            return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

        for line in text.split("\n"):
            t = line.rstrip()
            if not t:
                self.output_log.append("")
                continue
            escaped = _escape(t)
            tl = t.lower()
            if t.startswith(("✅", "Successfully")) or "successfully installed" in tl:
                color = "#a6e3a1"
            elif t.startswith(("❌", "ERROR")) or "failed" in tl or "error" in tl:
                color = "#f38ba8"
            elif t.startswith(("⚠️", "WARNING")) or "warning" in tl:
                color = "#f9e2af"
            elif t.startswith("⛔") or "cancel" in tl:
                color = "#fab387"
            elif t.startswith(("💡", "   ", "Collecting")):
                color = "#89dceb"
            elif t.startswith(("📦", "🔄", "⬇", "Downloading", "Installing")):
                color = "#89b4fa"
            elif t.startswith("Requirement already"):
                color = "#6c7086"
            else:
                color = "#cdd6f4"
            self.output_log.append(themed(f'<span style="color:{color};">') + f'{escaped}</span>')

    # ── Manual Install history (B31) ──────────────────────────────────────

    def _log_run_begin(self, title: str = ""):
        """Start a new run: show a heading instead of wiping what came before.

        The old code called output_log.clear() here. Bayram asked for the
        opposite -- the previous runs are the useful part -- so earlier output
        stays on screen with the new run marked off below it.
        """
        import datetime
        self._log_run_lines = []
        self._log_run_title = title or ""
        _stamp = datetime.datetime.now().strftime("%H:%M:%S")
        if self.output_log.toPlainText().strip():
            self.output_log.append("")
        self.output_log.append(
            themed('<span style="color:#6c7086;">') +
            f'──────── {_stamp}  {title} ────────</span>')

    def _log_run_end(self):
        """Store the finished run against the current environment."""
        _lines = [l for l in getattr(self, "_log_run_lines", []) if l.strip()]
        self._log_run_lines = []
        if not _lines:
            return
        _env = self._current_env_path()
        if not _env:
            return
        try:
            from src.gui.install_history import add_run
            add_run(_env, getattr(self, "_log_run_title", ""), _lines)
        except Exception:
            pass

    def _current_env_path(self):
        """The environment the panel is showing, or "" when there is none."""
        try:
            _pm = getattr(self, "pip_manager", None)
            if _pm is not None and getattr(_pm, "venv_path", None):
                return str(_pm.venv_path)
        except Exception:
            pass
        return ""

    def _restore_install_log(self):
        """Redraw this environment's saved runs into the output pane.

        Called when the selected environment changes, so switching to `nlp`
        shows what happened in `nlp` rather than whatever `ml` printed a minute
        ago.
        """
        if not hasattr(self, "output_log"):
            return
        _env = self._current_env_path()
        self.output_log.clear()
        if not _env:
            return
        try:
            from src.gui.install_history import load_runs
            runs = load_runs(_env)
        except Exception:
            runs = []
        if not runs:
            return
        for run in runs:
            self.output_log.append(
                themed('<span style="color:#6c7086;">') +
                f'──────── {run.get("time", "")}  {run.get("title", "")} '
                f'────────</span>')
            self._append_log("\n".join(run.get("lines", [])))
        # Lines redrawn from history must not be saved back as a new run.
        self._log_run_lines = []
        self.output_log.append(
            themed('<span style="color:#6c7086;">') +
            '──────── end of saved history ────────</span>')
        _sb = self.output_log.verticalScrollBar()
        _sb.setValue(_sb.maximum())

    def _clear_install_history(self):
        """Forget this environment's stored output, after asking."""
        from PySide6.QtWidgets import QMessageBox
        _env = self._current_env_path()
        if not _env:
            return
        try:
            from src.gui.install_history import load_runs, clear_env
        except Exception:
            return
        _n = len(load_runs(_env))
        if not _n:
            self.output_log.clear()
            return
        if QMessageBox.question(
                self, tr("clear_install_history"),
                tr("forget_the_saved_run_s_for").format(n=_n),
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        clear_env(_env)
        self.output_log.clear()

    def _copy_output_log(self):
        """Copy output log content to clipboard."""
        text = self.output_log.toPlainText().strip()
        if text:
            QApplication.clipboard().setText(text)
            self._copy_log_btn.setText(f"✅ {tr('copied')}")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(2000, lambda: self._copy_log_btn.setText(f"📋 {tr('copy_log')}"))

    # ── Public Methods ──

    def _get_pkg_cache_key(self) -> str:
        if not self.pip_manager:
            return ""
        # B175 perf fix: use venv_manager's normalised cache key.
        try:
            from src.core.venv_manager import VenvManager  # noqa: F401
            vm = self._get_venv_manager()
            return "pkg_list:" + vm._cache_key(self.pip_manager.venv_path)
        except Exception:
            return "pkg_list:" + str(self.pip_manager.venv_path).replace("\\", "/")

    def _load_pkg_cache(self):
        try:
            from src.core.venv_manager import VenvManager
            from src.core.config_manager import ConfigManager
            vm = self._get_venv_manager()
            entry = vm._load_all_cache().get(self._get_pkg_cache_key())
            if not entry or entry.get("needs_refresh", 1) == 1:
                return None
            return entry.get("packages")
        except Exception:
            return None

    def _save_pkg_cache(self, packages):
        try:
            from src.core.venv_manager import VenvManager
            from src.core.config_manager import ConfigManager
            vm = self._get_venv_manager()
            all_cache = vm._load_all_cache()
            key = self._get_pkg_cache_key()
            all_cache[key] = {
                "packages": [{"name": p.name, "version": p.version} for p in packages],
                "needs_refresh": 0,
            }
            vm._save_all_cache(all_cache)
            try:
                from src.utils.logger import get_logger
                get_logger("venvstudio.pkg_cache").debug(
                    f"💾 [PkgCache] SAVED key={_fmt_path(key)} count={len(packages)}"
                )
            except Exception:
                pass
        except Exception as _e:
            try:
                import traceback
                from src.utils.logger import get_logger
                _tb = traceback.format_exc()
                get_logger("venvstudio.pkg_cache").warning(
                    f"⚠️ [PkgCache] SAVE FAILED: {type(_e).__name__}: {_e}\n{_tb}"
                )
            except Exception:
                pass

    def _invalidate_pkg_cache(self):
        try:
            from src.core.venv_manager import VenvManager
            from src.core.config_manager import ConfigManager
            vm = self._get_venv_manager()
            all_cache = vm._load_all_cache()
            key = self._get_pkg_cache_key()
            if key in all_cache:
                all_cache[key]["needs_refresh"] = 1
            else:
                all_cache[key] = {"needs_refresh": 1}
            vm._save_all_cache(all_cache)
        except Exception:
            pass

    def _invalidate_env_cache(self) -> None:
        """Invalidate cache for current env so env list refreshes correctly."""
        if not hasattr(self, "_current_venv_path") or not self._current_venv_path:
            return
        try:
            from src.core.venv_manager import VenvManager
            from src.core.config_manager import ConfigManager
            vm = self._get_venv_manager()
            vm.invalidate_cache(self._current_venv_path)
        except Exception:
            pass

    def _update_terminal_tooltip(self):
        """Show the REAL, type-aware activation command for the current env."""
        btn = getattr(self, "_env_bar_terminal_btn", None)
        path = getattr(self, "_current_venv_path", None)
        if btn is None or not path:
            return
        import os as _os
        et = getattr(self, "_current_env_type", "venv") or "venv"
        p = str(path)
        if et == "conda":
            cmd = f"micromamba activate {p}"
        elif et == "poetry":
            cmd = "poetry shell   (inside the project)"
        elif et in ("pipx", "system_tools"):
            cmd = "pipx-managed — apps run directly, no activation needed"
        elif _os.name == "nt":
            cmd = f"{p}\\Scripts\\Activate.ps1"
        else:
            cmd = f"source {p}/bin/activate"
        btn.setToolTip(
            "🖥️ " + tr("open_a_terminal_with_this_env").format(et=et, cmd=cmd)
        )

    def _open_env_folder_here(self):
        """Open the selected environment's folder (F118).

        The Packages page knows the resolved path already -- it is what every
        pip command here runs against -- so this does not re-derive it from
        the name. That matters for pipx and poetry, where the folder on disk
        has nothing to do with the label on screen; sending the user to
        ~/venv/<name> would open the wrong directory, or none.

        It does NOT delegate to MainWindow._open_env_folder, tempting as that
        is: that method reads the selection in the Environments TABLE, and
        this page has an environment selector of its own. The two disagree
        the moment the user switches environments here, and the button would
        quietly open the other environment's folder.
        """
        _p = getattr(self, "_current_venv_path", None)
        if not _p:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr("no_environment"),
                                tr("please_select_an_environment_first"))
            return
        try:
            import sys as _sys
            from src.utils.platform_utils import open_folder
            _ok, _msg = open_folder(_p)
            if not _ok:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(self, tr("open_folder"), _msg)
                return
            _opener = ("explorer" if _sys.platform == "win32"
                       else "open" if _sys.platform == "darwin"
                       else "xdg-open")
            self._show_command_hint("Open Folder", f'{_opener} "{_p}"')
        except Exception as _e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, tr("error"), tr("could_not_open_folder").format(e=_e))

    def _open_terminal_here(self):
        """Open terminal with current venv activated."""
        if not hasattr(self, "_current_venv_path") or not self._current_venv_path:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr("no_environment"), tr("please_select_an_environment_first"))
            return
        try:
            from src.utils.platform_utils import open_terminal_at, list_pipx_apps
            from src.core.config_manager import ConfigManager
            # B86 (Bayram, 2026-09-08: "settings altinda CMD secince bu
            # sefer hepsi PowerShell de kaliyor!!!!!"). This read the
            # key "terminal_type", which the second, now-deleted
            # dropdown used to write. Settings writes "default_terminal",
            # so with default_terminal='cmd' and a stale
            # terminal_type='powershell' still in the config, this line
            # handed the old value straight to open_terminal_at and it
            # won. Measured exactly that way on his machine.
            #
            # get_configured_terminal() is the ONE reader: right key,
            # legacy fallback only when the new key is absent. Asking it
            # rather than passing "" keeps the log line below truthful.
            from src.utils.platform_utils import get_configured_terminal
            terminal_type = get_configured_terminal()
            env_type = getattr(self, "_current_env_type", "venv")
            target_path = self._current_venv_path
            target_env_type = env_type
            # A pipx "env" is really a home directory holding many
            # independent app venvs -- there's no single Python to activate
            # at that top level. Resolve to ONE specific app venv (asking
            # the user if there's more than one) and activate THAT the same
            # way any venv is activated, instead of just cd-ing into the home.
            if env_type == "pipx":
                _apps = list_pipx_apps(self._current_venv_path)
                if len(_apps) == 1:
                    target_path = Path(_apps[0][1])
                    target_env_type = "venv"
                elif len(_apps) > 1:
                    from PySide6.QtWidgets import QInputDialog
                    # A plain "open here, no activation" option leads the
                    # list and is the default -- all Python apps under one
                    # pipx home are typically the same interpreter version,
                    # so sometimes you just want the folder, not any one
                    # app's venv activated.
                    _HOME_CHOICE = f"📁 {self._current_venv_path} (no activation)"
                    _names = [_HOME_CHOICE] + [n for n, _ in _apps]
                    _choice, _ok = QInputDialog.getItem(
                        self, "Open Terminal",
                        "Open the pipx folder as-is, or activate one app's venv?",
                        _names, 0, False)
                    if not _ok:
                        return
                    if _choice == _HOME_CHOICE:
                        target_path = self._current_venv_path
                        target_env_type = "pipx"
                    else:
                        target_path = Path(dict(_apps)[_choice])
                        target_env_type = "venv"
                # else: no app venvs found -- fall through, cd into the
                # pipx home as before (honest: nothing to activate).
            from src.utils.logger import get_logger
            from src.core.venv_manager_common import _fmt_path
            get_logger("venvstudio.gui.terminal").info(
                f"🖥️ [Terminal] Opening at {_fmt_path(target_path)} "
                f"(env_type={target_env_type}, terminal_type={terminal_type or 'auto'})"
            )
            from src.gui.off_ui import off_ui
            if off_ui(open_terminal_at, target_path, terminal_type,
                      env_type=target_env_type) is False:
                # It used to say nothing at all when no terminal opened.
                raise RuntimeError(ui_text("no terminal program was found"))
        except Exception as e:
            from src.utils.logger import get_logger
            get_logger("venvstudio.gui.terminal").warning(
                f"⚠️ [Terminal] Could not open terminal: {e}"
            )
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr("error"), tr("could_not_open_terminal").format(e=e))

    def _c(self) -> dict:
        """Return current theme color palette with font hierarchy."""
        from src.gui.styles import get_colors
        from src.core.config_manager import ConfigManager
        cfg = self.config if self.config else __import__("src.core.config_manager", fromlist=["ConfigManager"]).ConfigManager()
        theme = cfg.get("theme", "dark")
        font_size = cfg.get("font_secondary_size", 13) or cfg.get("font_size", 13)
        primary_size = cfg.get("font_primary_size", 22)
        tertiary_size = cfg.get("font_tertiary_size", 11)
        return get_colors(theme, font_size, primary_size, tertiary_size)

