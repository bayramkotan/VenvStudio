"""
VenvStudio - Environment Creation Dialog
With progress bar, status messages, and cancel support
"""

from src.utils.platform_utils import (  # B149
    env_context as _ectx, panel_env_label as _plbl)
from src.utils.i18n import tr
import sys

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QCheckBox, QPushButton, QFileDialog, QMessageBox,
    QGroupBox, QFormLayout, QProgressBar, QSizePolicy, QWidget, QTextEdit,
    QMenu,
)
from PySide6.QtCore import Qt, Signal, QThread

# Terminal banners — shown when conda/poetry/uv/pipx envs are created
try:
    from src.utils.logger import banner_start, banner_success, banner_error
except Exception:
    def banner_start(*a, **k): pass
    def banner_success(*a, **k): pass
    def banner_error(*a, **k): pass

# B151: suppress Windows console flash on all subprocess calls
try:
    from src.utils.platform_utils import subprocess_args
except Exception:
    def subprocess_args(**kw): return kw


from src.utils.platform_utils import (  # B149
    env_context as _ectx, panel_env_label as _plbl)
from src.gui.workers import CreateWorker


# ── N56 (Bayram, 2026-08-18) ─────────────────────────────────────────────
# Creation used to hard-stop with "Environment 'X' already exists at <path>"
# whenever the target directory existed on disk -- even when that directory
# was NOT a tracked environment and did not appear in the environments table
# at all. A leftover folder, an empty directory, or an unrelated folder that
# happened to share the name left the user with no way forward and no way to
# tell which folder was even meant (the inline label elides long paths).
#
# Now the path is classified and the user is asked. Deleting is irreversible,
# so the three cases are deliberately NOT treated alike:
#   * empty directory   -> removed silently; nothing is at stake
#   * looks like an env -> confirm, default Cancel
#   * unrelated content -> confirm, default Cancel, and the dialog LISTS what
#                          is about to be destroyed so the user can recognise
#                          a folder they did not mean to point at
# Nothing is ever deleted without an explicit click, and venv_manager's own
# guard is left untouched -- by the time we return True the path is gone, so
# the core check still passes and still protects the non-GUI paths (CLI).
def _looks_like_python_env(p) -> bool:
    """True if the directory carries the fingerprints of a Python env."""
    try:
        return any([
            (p / "pyvenv.cfg").is_file(),
            (p / "conda-meta").is_dir(),
            (p / "Scripts" / "python.exe").is_file(),
            (p / "bin" / "python").exists(),
            (p / "bin" / "python3").exists(),
        ])
    except OSError:
        return False


def _confirm_existing_path(parent, name: str, path) -> bool:
    """Ask the user what to do about an existing path. True = go ahead.

    Returns True only when the path is clear afterwards, so callers can treat
    a True as "the target directory does not exist any more".
    """
    import shutil as _shutil
    from pathlib import Path as _P

    p = _P(str(path))
    if not p.exists():
        return True

    if not p.is_dir():
        QMessageBox.critical(
            parent, tr("path_is_not_a_directory"),
            tr("cannot_be_created_because_a_file").format(name=name, p=p))
        return False

    try:
        entries = sorted(x.name for x in p.iterdir())
    except OSError as e:
        QMessageBox.critical(
            parent, tr("cannot_read_directory"),
            tr("the_folder_at_could_not_be").format(p=p, e=e))
        return False

    # Empty leftovers are not worth a prompt.
    if not entries:
        try:
            p.rmdir()
            return True
        except OSError as e:
            QMessageBox.critical(
                parent, tr("cannot_remove_empty_folder"),
                tr("the_empty_folder_at_could_not").format(p=p, e=e))
            return False

    is_env = _looks_like_python_env(p)
    if is_env:
        headline = tr("msg.env_exists_headline")
    else:
        headline = tr("msg.folder_exists_headline").format(n=len(entries))

    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle(tr("already_exists").format(name=name))
    box.setText(headline)
    # The full path goes here rather than in the inline status label, which
    # elides it -- the user has to see WHICH folder they are agreeing to lose.
    box.setInformativeText(tr("msg.delete_path_warning").format(p=p))
    box.setDetailedText(tr("msg.contents") + "\n" + "\n".join(entries[:200]) +
                        ("\n..." if len(entries) > 200 else ""))
    delete_btn = box.addButton(tr("btn.delete_and_recreate"), QMessageBox.DestructiveRole)
    cancel_btn = box.addButton(tr("cancel"), QMessageBox.RejectRole)
    box.setDefaultButton(cancel_btn)
    box.exec()

    if box.clickedButton() is not delete_btn:
        return False

    # Second gate: make the user TYPE the folder name (Bayram, 2026-08-18).
    # One misplaced click on a DestructiveRole button should not be able to
    # wipe a folder the user did not mean to point at. Typing the name is
    # slow on purpose -- it forces the user to read the path first, and it
    # cannot be satisfied by muscle memory the way Enter-on-a-button can.
    from PySide6.QtWidgets import QInputDialog
    _typed, _ok = QInputDialog.getText(
        parent, "Confirm deletion",
        f"This will permanently delete:\n{p}\n\n"
        f"Type the folder name to confirm:  {p.name}")
    if not _ok:
        return False
    if _typed.strip() != p.name:
        QMessageBox.information(
            parent, tr("not_deleted"),
            tr("the_name_you_typed_did_not").format(name=p.name))
        return False

    try:
        _shutil.rmtree(p)
    except OSError as e:
        QMessageBox.critical(
            parent, tr("delete_failed"),
            tr("the_folder_at_could_not_be_2").format(p=p, e=e))
        return False
    return True


class EnvCreateDialog(QDialog):
    """Dialog for creating a new virtual environment."""

    env_created = Signal(str)
    _modern_done_signal  = Signal()      # N7: Hatch/PDM/Pixi success
    _modern_error_signal = Signal(str)   # N7: Hatch/PDM/Pixi failure

    def _status_style(self, kind: str = "accent", size: int = 15) -> str:
        """Stylesheet for status_label, from the palette.

        B120: this label was styled in eight places with two Catppuccin hex
        values between them, so it stayed blue-on-anything under a light
        theme. `kind` names the meaning -- accent, success, warning, danger,
        fg_muted -- and the theme supplies the colour.
        """
        from src.gui.styles import get_colors as _gc
        _c = _gc(self.config.get("theme", "dark"))
        return (f"color: {_c.get(kind, _c['accent'])}; font-size: {size}px; "
                f"font-weight: bold;")

    def __init__(self, venv_manager, config_manager, parent=None):
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.config = config_manager
        self.pythons = []   # populated async after show
        self.worker = None
        self._modern_name  = ""
        self._modern_etype = ""
        self._modern_path  = ""

        # N7: Connect modern env signals once here — safe for repeated calls
        self._modern_done_signal.connect(self._on_modern_done)
        self._modern_error_signal.connect(self._on_modern_error)

        self.setWindowTitle(tr("create_new_environment"))
        self.setMinimumSize(1060, 620)
        self.resize(1120, 680)
        self.setModal(True)
        self._setup_ui()

        # Load pythons async so dialog opens instantly
        from PySide6.QtCore import QTimer
        QTimer.singleShot(100, self._load_pythons_async)

    def _load_pythons_async(self):
        """Populate python combo in background after dialog is shown."""
        from src.utils.platform_utils import find_system_pythons
        self.pythons = find_system_pythons()
        self._populate_python_combo()

    def _populate_python_combo(self):
        """Fill python combo with found Python installations."""
        import os, shutil, sys, subprocess
        self.python_combo.clear()

        seen_real = {}
        for version, path in self.pythons:
            norm = os.path.normpath(path)
            try:
                real = os.path.realpath(path)
            except OSError:
                real = norm
            if real in seen_real:
                if len(norm) < len(seen_real[real][1]):
                    seen_real[real] = (version, norm)
            else:
                seen_real[real] = (version, norm)

        listed_paths = set()
        for _real, (version, norm) in seen_real.items():
            self.python_combo.addItem(f"Python {version}", norm)
            listed_paths.add(os.path.normcase(norm))

        # System Default — insert at top
        _sys_py = shutil.which("python") or shutil.which("python3") or sys.executable
        _sys_ver = ""
        try:
            r = subprocess.run([_sys_py, "--version"],
                               **subprocess_args(capture_output=True, text=True, timeout=3))
            _sys_ver = (r.stdout.strip() or r.stderr.strip()).replace("Python ", "")
        except Exception:
            pass
        _sys_label = f"System Default (Python {_sys_ver})" if _sys_ver else "System Default"
        self.python_combo.insertItem(0, _sys_label, "")
        self.python_combo.setCurrentIndex(0)

        for entry in self.config.get("custom_pythons", []):
            raw_path = entry.get("path", "")
            if not raw_path:
                continue
            norm = os.path.normpath(raw_path)
            if os.path.normcase(norm) in listed_paths:
                continue
            listed_paths.add(os.path.normcase(norm))
            self.python_combo.addItem(tr("python_custom").format(p0=entry.get('version','?')), norm)

        try:
            from src.core.python_downloader import get_installed_pythons
            for py in get_installed_pythons():
                exe_path = os.path.normpath(str(py["python_exe"]))
                if os.path.normcase(exe_path) in listed_paths:
                    continue
                listed_paths.add(os.path.normcase(exe_path))
                self.python_combo.addItem(
                    tr("python_downloaded").format(p0=py.get('version','?')), exe_path)
        except Exception:
            pass

        # B1 (Bayram, 2026-08-27): the last entry opens the Python installer.
        # Someone who gets this far has already looked for the version they
        # wanted and not found it, so the way to get it belongs HERE, at the
        # bottom of the list they just read -- not in Settings, three pages
        # away, where they would have to know to look.
        #
        # "__install__" is an identifier and stays English. B273 was the
        # whole of v1.6.130: a translated word used as combo data broke every
        # non-English build, silently.
        self.python_combo.insertSeparator(self.python_combo.count())
        self.python_combo.addItem("⬇ " + tr("install_other_versions"),
                                  "__install__")

        self._on_python_changed(0)

    def _open_python_installer_from_combo(self):
        """Open the installer, then rebuild the list and keep the old pick.

        Rebuilding is the point: a version installed here has to appear in
        the combo without closing the dialog, or the user is sent round the
        loop again.
        """
        _previous = self.python_combo.currentData()
        try:
            from src.gui.settings_python_download import PythonDownloadDialog
            PythonDownloadDialog(self).exec()
        except Exception as _exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, tr("error"), str(_exc))

        try:
            from src.utils.platform_utils import find_system_pythons
            self.pythons = find_system_pythons()
        except Exception:
            pass
        self._populate_python_combo()

        _at = self.python_combo.findData(_previous) if _previous else 0
        self.python_combo.setCurrentIndex(_at if _at >= 0 else 0)

    def _setup_ui(self):
        # B120: imported at the TOP of this method, not halfway down.
        # A name assigned anywhere in a function is local to the whole
        # function, so widgets styled before the import line raised
        # UnboundLocalError -- which is exactly how the Create
        # Environment dialog crashed once already.
        from src.gui.styles import get_colors as _gc_ui
        root = QVBoxLayout(self)
        root.setSpacing(14)
        root.setContentsMargins(24, 20, 24, 20)

        # Title
        title = QLabel(tr("create_new_environment"))
        title.setObjectName("header")
        root.addWidget(title)

        self.subtitle_label = QLabel(tr("setup_fresh_venv"))
        subtitle = self.subtitle_label
        subtitle.setObjectName("subheader")
        root.addWidget(subtitle)

        # Horizontal body
        body = QHBoxLayout()
        body.setSpacing(16)

        # LEFT: form + options
        left = QVBoxLayout()
        left.setSpacing(10)

        form_group = QGroupBox(tr("env_settings"))
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        form_layout.setLabelAlignment(Qt.AlignLeft)
        form_layout.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText(tr("e_g_my_project_data_science"))
        self.name_input.returnPressed.connect(self._create)
        # Live-refresh the example commands card as the user types the name
        self.name_input.textChanged.connect(
            lambda _t: self._on_env_type_changed(self.env_type_combo.currentIndex())
            if hasattr(self, "env_type_combo") else None
        )
        self._name_form_label = QLabel(tr("name"))
        form_layout.addRow(self._name_form_label, self.name_input)

        loc_layout = QHBoxLayout()
        loc_layout.setSpacing(8)
        self.location_label = QLabel(str(self.config.get_venv_base_dir()))
        self.location_label.setStyleSheet(
            f"color: {_gc_ui(self.config.get('theme', 'dark'))['fg_muted']}; "
            f"font-size: 12px;")
        self.location_label.setMinimumWidth(120)
        loc_layout.addWidget(self.location_label, 1)
        change_btn = QPushButton(tr("browse"))
        change_btn.setObjectName("secondary")
        change_btn.setFixedHeight(28)
        # N75: 80px was measured under Segoe UI; Cantarell needs more and
        # the label came out as "Brows". Keep 80 as the floor.
        from src.utils.platform_utils import fit_button_width as _fit_w
        _fit_w(change_btn, 80)
        change_btn.setToolTip(tr("browse_for_a_different_folder"))
        change_btn.setFocusPolicy(Qt.NoFocus)
        change_btn.setDefault(False)
        change_btn.setAutoDefault(False)
        change_btn.clicked.connect(self._change_location)
        loc_layout.addWidget(change_btn)

        # N12 (2026-08-14): pick a custom location for just THIS
        # environment, without permanently changing the default
        # base_dir the way the Browse button above does. Recent
        # locations accumulate automatically (see _change_location)
        # so repeat custom locations are one click away.
        self.recent_loc_btn = QPushButton("🕐 " + tr("recent"))
        self.recent_loc_btn.setObjectName("secondary")
        self.recent_loc_btn.setFixedHeight(28)
        self.recent_loc_btn.setToolTip(tr("use_a_recently_used_custom_location"))
        self.recent_loc_btn.setFocusPolicy(Qt.NoFocus)
        self.recent_loc_btn.setDefault(False)
        self.recent_loc_btn.setAutoDefault(False)
        self.recent_loc_btn.clicked.connect(self._show_recent_locations_menu)
        # No fixed width here, but the clock emoji is drawn wide by
        # Noto Color Emoji and squeezed the label; ask for what it needs.
        _fit_w(self.recent_loc_btn, 0)
        self._update_recent_loc_btn_visibility()
        loc_layout.addWidget(self.recent_loc_btn)
        form_layout.addRow(tr("location_2") + ":", loc_layout)

        # ── Environment Type ──────────────────────────────────────────────
        from PySide6.QtWidgets import QComboBox as _QCB
        self.env_type_combo = _QCB()
        self.env_type_combo.addItem("🦎 " + tr("conda_environment_micromamba"), "conda")
        self.env_type_combo.addItem("🏗️ " + tr("hatch_environment"), "hatch")
        self.env_type_combo.addItem("📦 " + tr("pdm_environment"), "pdm")
        self.env_type_combo.addItem("🧰 " + tr("pipx_environment"), "pipx")
        self.env_type_combo.addItem("🌊 " + tr("pixi_environment"), "pixi")
        self.env_type_combo.addItem("📜 " + tr("poetry_environment"), "poetry")
        self.env_type_combo.addItem("🐍 " + tr("python_virtual_environment"), "venv")
        self.env_type_combo.addItem("⚡ " + tr("uv_environment"), "uv")
        # Tool Environment removed — system apps accessible from all env types
        self.env_type_combo.setToolTip(
            tr("python_venv_isolated_python_environment_with")
        )
        self.env_type_combo.currentIndexChanged.connect(self._on_env_type_changed)
        form_layout.addRow(tr("type") + ":", self.env_type_combo)
        # ─────────────────────────────────────────────────────────────────

        # Pre-select default env type from settings
        try:
            default_et = self.config.get("default_env_type", "venv")
            et_idx = self.env_type_combo.findData(default_et)
            if et_idx >= 0:
                self.env_type_combo.setCurrentIndex(et_idx)
        except Exception:
            pass

        # ── Conda options row (hidden by default) ─────────────────────────
        from PySide6.QtWidgets import QWidget as _QW2
        self.conda_row_widget = _QW2()
        _conda_layout = QVBoxLayout(self.conda_row_widget)
        _conda_layout.setContentsMargins(0, 0, 0, 4)
        _conda_layout.setSpacing(4)

        # Python version for conda env
        _conda_py_row = QHBoxLayout()
        _conda_py_label = QLabel("Python:")
        _conda_py_label.setMinimumWidth(80)
        _conda_py_row.addWidget(_conda_py_label)
        self.conda_python_combo = _QCB()
        self.conda_python_combo.addItem(tr("no_python_tools_only"), "")
        for pyver in ("3.13", "3.12", "3.11", "3.10", "3.9"):
            self.conda_python_combo.addItem(f"Python {pyver}", pyver)
        self.conda_python_combo.setCurrentIndex(1)  # default 3.13
        # Redraw the educational panel when the conda Python changes, so the
        # 'micromamba create ... python=X' hint matches the real selection.
        self.conda_python_combo.currentIndexChanged.connect(
            lambda _i: self._on_env_type_changed(
                self.env_type_combo.currentIndex())
            if hasattr(self, "env_type_combo") else None)
        _conda_py_row.addWidget(self.conda_python_combo, 1)
        _conda_layout.addLayout(_conda_py_row)

        # Conda channels info
        _conda_note = QLabel(
            "📦 " + tr("uses_conda_forge_channel_installs_r")
        )
        _conda_note.setStyleSheet(
            f"color: {_gc_ui(self.config.get('theme', 'dark'))['fg_muted']}; "
            f"font-size: 11px;")
        _conda_note.setWordWrap(True)
        _conda_layout.addWidget(_conda_note)

        self.conda_row_label = QLabel("Conda:")
        self.conda_row_widget.setVisible(False)
        self.conda_row_label.setVisible(False)
        form_layout.addRow(self.conda_row_label, self.conda_row_widget)
        # ─────────────────────────────────────────────────────────────────

        self.python_combo = QComboBox()
        self.python_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.python_combo.addItem(tr("loading_python_installations"), "")

        # Python row
        from PySide6.QtWidgets import QWidget as _QW
        self.python_label_widget = QLabel("Python:")

        _py_inner = _QW()
        _py_inner_layout = QVBoxLayout(_py_inner)
        _py_inner_layout.setContentsMargins(0, 0, 0, 0)
        _py_inner_layout.setSpacing(2)
        _py_inner_layout.addWidget(self.python_combo)

        self.python_path_label = QLabel("")
        self.python_path_label.setStyleSheet(
            f"color: {_gc_ui(self.config.get('theme', 'dark'))['fg_muted']}; "
            f"font-size: 11px;")
        self.python_path_label.setWordWrap(False)
        self.python_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        _py_inner_layout.addWidget(self.python_path_label)

        form_layout.addRow(self.python_label_widget, _py_inner)

        form_group.setLayout(form_layout)
        form_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        left.addWidget(form_group)

        # ── Tool status note (uv/poetry/pipx only) ────────────────────────
        self.tool_status_widget = QWidget()
        _ts_layout = QHBoxLayout(self.tool_status_widget)
        _ts_layout.setContentsMargins(4, 0, 4, 0)
        _ts_layout.setSpacing(8)

        self.tool_status_label = QLabel("")
        self.tool_status_label.setStyleSheet(self._status_style("warning", 11))
        _ts_layout.addWidget(self.tool_status_label, 1)

        self.tool_install_user_btn = QPushButton(tr("install"))
        self.tool_install_user_btn.setObjectName("secondary")
        self.tool_install_user_btn.setFixedHeight(26)
        self.tool_install_user_btn.setFocusPolicy(Qt.NoFocus)
        self.tool_install_user_btn.setDefault(False)
        self.tool_install_user_btn.setAutoDefault(False)
        self.tool_install_user_btn.setVisible(False)
        self.tool_install_user_btn.clicked.connect(
            lambda: self._install_tool("user"))
        _ts_layout.addWidget(self.tool_install_user_btn)

        # N64: the "Install for System" button is gone -- the install is
        # per-user either way, so offering the choice only invited a UAC
        # prompt for nothing. Kept as a hidden placeholder so the code
        # below that shows/hides/disables it needs no changes.
        self.tool_install_system_btn = QPushButton("")
        self.tool_install_system_btn.setVisible(False)

        self.tool_status_widget.setVisible(False)
        left.addWidget(self.tool_status_widget)
        # ─────────────────────────────────────────────────────────────────

        self.python_combo.currentIndexChanged.connect(self._on_python_changed)
        self._on_python_changed(0)  # İlk seçimi göster

        self.options_group = QGroupBox(tr("options"))
        options_layout = QVBoxLayout()
        self.upgrade_pip_cb = QCheckBox(tr("upgrade_pip"))
        self.upgrade_pip_cb.setChecked(True)
        options_layout.addWidget(self.upgrade_pip_cb)
        self.system_packages_cb = QCheckBox(tr("include_system_packages"))
        self.system_packages_cb.setChecked(False)
        options_layout.addWidget(self.system_packages_cb)
        self.options_group.setLayout(options_layout)
        left.addWidget(self.options_group)
        left.addStretch()

        body.addLayout(left, stretch=3)

        # RIGHT: terminal (always visible, never causes resize)
        right_group = QGroupBox(tr("progress"))
        right_inner = QVBoxLayout()
        right_inner.setSpacing(8)

        self.status_label = QLabel(tr("ready_2"))
        self.status_label.setStyleSheet(
            self._status_style("fg_muted", 14) + " padding: 2px 0;")
        right_inner.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        right_inner.addWidget(self.progress_bar)

        # Progress message label (above hints)
        self.progress_msg_label = QLabel("")
        self.progress_msg_label.setWordWrap(True)
        _PC = _gc_ui(self.config.get("theme", "dark"))
        self.progress_msg_label.setStyleSheet(
            f"color: {_PC['accent']}; font-size: 16px; font-weight: bold; "
            f"padding: 3px 4px;"
        )
        self.progress_msg_label.setVisible(False)
        right_inner.addWidget(self.progress_msg_label)

        # Hints panel — rich HTML, stays visible always
        self.cmd_label = QTextEdit()
        self.cmd_label.setReadOnly(True)
        self.cmd_label.setStyleSheet(
            f"background-color: {_PC['input_bg']}; "
            f"border: 1px solid {_PC['border']}; "
            f"border-radius: 8px; padding: 4px; color: {_PC['fg']}; "
            f"font-family: Consolas, monospace; font-size: 17px;"
        )
        self.cmd_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.cmd_label.setHtml(
            f"<p style='color:{_PC['fg_muted']};font-size:12px;padding:8px;'>"
            "💡 Select an environment type to see terminal commands.</p>"
        )
        right_inner.addWidget(self.cmd_label, stretch=1)

        right_group.setLayout(right_inner)
        right_group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        body.addWidget(right_group, stretch=7)

        root.addLayout(body, stretch=1)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.cancel_btn = QPushButton(tr("cancel"))
        self.cancel_btn.setObjectName("secondary")
        self.cancel_btn.setAutoDefault(False)
        self.cancel_btn.clicked.connect(self._on_cancel)
        btn_layout.addWidget(self.cancel_btn)

        self.create_btn = QPushButton("    " + tr("create_environment") + "  ")
        self.create_btn.setDefault(True)
        self.create_btn.clicked.connect(self._create)
        btn_layout.addWidget(self.create_btn)

        root.addLayout(btn_layout)

        # Render the command card for the DEFAULT type immediately.
        # currentIndexChanged never fires for the initial selection, so the
        # panel used to sit on the placeholder until the user changed type.
        self._on_env_type_changed(self.env_type_combo.currentIndex())

    def _on_env_type_changed(self, index):
        """Show/hide rows based on env type."""
        # Guard against firing before _build_ui() finishes constructing
        # every widget this method touches (cmd_label in particular).
        # The “pre-select default env type” block right after
        # env_type_combo.currentIndexChanged is connected calls
        # setCurrentIndex() to restore the user’s saved default -- if that
        # index differs from whatever addItem() left selected, Qt fires
        # this handler immediately, long before cmd_label exists (created
        # much further down in _build_ui). This was always a latent bug:
        # venv used to sit at index 0, so a "venv" default never actually
        # changed the index and never fired early. Alphabetizing the
        # dropdown moved venv to a non-zero index, so the same default
        # now genuinely changes the index on that very first call --
        # exposing it (AttributeError: no attribute ‘cmd_label’, reported
        # 2026-08-12). The real, fully-built call happens later at the
        # end of _build_ui anyway, so it is always safe to no-op here.
        if not hasattr(self, "cmd_label"):
            return
        env_type = self.env_type_combo.currentData()
        is_venv  = env_type == "venv"
        is_conda = env_type == "conda"
        is_pipx  = env_type == "pipx"
        is_pip_like = env_type in ("venv", "uv", "poetry", "pipx", "hatch", "pdm")  # types that use Python combo

        # ── Name label + placeholder per env type ─────────────────────────
        if is_pipx:
            if hasattr(self, "_name_form_label"):
                self._name_form_label.setText(tr("name"))
            # pipx is a single global tool -- whatever name goes in the
            # marker JSON is cosmetic and never affects where anything is
            # created (see the pipx branch in _do_alt_create: it always
            # writes to the real pipx home, never a folder named after
            # this). The table always shows it as "pipx" regardless, so
            # asking the user to type something here just invites a name
            # that means nothing. Lock it to "pipx" and grey it out.
            self.name_input.setText("pipx")
            self.name_input.setEnabled(False)
            self.name_input.setPlaceholderText("")
            self.name_input.setToolTip(
                tr("pipx_is_a_single_global_tool")
            )
        else:
            if hasattr(self, "_name_form_label"):
                self._name_form_label.setText(tr("name"))
            self.name_input.setEnabled(True)
            if self.name_input.text() == "pipx":
                # Only clear it if it's still the auto-filled "pipx" value
                # we set above -- don't clobber something the user actually
                # typed themselves before switching type back and forth.
                self.name_input.setText("")
            self.name_input.setPlaceholderText(tr("e_g_my_project_data_science"))
            self.name_input.setToolTip("")

        # Python row (venv + uv)
        if hasattr(self, "python_label_widget"):
            self.python_label_widget.setVisible(is_pip_like)
        if hasattr(self, "python_combo"):
            self.python_combo.setVisible(is_pip_like)
        if hasattr(self, "python_path_label"):
            self.python_path_label.setVisible(is_pip_like)
        if hasattr(self, "python_combo") and self.python_combo.parent():
            self.python_combo.parent().setVisible(is_pip_like)

        # Conda row
        if hasattr(self, "conda_row_widget"):
            self.conda_row_widget.setVisible(is_conda)
        if hasattr(self, "conda_row_label"):
            self.conda_row_label.setVisible(is_conda)

        # Options (venv + uv only)
        if hasattr(self, "options_group"):
            self.options_group.setVisible(is_venv)

        # ── Tool status note (uv / poetry / pipx only) ───────────────────
        _tool_types = ("uv", "poetry", "pipx", "hatch", "pdm", "pixi")
        _show_tool_row = env_type in _tool_types
        if hasattr(self, "tool_status_widget"):
            self.tool_status_widget.setVisible(_show_tool_row)
        if _show_tool_row:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(50, lambda: self._refresh_tool_path_ui(env_type))
        # ─────────────────────────────────────────────────────────────────

        # Subtitles per env type
        subtitles = {
            "venv":   "Set up a fresh Python virtual environment",
            "uv":     "Create a fast uv virtual environment (Rust-powered pip)",
            "poetry": "Create a Poetry project environment",
            "pipx":   "Install an isolated Python CLI application",
            "conda":  "Create a conda environment powered by micromamba",
            "hatch":  "Create a Hatch project environment (PyPA)",
            "pdm":    "Create a PDM project with pyproject.toml",
            "pixi":   "Create a Pixi project (conda-forge + PyPI, Rust-powered)",
        }
        if hasattr(self, "subtitle_label"):
            self.subtitle_label.setText(subtitles.get(env_type, subtitles["venv"]))

        # Progress panel hints — rich HTML with syntax colors
        # Example commands use the ACTUAL name typed by the user (falls
        # back to 'myproject' while the field is empty).
        _name = "myproject"
        if hasattr(self, "name_input"):
            _name = self.name_input.text().strip() or "myproject"
        # Educational panel should echo the ACTUAL Python the user picked,
        # not a hard-coded example -- otherwise the hint contradicts the real
        # create command shown in the command strip.
        _sel_ver = "3.12"
        try:
            if env_type == "conda" and hasattr(self, "conda_python_combo"):
                _cv = self.conda_python_combo.currentData()
                if _cv:
                    _sel_ver = str(_cv)
            elif hasattr(self, "python_combo"):
                _pv = self.python_combo.currentText()
                import re as _re_ver
                _mv = _re_ver.search(r"(\d+\.\d+)", _pv or "")
                if _mv:
                    _sel_ver = _mv.group(1)
        except Exception:
            pass
        # B120: seven local helpers with Catppuccin hex written into them, so
        # this preview stayed dark under a light theme -- the same six
        # functions that already existed in main_window and projects_page.
        # They come from styles.cmd_html now, at the 15px this dialog uses.
        from src.gui.styles import cmd_html as _cmd_html, get_colors as _gc
        # B120: 18, not the 15 this dialog used to use. Bayram: "neden size'i
        # kucultuyorsun???? Educational olacagi icin formdaki Educational
        # kisimlar digerlerine oranla buyuk olacak ki ilgi ceksinler". The
        # preview is the teaching part of this dialog; it should not be the
        # smallest text on screen.
        _H = _cmd_html(_gc(self.config.get("theme", "dark")), 18)
        _cmd = _H["cmd"]
        _path = _H["arg"]
        _kw = _H["ph"]
        _ver = _H["arg"]
        _line = _H["line"]
        _note = _H["note"]

        def _title(icon, text, color=None):
            return _H["title"](icon, text, color or _H["c"]["fg"])
        hints = {
            "venv": (
                _title("🐍", "Python venv", _H["c"]["accent"]) +
                _note("Standard library virtual environment") +
                _line(_kw("python") + " -m " + _cmd("venv") + " " + _path(_name)) +
                _note("Activate — Linux/macOS:") +
                _line(_cmd("source") + " " + _path(_name + "/bin/activate")) +
                _note("Activate — Windows:") +
                _line(_path(_name + "\\Scripts\\activate")) +
                _note("Install packages:") +
                _line(_cmd("pip") + " install " + _kw("numpy") + " " + _kw("pandas")) +
                _note("Deactivate:") +
                _line(_cmd("deactivate"))
            ),
            "uv": (
                _title("⚡", "uv — Ultra Fast", _H["c"]["warning"]) +
                _note("10-100x faster than pip. Rust-powered.") +
                _line(_cmd("uv") + " venv " + _path(_name)) +
                _note("With specific Python version:") +
                _line(_cmd("uv") + " venv --python " + _ver(_sel_ver) + " " + _path(_name)) +
                _note("Install packages:") +
                _line(_cmd("uv") + " pip install " + _kw("numpy") + " " + _kw("pandas")) +
                _note("Run without activating:") +
                _line(_cmd("uv") + " run " + _kw("python") + " script.py")
            ),
            "poetry": (
                _title("📜", "Poetry", _H["c"]["accent"]) +
                _note("Dependency management + virtual environments") +
                _line(_cmd("pip") + " install " + _kw("poetry")) +
                _note("Create new project:") +
                _line(_cmd("poetry") + " new " + _path(_name)) +
                _line(_cmd("cd") + " " + _path(_name) + " &amp;&amp; " + _cmd("poetry") + " install") +
                _note("Add dependencies:") +
                _line(_cmd("poetry") + " add " + _kw("numpy") + " " + _kw("pandas")) +
                _note("Run scripts:") +
                _line(_cmd("poetry") + " run " + _kw("python") + " script.py")
            ),
            "pipx": (
                _title("📦", "pipx", _H["c"]["success"]) +
                _note("Install Python CLI apps in isolated environments") +
                _line(_cmd("pip") + " install --user " + _kw("pipx")) +
                _line(_cmd("pipx") + " ensurepath") +
                _note("Install a CLI tool globally:") +
                _line(_cmd("pipx") + " install " + _kw("black")) +
                _note("List installed apps:") +
                _line(_cmd("pipx") + " list") +
                _note("Run without installing:") +
                _line(_cmd("pipx") + " run " + _kw("cowsay") + " Hello!")
            ),
            "conda": (
                _title("🦎", "Conda (micromamba)", _H["c"]["accent"]) +
                _note("conda-forge — 25,000+ packages incl. R, RStudio") +
                _line(_cmd("micromamba") + " create -n " + _path(_name) + " python=" + _ver(_sel_ver)) +
                _note("Activate:") +
                _line(_cmd("micromamba") + " activate " + _path(_name)) +
                _note("Install packages:") +
                _line(_cmd("micromamba") + " install -c conda-forge " + _kw("numpy") + " " + _kw("r-base")) +
                _note("List environments:") +
                _line(_cmd("micromamba") + " env list")
            ),
            "hatch": (
                _title("🏗️", "Hatch", _H["c"]["danger"]) +
                _note("Modern Python project manager by PyPA") +
                _line(_cmd("pip") + " install " + _kw("hatch")) +
                _note("Create new project:") +
                _line(_cmd("hatch") + " new " + _path(_name)) +
                _note("Create / activate environment:") +
                _line(_cmd("hatch") + " env create" + (f" --python {_ver(_sel_ver)}" if _sel_ver != "3.12" else "")) +
                _line(_cmd("hatch") + " shell") +
                _note("Run scripts:") +
                _line(_cmd("hatch") + " run " + _kw("python") + " script.py")
            ),
            "pdm": (
                _title("📦", "PDM", _H["c"]["accent"]) +
                _note("Python package manager with pyproject.toml") +
                _line(_cmd("pip") + " install " + _kw("pdm")) +
                _note("Create new project:") +
                _line(_cmd("pdm") + " init --python " + _ver(_sel_ver) + " " + _path(_name)) +
                _note("Add dependencies:") +
                _line(_cmd("pdm") + " add " + _kw("numpy") + " " + _kw("pandas")) +
                _note("Run scripts:") +
                _line(_cmd("pdm") + " run " + _kw("python") + " script.py")
            ),
            "pixi": (
                _title("🌊", "Pixi", _H["c"]["success"]) +
                _note("conda-forge + PyPI, blazing fast (Rust-powered)") +
                _line(_cmd("pixi") + " init " + _path(_name)) +
                _note("Add conda-forge packages:") +
                _line(_cmd("pixi") + " add " + _kw("numpy") + " " + _kw("pandas")) +
                _note("Add PyPI packages:") +
                _line(_cmd("pixi") + " add --pypi " + _kw("fastapi")) +
                _note("Run in environment:") +
                _line(_cmd("pixi") + " run " + _kw("python") + " script.py") +
                _note("Open shell:") +
                _line(_cmd("pixi") + " shell")
            ),
        }
        self.cmd_label.setHtml(hints.get(env_type, hints["venv"]))

    def _on_python_changed(self, index):
        """Seçili Python'un tam yolunu göster."""
        import shutil, sys
        data = self.python_combo.currentData()
        # B1: the installer entry is an action, not an interpreter. Handled
        # before anything reads it as a path.
        if data == "__install__":
            from PySide6.QtCore import QTimer
            # Deferred: opening a modal dialog from inside the combo's own
            # index-changed signal leaves the popup half closed on Windows.
            QTimer.singleShot(0, self._open_python_installer_from_combo)
            return
        if data:
            self.python_path_label.setText(f"📍 {data}")
        else:
            py = shutil.which("python") or shutil.which("python3") or sys.executable
            self.python_path_label.setText(f"📍 {py}")
        # Redraw the educational panel so its version echo (uv --python X)
        # tracks the picked interpreter, not just the path label.
        try:
            if hasattr(self, "env_type_combo"):
                self._on_env_type_changed(self.env_type_combo.currentIndex())
        except Exception:
            pass

    def _refresh_tool_path_ui(self, env_type: str):
        """Check if tool is available and update status note."""
        if not hasattr(self, "tool_status_label"):
            return
        found = self._find_tool_exe(env_type)
        # Auto-register if found via extended search
        if found:
            try:
                from src.core.tool_registry import ToolRegistry
                ToolRegistry().register(env_type, found, installed_by="system")
            except Exception:
                pass
        if found:
            self.tool_status_label.setText("✅ " + tr("found").format(env_type=env_type))
            self.tool_status_label.setStyleSheet(self._status_style("success", 11))
            if hasattr(self, "tool_install_user_btn"):
                self.tool_install_user_btn.setVisible(False)
            if hasattr(self, "tool_install_system_btn"):
                self.tool_install_system_btn.setVisible(False)
        else:
            self.tool_status_label.setText("⚠️ " + tr("not_found").format(env_type=env_type))
            self.tool_status_label.setStyleSheet(self._status_style("warning", 11))
            if hasattr(self, "tool_install_user_btn"):
                self.tool_install_user_btn.setText(tr("install_2").format(env_type=env_type))
                self.tool_install_user_btn.setVisible(True)
            if hasattr(self, "tool_install_system_btn"):
                self.tool_install_system_btn.setVisible(False)   # N64

    @staticmethod
    def _find_tool_exe(tool: str) -> str:
        """Search for a tool executable in all known locations. Returns path or ''."""
        import shutil, os, sys, site

        candidates = []

        # 1. shutil.which (current PATH)
        for n in (tool, tool + ".exe"):
            w = shutil.which(n)
            if w:
                candidates.append(w)

        # 2. ToolRegistry
        try:
            from src.core.tool_registry import ToolRegistry
            rp = ToolRegistry().get_path(tool)
            if rp:
                candidates.append(rp)
        except Exception:
            pass

        # 3. User Scripts/bin (site.getuserbase)
        try:
            ub = site.getuserbase()
            scripts = os.path.join(ub,
                "Scripts" if sys.platform == "win32" else "bin")
            for n in (tool, tool + ".exe"):
                candidates.append(os.path.join(scripts, n))
        except Exception:
            pass

        # 4. Scripts next to sys.executable
        py_scripts = os.path.join(os.path.dirname(sys.executable),
            "Scripts" if sys.platform == "win32" else "bin")
        for n in (tool, tool + ".exe"):
            candidates.append(os.path.join(py_scripts, n))

        # 5. Windows: %APPDATA%\Python\PythonXY\Scripts
        if sys.platform == "win32":
            py_appdata = os.path.join(os.environ.get("APPDATA", ""), "Python")
            if os.path.isdir(py_appdata):
                for sub in os.listdir(py_appdata):
                    s = os.path.join(py_appdata, sub, "Scripts")
                    for n in (tool, tool + ".exe"):
                        candidates.append(os.path.join(s, n))

        # 6. Poetry official installer location (~/.local/share/pypoetry/bin/)
        if tool == "poetry":
            candidates.append(os.path.join(os.path.expanduser("~"),
                ".local", "share", "pypoetry", "bin", "poetry"))
            # Windows: %APPDATA%\pypoetry\bin\poetry.exe
            if sys.platform == "win32":
                candidates.append(os.path.join(
                    os.environ.get("APPDATA", ""), "pypoetry", "bin", "poetry.exe"))

        # 7. ~/.local/bin (common for curl-based installers on Linux)
        if sys.platform != "win32":
            candidates.append(os.path.join(
                os.path.expanduser("~"), ".local", "bin", tool))

        # 8. Cargo/rustup bin (~/.cargo/bin) — for tools installed via cargo
        candidates.append(os.path.join(
            os.path.expanduser("~"), ".cargo", "bin", tool))

        return next((c for c in candidates if c and os.path.isfile(c)), "")

    def _install_tool(self, scope: str = "user"):
        """Install the missing tool via pip — user install or system with UAC."""
        env_type = self.env_type_combo.currentData() if hasattr(self, "env_type_combo") else ""
        if not env_type:
            return
        import sys
        _pip_pkgs = {"uv": "uv", "poetry": "poetry", "pipx": "pipx",
                     "hatch": "hatch", "pdm": "pdm"}
        pkg = _pip_pkgs.get(env_type, env_type)
        python_path = self.python_combo.currentData() or sys.executable

        # Disable both buttons while installing
        for btn_name in ("tool_install_user_btn", "tool_install_system_btn"):
            btn = getattr(self, btn_name, None)
            if btn:
                btn.setEnabled(False)
        if hasattr(self, "tool_status_label"):
            self.tool_status_label.setText(
                "⏳ " + tr("installing_user").format(env_type=env_type))
            self.tool_status_label.setStyleSheet(self._status_style("accent", 11))

        def _do_install(callback=None):
            import subprocess, shutil, os, site

            # F208: show the headline install command for this toolchain so
            # it reaches the command strip + history (the branches below try
            # several strategies; this names the canonical one).
            try:
                from src.utils.logger import banner_command as _bc_t
                _scope_flag = "--user" if scope == "user" else ""
                _tc = {
                    "uv": [python_path, "-m", "pip", "install", "uv"],
                    "poetry": [python_path, "-m", "pip", "install", "poetry"],
                    "pipx": [python_path, "-m", "pip", "install", "--user", "pipx"],
                }.get(env_type)
                if _tc:
                    if _scope_flag and _scope_flag not in _tc:
                        _tc = _tc + [_scope_flag]
                    _bc_t(_tc, context=f"Install {env_type} toolchain")
            except Exception:
                pass

            # ── Platform-aware install strategy ──────────────────────────
            # On Linux with PEP 668 (Debian/Ubuntu/Pardus), pip install is
            # blocked for system Python. Use official installers instead.
            def _is_externally_managed():
                try:
                    import sysconfig
                    stdlib = sysconfig.get_path("stdlib")
                    if stdlib and os.path.exists(os.path.join(stdlib, "EXTERNALLY-MANAGED")):
                        return True
                except Exception:
                    pass
                return False

            def _install_uv_linux(user_scope: bool):
                """Install uv: pacman → pip --break-system-packages → curl installer."""
                # N64: the `sudo pacman -S uv` attempt is gone. A bare sudo
                # from a GUI asks for a password on a TTY that does not
                # exist, so it just blocks until the timeout -- and this is
                # the USER install path, where admin has no business being.
                # pip --user is the first and only try now; the curl
                # installer below still covers the PEP 668 case.
                r = subprocess.run([python_path, "-m", "pip", "install", "uv",
                                    "--break-system-packages", "--user", "-q"],
                                   capture_output=True, timeout=120, **subprocess_args(text=True))
                if r.returncode == 0: return True, ""
                # 3. curl official installer (last resort)
                try:
                    r = subprocess.run(
                        ["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"],
                        capture_output=True, timeout=120, **subprocess_args(text=True))
                    if r.returncode == 0: return True, ""
                    return False, r.stderr[:300]
                except Exception as e:
                    return False, str(e)

            def _install_poetry_linux(user_scope: bool):
                """Install poetry via official installer, fallback to pipx install poetry."""
                # Official installer works on all distros including Arch
                try:
                    r = subprocess.run(
                        ["sh", "-c", "curl -sSL https://install.python-poetry.org | python3 -"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                        env={**os.environ, "POETRY_HOME": os.path.expanduser("~/.local/share/pypoetry")}
                    )
                    if r.returncode == 0:
                        return True, ""
                except Exception:
                    pass
                # Fallback: pipx install poetry (if pipx available)
                _pipx = shutil.which("pipx")
                if _pipx:
                    try:
                        r = subprocess.run([_pipx, "install", "poetry"],
                                           capture_output=True, timeout=180, **subprocess_args(text=True))
                        if r.returncode == 0:
                            return True, ""
                    except Exception:
                        pass
                # Last resort: pip --break-system-packages
                r = subprocess.run(
                    [python_path, "-m", "pip", "install", "poetry",
                     "--break-system-packages", "--user", "-q"],
                    capture_output=True, timeout=180, **subprocess_args(text=True))
                if r.returncode == 0:
                    return True, ""
                return False, r.stderr[:300]

            def _detect_pkg_manager():
                """Detect system package manager."""
                for pm in ("apt", "pacman", "dnf", "zypper", "emerge"):
                    if shutil.which(pm):
                        return pm
                return None

            def _install_pipx_linux(user_scope: bool):
                """Install pipx via system package manager or pip --break-system-packages."""
                # N64: the four `sudo apt/pacman/dnf/zypper` attempts are
                # gone for the same reason as uv above -- a GUI cannot
                # answer a sudo password prompt, so each one hung for its
                # full 120s timeout before falling through to the line
                # that actually worked. Users who want the distro package
                # can install it with their package manager; VenvStudio
                # installs per-user.
                cmd = [python_path, "-m", "pip", "install", "pipx",
                       "--break-system-packages", "--user", "-q"]
                r = subprocess.run(cmd, capture_output=True, timeout=120, **subprocess_args(text=True))
                if r.returncode == 0: return True, ""
                return False, r.stderr[:300]

            # ── Pixi: never use pip — use official installer ─────────────
            if env_type == "pixi":
                if sys.platform == "win32":
                    # Windows: use winget or PowerShell installer
                    _winget = shutil.which("winget")
                    if _winget:
                        r = subprocess.run(
                            [_winget, "install", "prefix-dev.pixi", "--accept-package-agreements",
                             "--accept-source-agreements"],
                            capture_output=True, timeout=300, **subprocess_args(text=True))
                        if r.returncode == 0:
                            return True, ""
                    # Fallback: PowerShell installer
                    try:
                        r = subprocess.run(
                            ["powershell", "-NoProfile", "-Command",
                             "iwr -useb https://pixi.sh/install.ps1 | iex"],
                            capture_output=True, timeout=300, **subprocess_args(text=True))
                        if r.returncode == 0:
                            return True, ""
                        return False, r.stderr[:400]
                    except Exception as e:
                        return False, str(e)
                else:
                    # Linux/macOS: curl installer
                    try:
                        r = subprocess.run(
                            ["sh", "-c", "curl -fsSL https://pixi.sh/install.sh | bash"],
                            capture_output=True, timeout=300, **subprocess_args(text=True))
                        if r.returncode == 0:
                            return True, ""
                        return False, r.stderr[:400]
                    except Exception as e:
                        return False, str(e)

            # N64 (Bayram, 2026-08-26): system-scope installs are gone here too.
            #
            # The Toolchain Manager dropped them in v1.6.58, but this dialog
            # kept its own copy of the same decision -- a second
# "Install for System" button, its own UAC call, its own bare
            # `sudo pip` and `sudo pacman/apt/dnf/zypper`. Bayram put it
            # plainly: the install ends up local every time anyway, so asking
            # for admin is pointless. And a bare `sudo` in a GUI asks for a
            # password on a TTY that does not exist, which simply hangs.
            #
            # One decision, one place. `scope` is still accepted so callers
            # need no change; it just no longer selects anything.
            if True:
                # User install
                if sys.platform != "win32" and _is_externally_managed():
                    # PEP 668 — use official installers
                    if env_type == "uv":
                        ok, err = _install_uv_linux(True)
                        if not ok:
                            return False, f"uv install failed: {err}"
                    elif env_type == "poetry":
                        ok, err = _install_poetry_linux(True)
                        if not ok:
                            return False, f"poetry install failed: {err}"
                    elif env_type == "pipx":
                        ok, err = _install_pipx_linux(True)
                        if not ok:
                            return False, f"pipx install failed: {err}"
                    else:
                        r = subprocess.run(
                            [python_path, "-m", "pip", "install", pkg,
                             "--break-system-packages", "--user", "-q"],
                            **subprocess_args(capture_output=True, text=True, timeout=120))
                        if r.returncode != 0:
                            return False, (r.stderr or r.stdout or "pip install failed")[:200]
                else:
                    r = subprocess.run(
                        [python_path, "-m", "pip", "install", pkg, "--user", "-q"],
                        **subprocess_args(capture_output=True, text=True, timeout=120))
                    if r.returncode != 0:
                        return False, (r.stderr or r.stdout or "pip install failed")[:200]

            # For pipx: run ensurepath to register Scripts dir
            if env_type == "pipx":
                try:
                    subprocess.run(
                        [python_path, "-m", "pipx", "ensurepath"],
                        capture_output=True, timeout=30, **subprocess_args(text=True))
                except Exception:
                    pass

            # Use shared search helper (covers PATH, registry, APPDATA)
            found = EnvCreateDialog._find_tool_exe(env_type)
            if found:
                return True, found
            return False, (
                f"{env_type} installed but not found in PATH.\n"
                f"Run: python -m {env_type} ensurepath (if supported)\n"
                f"Then restart VenvStudio."
            )


        def _on_done(success, result):
            if success:
                if hasattr(self, "tool_status_label"):
                    self.tool_status_label.setText("✅ " + tr("installed_2").format(env_type=env_type))
                    self.tool_status_label.setStyleSheet(self._status_style("success", 11))
                for btn_name in ("tool_install_user_btn", "tool_install_system_btn"):
                    btn = getattr(self, btn_name, None)
                    if btn:
                        btn.setVisible(False)
                try:
                    from src.core.tool_registry import ToolRegistry
                    ToolRegistry().register(env_type, result, installed_by="venvstudio")
                except Exception:
                    pass
            else:
                if hasattr(self, "tool_status_label"):
                    self.tool_status_label.setText(f"❌ {result}")
                    self.tool_status_label.setStyleSheet(self._status_style("danger", 11))
                for btn_name in ("tool_install_user_btn", "tool_install_system_btn"):
                    btn = getattr(self, btn_name, None)
                    if btn:
                        btn.setEnabled(True)

        from src.gui.package_panel import WorkerThread
        _w = WorkerThread(_do_install)
        _w.finished.connect(_on_done)
        _w.start()
        self._install_worker = _w

    def _change_location(self):
        """Browse for a location for just THIS environment creation --
        Bayram (2026-08-14): the persistent default (C:\\venv) must
        NEVER change from here, only from Settings. Envs created at a
        different location are tracked in custom_env_locations.json
        (see _maybe_register_custom_location) so they still show up
        in the Environments list without needing to live under the
        default folder."""
        from src.utils.platform_utils import browse_start_dir
        directory = QFileDialog.getExistingDirectory(
            self, tr("dlg.select_env_location"),
            browse_start_dir(str(self.config.get_venv_base_dir())),
        )
        if directory:
            # Qt's file dialogs return "/"-separated paths on Windows
            # too (Qt's own internal convention) -- left un-normalized,
            # this silently mixes with later os.path.join()/f-string
            # path-building elsewhere, producing broken mixed paths
            # like "C:/vs\\aaaa" (Bayram, 2026-08-14). Normalize to
            # native separators immediately, right where the path
            # enters the app.
            directory = str(Path(directory))
            self.location_label.setText(directory)
            self._remember_recent_location(directory)

    def _remember_recent_location(self, directory: str):
        """N12: track recently-used custom locations (MRU, capped at 6,
        deduplicated) so the user can quickly reuse one later without
        permanently changing the default base_dir."""
        recents = list(self.config.get("recent_env_locations", []))
        recents = [r for r in recents if r != directory]
        recents.insert(0, directory)
        recents = recents[:6]
        self.config.set("recent_env_locations", recents)
        self._update_recent_loc_btn_visibility()

    def _update_recent_loc_btn_visibility(self):
        recents = self.config.get("recent_env_locations", []) if hasattr(self, "config") else []
        if hasattr(self, "recent_loc_btn"):
            self.recent_loc_btn.setVisible(bool(recents))

    def _show_recent_locations_menu(self):
        """N12: pick a recent custom location for just THIS environment --
        unlike Browse/_change_location, this does NOT touch the
        persistent default base_dir, only self.location_label (which
        _create() reads from for this one creation)."""
        recents = self.config.get("recent_env_locations", [])
        if not recents:
            return
        menu = QMenu(self)
        for loc in recents:
            action = menu.addAction(loc)
            action.triggered.connect(lambda checked=False, l=loc: self.location_label.setText(l))
        menu.exec(self.recent_loc_btn.mapToGlobal(self.recent_loc_btn.rect().bottomLeft()))

    def _maybe_register_custom_location(self, name: str, path, env_type: str):
        """N12: if this env was created somewhere OTHER than the
        persistent default base_dir, register it in
        custom_env_locations.json so list_venvs_fast() still finds it.
        Compares against config's stored default (never mutated by
        this dialog anymore -- see _change_location) rather than
        self.venv_manager.base_dir, which may be temporarily swapped
        during plain-venv creation (see _on_finished).

        Also invalidates the in-memory env-list cache -- writing to
        custom_env_locations.json alone isn't enough, since
        list_venvs_fast() short-circuits on a cache hit BEFORE ever
        re-scanning; without this, the new location wouldn't show up
        until app restart even after clicking Refresh (Bayram,
        2026-08-14: 'refresh yapinca kayboluyor')."""
        try:
            default_dir = str(Path(str(self.config.get_venv_base_dir())))
            path = Path(path)
            if str(path.parent) != default_dir:
                self.venv_manager.add_custom_location(name, path, env_type)
                self.venv_manager.invalidate_memory_cache()
        except Exception:
            pass

    def _create(self):
        name = self.name_input.text().strip()

        # ── Determine env type early for pipx-specific validation ─────
        env_type = self.env_type_combo.currentData() if hasattr(self, "env_type_combo") else "venv"

        if not name:
            QMessageBox.warning(self, tr("warning"), tr("please_enter_an_environment_name"))
            return

        invalid_chars = set(' /\\:*?"<>|')
        if any(c in invalid_chars for c in name):
            QMessageBox.warning(
                self, tr("warning"),
                tr("environment_name_contains_invalid_characters_avo")
            )
            return

        # ── Empty folder env ──────────────────────────────────────────────

        # ── Conda env ─────────────────────────────────────────────────────
        if env_type == "conda":
            import os
            location = self.location_label.text()
            env_path = Path(os.path.join(location, name))
            # N15: conda create went straight to create_conda_env with no
            # check that this path was already taken -- same guard as
            # plain venv creation already has.
            if not _confirm_existing_path(self, name, env_path):
                self.progress_bar.setVisible(False)
                self.status_label.setStyleSheet(self._status_style("danger"))
                self.status_label.setText(
                    "❌ " + tr("cancelled_already_exists_at_2").format(name=name, env_path=env_path))
                self.status_label.setToolTip(str(env_path))
                return
            python_version = self.conda_python_combo.currentData() \
                if hasattr(self, "conda_python_combo") else "3.12"

            self.progress_bar.setVisible(True)
            self.create_btn.setEnabled(False)
            self.create_btn.setText(tr("creating"))
            self.name_input.setEnabled(False)
            self.env_type_combo.setEnabled(False)
            self.status_label.setStyleSheet(self._status_style("accent"))
            self.status_label.setText("⚙️ " + tr("preparing_micromamba"))

            # Terminal banner — conda env creation start
            banner_start(
                f"Creating environment '{name}'",
                details=[
                    f"Type: conda (micromamba)",
                    f"Python: {python_version or 'none'}",
                    f"Location: {env_path}",
                ],
            )

            def _do_conda_create(callback=None):
                from src.core.micromamba_installer import (
                    get_micromamba_exe, download_micromamba,
                    create_conda_env, write_conda_marker,
                )
                import datetime, json
                # Step 1: ensure micromamba available
                if not get_micromamba_exe():
                    if callback:
                        callback("Downloading micromamba...")
                    download_micromamba(progress_cb=callback)

                if not get_micromamba_exe():
                    return False, "Could not download micromamba"

                # Step 2: create env
                ok = create_conda_env(
                    env_path=env_path,
                    python_version=python_version,
                    progress_cb=callback,
                )
                if not ok:
                    return False, "conda env creation failed"

                # Step 3: write marker
                write_conda_marker(env_path, python_version=python_version)

                return True, f"Conda environment '{name}' created!"

            def _on_conda_done(success, message):
                self.progress_bar.setVisible(False)
                self.create_btn.setEnabled(True)
                self.create_btn.setText(tr("create_environment"))
                self.name_input.setEnabled(True)
                self.env_type_combo.setEnabled(True)
                if success:
                    banner_success(
                        f"Environment '{name}' is ready!",
                        details=[
                            f"Type: conda",
                            f"Path: {env_path}",
                            f"Python: {python_version or 'none'}",
                        ],
                    )
                    self.status_label.setStyleSheet(self._status_style("success"))
                    self.status_label.setText(f"✅ {message}")
                    self._maybe_register_custom_location(name, env_path, "conda")
                    self.env_created.emit(name)
                    # Keep dialog open so user can see commands. Cancel → Close.
                    self.cancel_btn.setText(tr("close"))
                else:
                    banner_error(f"Could not create '{name}'", details=[str(message)])
                    self.status_label.setStyleSheet(self._status_style("danger"))
                    self.status_label.setText(f"❌ {message}")
                    self.cancel_btn.setText(tr("close"))

            try:
                from src.utils.logger import banner_command as _bc_c
                _cc = ["micromamba", "create", "-p", str(env_path),
                       "-c", "conda-forge"]
                if python_version:
                    _cc.append(f"python={python_version}")
                _vs_eq_c = f"vs create {name} -t conda"
                if python_version:
                    _vs_eq_c += f" --python {python_version}"
                _bc_c(_cc, context=f"Create conda {_ectx(name)}",
                      vs_equivalent=_vs_eq_c)
            except Exception:
                pass

            from src.gui.package_panel import WorkerThread
            self.worker = WorkerThread(_do_conda_create)
            self.worker.progress.connect(
                lambda msg: (self.progress_msg_label.setVisible(bool(msg)), self.progress_msg_label.setText(msg)))
            self.worker.finished.connect(_on_conda_done)
            self.worker.start()
            return
        # ── conda end ─────────────────────────────────────────────────────

        # ── Hatch / PDM / Pixi ───────────────────────────────────────────
        if env_type in ("hatch", "pdm", "pixi"):
            self._create_modern_env(name, env_type)
            return

        # ── uv / Poetry / pipx ───────────────────────────────────────────
        if env_type in ("uv", "poetry", "pipx"):
            import os, shutil as _shutil
            location = self.location_label.text()

            if env_type == "pipx":
                # pipx uses its own home dir — not the user-selected base dir
                from src.utils.platform_utils import get_pipx_home
                _pipx_home = get_pipx_home()
                if _pipx_home:
                    env_path = Path(_pipx_home)
                else:
                    # Default pipx home locations
                    if sys.platform == "win32":
                        _pipx_home = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "pipx")
                    else:
                        _pipx_home = os.path.join(os.path.expanduser("~"), ".local", "share", "pipx")
                    env_path = Path(_pipx_home)
                env_path.mkdir(parents=True, exist_ok=True)
            else:
                env_path = Path(os.path.join(location, name))
                # N15: uv/poetry create ran straight into `uv venv`/
                # `poetry new` with no check that this path was already
                # taken -- uv in particular reuses an existing dir
                # silently instead of erroring, so a duplicate name
                # quietly overwrote/reused the old env. Match the same
                # guard plain venv creation already has.
                if not _confirm_existing_path(self, name, env_path):
                    # Inline in the Progress panel, matching how real
                    # create failures are shown -- a popup dialog on top
                    # of the progress bar read as "is it still running?"
                    self.progress_bar.setVisible(False)
                    self.status_label.setStyleSheet(self._status_style("danger"))
                    self.status_label.setText(
                        "❌ " + tr("cancelled_already_exists_at_2").format(name=name, env_path=env_path))
                    self.status_label.setToolTip(str(env_path))
                    return

            python_path = self.python_combo.currentData() or None

            # ── Pre-check: is the required tool available? ────────────
            from src.core.tool_registry import ToolRegistry
            _registry = ToolRegistry()

            _tool_checks = {
                "uv":     ("uv",     "pip install uv"),
                "poetry": ("poetry", "pip install poetry"),
                "pipx":   ("pipx",   "pip install --user pipx"),
            }
            _tool_name, _tool_install = _tool_checks.get(env_type, ("", ""))

            # Use registry first, then shutil.which, then python -m
            _tool_path = _registry.find(_tool_name)
            _tool_found = bool(_tool_path)

            if not _tool_found and env_type in ("uv", "poetry", "pipx"):
                import sys as _sys, subprocess as _sp
                try:
                    _t = _sp.run(
                        [_sys.executable, "-m", _tool_name, "--version"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5
                    )
                    if _t.returncode == 0:
                        _tool_found = True
                        _ver = _t.stdout.strip().split()[-1] if _t.stdout.strip() else ""
                        _registry.register(_tool_name,
                                           f"python -m {_tool_name}",
                                           version=_ver,
                                           installed_by="python_module")
                except Exception:
                    pass

            if not _tool_found:
                _msg = tr("msg.tool_not_installed").format(
                    tool=_tool_name, cmd=_tool_install)
                reply = QMessageBox.question(
                    self, tr("not_found_2").format(tool_name=_tool_name),
                    _msg,
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply != QMessageBox.Yes:
                    return
            # ── End pre-check ─────────────────────────────────────────

            # ── pipx reset confirmation ─────────────────────────────────
            # pipx is a single global tool, not a per-name environment --
            # env_path above already resolves to the REAL pipx home (not
            # a folder named after `name`), and _do_alt_create's pipx
            # branch just overwrites the marker in place, harmlessly.
            # Bayram asked for something stronger: if pipx is already set
            # up, clicking Create here should behave exactly like the
            # table's right-click Delete on the pipx row -- a full wipe
            # of pipx (and every app installed through it) followed by a
            # clean reinstall. That's genuinely destructive, and "Create"
            # is the one action in this whole dialog that's never
            # destructive anywhere else, so it gets its own explicit,
            # named warning rather than reusing the generic confirm text.
            _pipx_do_reset = False
            if env_type == "pipx" and _tool_found:
                _pipx_marker = env_path / ".venvstudio_env"
                if _pipx_marker.exists():
                    _reset_reply = QMessageBox.warning(
                        self, tr("reset_pipx"),
                        tr("pipx_is_already_installed_and_set").format(env_path=env_path),
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.No,
                    )
                    if _reset_reply != QMessageBox.Yes:
                        return
                    _pipx_do_reset = True
            # ── End pipx reset confirmation ──────────────────────────────

            self.progress_bar.setVisible(True)
            self.create_btn.setEnabled(False)
            self.create_btn.setText(tr("creating"))
            self.name_input.setEnabled(False)
            self.env_type_combo.setEnabled(False)
            self.status_label.setStyleSheet(self._status_style("accent"))
            self.status_label.setText("⚙️ " + tr("creating_environment").format(env_type=env_type))

            # Terminal banner — uv/poetry/pipx env creation start
            banner_start(
                f"Creating environment '{name}'",
                details=[
                    f"Type: {env_type}",
                    f"Python: {python_path or 'system default'}",
                    f"Location: {env_path}",
                ],
            )

            _env_path = env_path
            _python  = python_path
            _name    = name
            _etype   = env_type
            _reset_pipx = _pipx_do_reset

            def _do_alt_create(callback=None):
                import subprocess, shutil, sys, json, datetime, re
                from src.utils.platform_utils import get_platform, subprocess_args
                plat = get_platform()

                try:
                    from src.utils.logger import get_logger as _gl_cr
                    _crlog = _gl_cr("venvstudio.create")
                except Exception:
                    _crlog = None

                def _cb(msg):
                    if callback: callback(msg)
                    if _crlog is not None:
                        try:
                            _crlog.info(f"[{_etype}] {msg}")
                        except Exception:
                            pass
                    try:
                        print(f"[CREATE:{_etype}] {msg}", flush=True)
                    except Exception:
                        pass

                # Registry for tracking tool paths
                from src.core.tool_registry import ToolRegistry
                _reg = ToolRegistry()

                def _find_tool_registered(name_):
                    """Find tool: registry → shutil.which → Scripts dir."""
                    # 1. Registry
                    reg_path = _reg.find(name_)
                    if reg_path and os.path.isfile(reg_path):
                        return reg_path
                    # 2. shutil.which
                    found = shutil.which(name_) or shutil.which(name_ + ".exe")
                    if found:
                        _reg.register(name_, found, installed_by="system")
                        return found
                    # 3. Scripts dir
                    scripts = os.path.join(os.path.dirname(sys.executable),
                        "Scripts" if sys.platform == "win32" else "bin")
                    for n in (name_, name_ + ".exe"):
                        cand = os.path.join(scripts, n)
                        if os.path.isfile(cand):
                            _reg.register(name_, cand, installed_by="system")
                            return cand
                    return None

                # _find_tool available for all env types
                def _find_tool(name_):
                    return _find_tool_registered(name_)

                # F208: surface the headline command for this env type so it
                # lands in the command strip + View Commands history, same as
                # package ops. The per-step detail still goes through _cb.
                try:
                    from src.utils.logger import banner_command as _bc_a
                    _py_a = _python or "python"
                    _head = {
                        "uv":     ["uv", "venv", str(_env_path), "--python", _py_a],
                        "poetry": ["poetry", "new", str(_env_path)],
                        "pipx":   ["pipx", "install", "<app>"],
                        "hatch":  ["hatch", "new", str(_env_path)],
                        "pdm":    ["pdm", "init", str(_env_path)],
                        "pixi":   ["pixi", "init", str(_env_path)],
                    }.get(_etype)
                    if _head:
                        # vs create -t <type> only covers uv/poetry/hatch/pdm/pixi --
                        # pipx create does not map onto vs (no equivalent).
                        _vs_eq_a = ""
                        if _etype in ("uv", "poetry", "hatch", "pdm", "pixi"):
                            _vs_eq_a = f"vs create {_name} -t {_etype}"
                            if _python:
                                _vs_eq_a += f" --python {_python}"
                        _bc_a(_head, context=f"Create {_etype} {_ectx(_name)}",
                              vs_equivalent=_vs_eq_a)
                except Exception:
                    pass

                if _etype == "uv":
                    # ── uv ───────────────────────────────────────────────
                    uv_exe = _find_tool("uv")
                    if not uv_exe:
                        _cb("Installing uv...")
                        subprocess.run(
                            [sys.executable, "-m", "pip", "install", "uv", "-q"],
                            capture_output=True, **subprocess_args(text=True)
                        )
                        uv_exe = _find_tool("uv")
                        if uv_exe:
                            _reg.register("uv", uv_exe, installed_by="venvstudio")
                        elif not uv_exe:
                            # Try python -m uv
                            t = subprocess.run([sys.executable, "-m", "uv", "--version"],
                                               capture_output=True, **subprocess_args())
                            if t.returncode == 0:
                                uv_exe = f"{sys.executable} -m uv"
                            else:
                                return False, "Could not install uv — try: pip install uv"

                    if " -m " in str(uv_exe):
                        cmd = uv_exe.split() + ["venv", str(_env_path)]
                    else:
                        cmd = [uv_exe, "venv", str(_env_path)]
                    if _python:
                        cmd += ["--python", _python]
                    _cb(f"$ {' '.join(cmd)}")
                    r = subprocess.run(cmd, capture_output=True, 
                                       timeout=120, **subprocess_args(text=True))
                    if r.returncode != 0:
                        return False, r.stderr[:400] or "uv venv failed"
                    # Detect Python version in new env
                    _uv_pyver = ""
                    try:
                        if plat == "windows":
                            _uv_py = _env_path / "Scripts" / "python.exe"
                        else:
                            _uv_py = _env_path / "bin" / "python"
                        if _uv_py.exists():
                            _vr = subprocess.run(
                                [str(_uv_py), "--version"],
                                capture_output=True, timeout=5,
                                **subprocess_args(text=True)
                            )
                            _uv_pyver = (_vr.stdout.strip() or _vr.stderr.strip()
                                          ).replace("Python ", "")
                    except Exception:
                        pass
                    # Write marker
                    with open(_env_path / ".venvstudio_env", "w", encoding="utf-8") as f:
                        json.dump({"type": "uv", "name": _name,
                                   "python_version": _uv_pyver,
                                   "created": datetime.datetime.now().isoformat()}, f, indent=2)
                    _cb(f"✅ uv environment '{_name}' created!")
                    return True, f"uv environment '{_name}' created"

                elif _etype == "poetry":
                    # ── Poetry ───────────────────────────────────────────
                    poetry_exe = _find_tool("poetry")
                    if not poetry_exe:
                        _cb("Installing Poetry...")
                        subprocess.run(
                            [sys.executable, "-m", "pip", "install", "poetry", "-q"],
                            capture_output=True, **subprocess_args(text=True)
                        )
                        poetry_exe = _find_tool("poetry")
                        if poetry_exe:
                            _reg.register("poetry", poetry_exe, installed_by="venvstudio")
                        elif not poetry_exe:
                            return False, (
                                "Could not install Poetry automatically.\n\n"
                                "Install manually:\n"
                                "  pip install poetry\n\n"
                                "Or visit: https://python-poetry.org/docs/#installation"
                            )
                    _env_path.mkdir(parents=True, exist_ok=True)
                    cmd = [poetry_exe, "new", str(_env_path)]
                    _cb(f"$ {' '.join(cmd)}")
                    r = subprocess.run(cmd, capture_output=True, 
                                       timeout=120, cwd=str(_env_path.parent),
                                       **subprocess_args(text=True))
                    if r.returncode != 0:
                        # poetry new fails if dir exists — try init
                        cmd2 = [poetry_exe, "init", "--no-interaction",
                                "--name", _name]
                        r2 = subprocess.run(cmd2, capture_output=True, 
                                            timeout=60, cwd=str(_env_path),
                                            **subprocess_args(text=True))
                        if r2.returncode != 0:
                            return False, r.stderr[:400] or "poetry new failed"

                    # ── Honour the selected Python ───────────────────────
                    # `poetry new` pins requires-python to whatever Python ran
                    # poetry (the default). `poetry env use <picked>` is then
                    # REFUSED when the picked version is outside that range --
                    # and Poetry returns exit 0 while doing nothing. Then
                    # `poetry install` builds the venv with the default. Fix:
                    # relax requires-python to admit the picked version BEFORE
                    # env use; if the version can't be detected, relax to
                    # >=3.0 so nothing is refused; verify env use took, and as
                    # a last resort strip the constraint and retry.
                    _pyproject = _env_path / "pyproject.toml"

                    def _detect_pyver(py_path):
                        import re as _re2
                        try:
                            _vr = subprocess.run(
                                [str(py_path), "-c",
                                 "import sys;print('%d.%d'%sys.version_info[:2])"],
                                capture_output=True, timeout=8,
                                **subprocess_args(text=True)
                            )
                            _o = (_vr.stdout or "").strip() or (_vr.stderr or "").strip()
                            _m = _re2.search(r"(\d+)\.(\d+)", _o)
                            if _m:
                                return f"{_m.group(1)}.{_m.group(2)}"
                        except Exception:
                            pass
                        _m2 = _re2.search(r"[Pp]ython[\\/]?(\d)\.?(\d{1,2})",
                                          str(py_path))
                        if _m2:
                            return f"{_m2.group(1)}.{_m2.group(2)}"
                        return ""

                    if _python:
                        _sel_xy = _detect_pyver(_python)
                        _cb(f"Selected Python resolves to version: "
                            f"{_sel_xy or 'UNKNOWN'} (from {_python})")
                        # Cap at the next minor so the range matches the ONE
                        # Python the env is built with. An unbounded '>=3.13'
                        # makes Poetry's resolver reject packages carrying
                        # version exclusions (e.g. torchvision '!=3.14.1'):
                        # the open upper bound spans 3.14+, collides with the
                        # exclusion, and resolution fails. '>=3.13,<3.14' both
                        # honours the pick and lets exclusion-carrying deps
                        # resolve.
                        if _sel_xy:
                            try:
                                _maj, _min = _sel_xy.split(".")
                                _next = f"{_maj}.{int(_min) + 1}"
                                _new_req = f'>={_sel_xy},<{_next}'
                            except Exception:
                                _new_req = f'>={_sel_xy}'
                        else:
                            _new_req = '>=3.0'
                        if _pyproject.exists():
                            try:
                                _txt = _pyproject.read_text(encoding="utf-8")
                                _txt2 = re.sub(
                                    r'(?m)^(\s*requires-python\s*=\s*)"[^"]*"',
                                    lambda m: m.group(1) + f'"{_new_req}"', _txt)
                                _txt2 = re.sub(
                                    r'(?m)^(\s*python\s*=\s*)"[^"]*"',
                                    lambda m: m.group(1) + f'"{_new_req}"', _txt2)
                                if _txt2 != _txt:
                                    _pyproject.write_text(_txt2, encoding="utf-8")
                                    _cb(f"Adjusted requires-python to {_new_req}")
                                else:
                                    _cb("requires-python line not found in "
                                        "pyproject.toml -- env use may be refused")
                            except Exception as _e_req:
                                _cb(f"(Could not adjust requires-python: {_e_req})")

                        def _run_env_use():
                            _c = [poetry_exe, "env", "use", _python]
                            _cb(f"$ {' '.join(_c)}")
                            return subprocess.run(_c, capture_output=True,
                                                  timeout=60,
                                                  cwd=str(_env_path),
                                                  **subprocess_args(text=True))

                        _euse = _run_env_use()
                        _uout = ((_euse.stdout or "") + (_euse.stderr or "")).strip()
                        if _uout:
                            _cb(f"env use output: {_uout[:300]}")
                        _refused = ("not supported by the project" in _uout.lower()
                                    or "loosen the python constraint" in _uout.lower())
                        if _refused and _pyproject.exists():
                            _cb("env use refused on constraint -- removing "
                                "requires-python and retrying")
                            try:
                                _txt = _pyproject.read_text(encoding="utf-8")
                                _txt = re.sub(
                                    r'(?m)^\s*requires-python\s*=\s*"[^"]*"\s*\r?\n',
                                    '', _txt)
                                _txt = re.sub(
                                    r'(?m)^\s*python\s*=\s*"[^"]*"',
                                    'python = ">=3.0"', _txt)
                                _pyproject.write_text(_txt, encoding="utf-8")
                            except Exception as _e2:
                                _cb(f"(constraint strip failed: {_e2})")
                            _euse = _run_env_use()
                            _uout2 = ((_euse.stdout or "") + (_euse.stderr or "")).strip()
                            if _uout2:
                                _cb(f"env use retry output: {_uout2[:300]}")
                        if _euse.returncode != 0:
                            _err = (_euse.stderr or _euse.stdout or "").strip()
                            _cb(f"poetry env use failed: {_err[:300]}")

                    # Run poetry install to actually create the venv
                    _cb("Running poetry install to create virtual environment...")
                    _inst = subprocess.run(
                        [poetry_exe, "install", "--no-root"],
                        capture_output=True, timeout=120,
                        cwd=str(_env_path), **subprocess_args(text=True)
                    )
                    if _inst.returncode != 0:
                        # No packages yet — still ok, venv should be created
                        _cb("(No packages yet — continuing...)")

                    # Get real venv path via poetry env info --path
                    _po_venv_path = None
                    try:
                        _einfo = subprocess.run(
                            [poetry_exe, "env", "info", "--path"],
                            capture_output=True, timeout=30,
                            cwd=str(_env_path), **subprocess_args(text=True)
                        )
                        _einfo_path = _einfo.stdout.strip()
                        if _einfo_path and Path(_einfo_path).exists():
                            _po_venv_path = _einfo_path
                            _cb(f"Poetry venv: {_po_venv_path}")
                    except Exception:
                        pass

                    # Detect Python version from real venv
                    _po_pyver = ""
                    try:
                        if _po_venv_path:
                            _po_py = (Path(_po_venv_path) /
                                      ("Scripts" if plat == "windows" else "bin") /
                                      ("python.exe" if plat == "windows" else "python"))
                        elif _python:
                            _po_py = Path(_python)
                        else:
                            _po_py = Path(shutil.which("python3") or shutil.which("python") or sys.executable)
                        if _po_py.exists():
                            _vr = subprocess.run(
                                [str(_po_py), "--version"],
                                capture_output=True, timeout=5,
                                **subprocess_args(text=True)
                            )
                            _po_pyver = (_vr.stdout.strip() or _vr.stderr.strip()
                                          ).replace("Python ", "")
                    except Exception:
                        pass

                    _po_marker = {
                        "type": "poetry",
                        "name": _name,
                        "python_version": _po_pyver,
                        "poetry_venv_path": _po_venv_path or "",
                        "poetry_project_dir": str(_env_path),
                        "created": datetime.datetime.now().isoformat()
                    }
                    with open(_env_path / ".venvstudio_env", "w", encoding="utf-8") as f:
                        json.dump(_po_marker, f, indent=2)
                    # Poetry's real venv lives under the pypoetry cache, far
                    # from pyproject.toml. Package ops resolve the env by its
                    # real venv path, so drop the SAME marker there too --
                    # otherwise poetry add/remove can't find the project dir
                    # and silently fall back to pip (which skips pyproject).
                    if _po_venv_path:
                        try:
                            with open(Path(_po_venv_path) / ".venvstudio_env", "w", encoding="utf-8") as _vf:
                                json.dump(_po_marker, _vf, indent=2)
                        except Exception:
                            pass
                    _cb(f"✅ Poetry environment '{_name}' created!")
                    return True, f"Poetry environment '{_name}' created"

                elif _etype == "pipx":
                    # ── pipx ─────────────────────────────────────────────
                    # Just create a marker folder — pipx apps are managed
                    # from Installed/Catalog tabs after env creation.

                    # Confirmed reset: user chose "Create" on an already-set-up
                    # pipx (see the warning dialog before this worker started).
                    # Route straight into the SAME delete_venv() the table's
                    # right-click Delete calls -- wipes the pipx home and every
                    # app in it, then re-seeds a clean marker via
                    # ensure_pipx_env(). Skip the marker-overwrite path below
                    # entirely; this IS the create result.
                    if _reset_pipx:
                        _ok, _msg = self.venv_manager.delete_venv(
                            "pipx", callback=callback,
                            env_path=str(_env_path), env_type="pipx",
                        )
                        return _ok, (_msg if _ok else _msg)

                    def _find_pipx():
                        # 1. shutil.which
                        found = shutil.which("pipx") or shutil.which("pipx.exe")
                        if found:
                            return found
                        # 2. Scripts/bin dir next to current python
                        import os
                        scripts = os.path.join(os.path.dirname(sys.executable),
                                               "Scripts" if sys.platform == "win32" else "bin")
                        for name_ in ("pipx", "pipx.exe"):
                            cand = os.path.join(scripts, name_)
                            if os.path.isfile(cand):
                                return cand
                        # 3. User base Scripts
                        import site
                        user_scripts = os.path.join(site.getusersitepackages(),
                                                     "..", "..", "Scripts" if sys.platform == "win32" else "bin")
                        for name_ in ("pipx", "pipx.exe"):
                            cand = os.path.normpath(os.path.join(user_scripts, name_))
                            if os.path.isfile(cand):
                                return cand
                        return None

                    # Ensure pipx is available on the system
                    pipx_exe = _find_pipx()
                    if not pipx_exe:
                        _cb("Installing pipx...")
                        r = subprocess.run(
                            [sys.executable, "-m", "pip", "install", "--user", "pipx", "-q"],
                            capture_output=True, **subprocess_args(text=True)
                        )
                        pipx_exe = _find_pipx()
                        if pipx_exe:
                            _reg.register("pipx", pipx_exe, installed_by="venvstudio")

                    if not pipx_exe:
                        # Test python -m pipx works
                        test = subprocess.run(
                            [sys.executable, "-m", "pipx", "--version"],
                            capture_output=True, **subprocess_args(text=True)
                        )
                        if test.returncode != 0:
                            return False, (
                                "Could not install pipx.\n\n"
                                "Install manually:\n  pip install pipx\n"
                                "Then: pipx ensurepath"
                            )

                    # Get Python version from selected Python
                    _pipx_python = _python or sys.executable
                    _pipx_pyver = ""
                    try:
                        _pv = subprocess.run(
                            [_pipx_python, "--version"],
                            capture_output=True, timeout=5,
                            **subprocess_args(text=True)
                        )
                        _pipx_pyver = (
                            _pv.stdout.strip() or _pv.stderr.strip()
                        ).replace("Python ", "")
                    except Exception:
                        pass

                    # Create marker inside pipx home (not a subdir per name)
                    _env_path.mkdir(parents=True, exist_ok=True)
                    with open(_env_path / ".venvstudio_env", "w", encoding="utf-8") as f:
                        json.dump({
                            "type": "pipx",
                            "name": _name,
                            "python_version": _pipx_pyver,
                            "python_path": _pipx_python,
                            "created": datetime.datetime.now().isoformat(),
                        }, f, indent=2)

                    _cb(f"✅ pipx environment ready at {_env_path}")
                    return True, f"pipx environment '{_name}' ready"

                return False, f"Unknown env type: {_etype}"

            def _on_alt_done(success, message):
                self.progress_bar.setVisible(False)
                self.create_btn.setEnabled(True)
                self.create_btn.setText(tr("create_environment"))
                self.name_input.setEnabled(True)
                self.env_type_combo.setEnabled(True)
                if success:
                    banner_success(
                        f"Environment '{_name}' is ready!",
                        details=[
                            f"Type: {_etype}",
                            f"Path: {_env_path}",
                        ],
                    )
                    self.status_label.setStyleSheet(self._status_style("success"))
                    self.status_label.setText(f"✅ {message}")
                    self._maybe_register_custom_location(_name, _env_path, _etype)
                    self.env_created.emit(_name)
                    # Keep dialog open so user can see commands. Cancel → Close.
                    self.cancel_btn.setText(tr("close"))
                else:
                    banner_error(f"Could not create '{_name}'", details=[str(message)])
                    self.status_label.setStyleSheet(self._status_style("danger"))
                    self.status_label.setText("❌ " + tr("failed"))
                    self.cancel_btn.setText(tr("close"))

            from src.gui.package_panel import WorkerThread
            self.worker = WorkerThread(_do_alt_create)
            self.worker.progress.connect(lambda msg: (self.progress_msg_label.setVisible(bool(msg)), self.progress_msg_label.setText(msg)))
            self.worker.finished.connect(_on_alt_done)
            self.worker.start()
            return
        # ── alt env types end ─────────────────────────────────────────────

        python_path = self.python_combo.currentData() or None

        py_exe = python_path or "python"
        location = self.location_label.text()
        import os
        venv_path = os.path.join(location, name)

        # N15: check for a name collision BEFORE showing the progress
        # bar / locking the UI down. Doing this after starting the
        # worker (as before) meant the progress bar sat there alongside
        # a popup dialog, and it wasn't clear whether creation was still
        # running. Same inline pattern as uv/poetry/conda now use.
        if not _confirm_existing_path(self, name, venv_path):
            self.status_label.setStyleSheet(self._status_style("danger"))
            self.status_label.setText(
                "❌ " + tr("cancelled_already_exists_at").format(name=name, venv_path=venv_path))
            self.status_label.setToolTip(str(venv_path))
            return

        self.progress_bar.setVisible(True)
        self.create_btn.setEnabled(False)
        self.create_btn.setText(tr("creating"))
        self.name_input.setEnabled(False)
        self.python_combo.setEnabled(False)
        self.status_label.setStyleSheet(self._status_style("accent"))
        self.status_label.setText("⚙️ " + tr("initializing"))
        self.cancel_btn.setText(tr("cancel"))
        self.cancel_btn.setObjectName("danger")
        self.cancel_btn.setStyleSheet("")

        from src.utils.platform_utils import get_platform
        # B120: the second copy in this same file, differing only in names.
        from src.gui.styles import cmd_html as _cmd_html2, get_colors as _gc2
        _H2 = _cmd_html2(_gc2(self.config.get("theme", "dark")), 18)   # B120: see above
        _c = _H2["cmd"]
        _p = _H2["arg"]
        _k = _H2["ph"]
        _ln = _H2["line"]
        _nt = _H2["note"]
        _ttl = _H2["title"]
        if get_platform() == "windows":
            activate_cmd = _ln(_p(venv_path + "\\Scripts\\Activate.ps1"))
            activate_note = _nt("Activate (Windows PowerShell):")
        else:
            activate_cmd = _ln(_c("source") + " " + _p(f"{venv_path}/bin/activate"))
            activate_note = _nt("Activate (Linux/macOS):")
        html = (
            _ttl("🐍", "Python venv", _H2["c"]["accent"]) +
            _nt("Create virtual environment:") +
            _ln(_k("python") + " -m " + _c("venv") + " " + _p(venv_path)) +
            activate_note +
            activate_cmd +
            _nt("Upgrade pip:") +
            _ln(_c("pip") + " install --upgrade " + _k("pip")) +
            _nt("Install packages:") +
            _ln(_c("pip") + " install " + _k("numpy") + " " + _k("pandas")) +
            _nt("Save dependencies:") +
            _ln(_c("pip") + " freeze > " + _p("requirements.txt")) +
            _nt("Deactivate:") +
            _ln(_c("deactivate"))
        )
        self.cmd_label.setHtml(html)

        try:
            from src.utils.logger import banner_command as _bc_v
            _py_v = python_path or "python"
            _vs_eq_v = f"vs create {name}"
            if python_path:
                _vs_eq_v += f" --python {python_path}"
            _bc_v([_py_v, "-m", "venv", venv_path],
                  context=f"Create venv {_ectx(name)}", vs_equivalent=_vs_eq_v)
        except Exception:
            pass

        # CreateWorker has no path parameter -- it always creates
        # into self.venv_manager.base_dir. To support a custom
        # location for just THIS plain venv without ever touching
        # the persistent default (Bayram, 2026-08-14), temporarily
        # swap base_dir for the duration of this one creation and
        # restore it in _on_finished (never in config -- set_base_dir
        # only changes the in-memory value CreateWorker reads, it
        # doesn't persist anything).
        self._pending_create_name = name
        self._pending_create_location = location
        _real_default = self.config.get_venv_base_dir()
        if str(Path(location)) != str(Path(str(_real_default))):
            self.venv_manager.set_base_dir(Path(location))

        self.worker = CreateWorker(
            self.venv_manager, name, python_path,
            with_pip=True,
            system_site_packages=self.system_packages_cb.isChecked(),
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _on_progress(self, message):
        self.status_label.setText(f"⏳ {message}")

    def _on_finished(self, success, message):
        self.worker = None
        self._reset_ui()

        # Restore the REAL persistent default -- see the temporary
        # swap made before starting CreateWorker. Runs whether the
        # creation succeeded or failed, so a failed custom-location
        # attempt never leaves base_dir pointed somewhere else.
        _real_default = self.config.get_venv_base_dir()
        self.venv_manager.set_base_dir(Path(str(_real_default)))

        if success:
            name = self.name_input.text().strip()
            self.config.add_recent_env(name)
            _loc = getattr(self, "_pending_create_location", None)
            if _loc:
                self._maybe_register_custom_location(name, Path(_loc) / name, "venv")
            self.env_created.emit(name)
            self.status_label.setText("✅ " + message)
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
            # Don't auto-close — keep dialog open so user can read the
            # educational commands on the right. Cancel button becomes Close.
            self.cancel_btn.setText(tr("close"))
        else:
            self.status_label.setText("❌ " + message[:200])
            QMessageBox.critical(self, tr("error"), message)

    def _on_cancel(self):
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(
                self, tr("cancel"),
                tr("are_you_sure_you_want_to"),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply == QMessageBox.Yes:
                self.status_label.setText("⛔ " + tr("cancelling"))
                self.worker.cancel()
                self.worker.quit()          # ask thread to stop
                self.worker.wait(1000)      # max 1s — don't block UI
                self._reset_ui()
                self.status_label.setText("⛔ " + tr("creation_cancelled"))
        else:
            self.reject()

    def _reset_ui(self):
        self.create_btn.setEnabled(True)
        self.create_btn.setText("    " + tr("create_environment") + "  ")
        self.name_input.setEnabled(True)
        self.python_combo.setEnabled(True)
        self.cancel_btn.setText(tr("cancel"))
        self.cancel_btn.setObjectName("secondary")
        self.cancel_btn.setStyleSheet("")

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.quit()
            self.worker.wait(500)   # max 0.5s — accept event regardless
        super().closeEvent(event)

    def _create_modern_env(self, name, env_type):
        """Create Hatch, PDM, or Pixi environment."""
        import os, shutil as _shutil, subprocess, json, datetime
        from src.utils.platform_utils import subprocess_args

        location = self.location_label.text()
        env_path = os.path.join(location, name)
        python_path = (
            self.python_combo.currentData() or None
            if hasattr(self, "python_combo") else None
        )

        # ── Tool availability check ───────────────────────────────────────
        _tool_install_hints = {
            "hatch": "pip install hatch",
            "pdm":   "pip install pdm",
            "pixi":  "curl -fsSL https://pixi.sh/install.sh | bash",
        }

        def _find_tool_exe(tool):
            import os, sys as _sys2
            # For pixi: prefer user-installed pixi over system/pip pixi
            if tool == "pixi":
                _candidates = [
                    os.path.expanduser("~/.pixi/bin/pixi"),
                    os.path.join(os.environ.get("LOCALAPPDATA", ""), ".pixi", "bin", "pixi.exe"),
                    os.path.join(os.environ.get("USERPROFILE", ""), ".pixi", "bin", "pixi.exe"),
                ]
                for _c in _candidates:
                    if os.path.isfile(_c) and os.access(_c, os.X_OK):
                        try:
                            _r = subprocess.run([_c, "--version"],
                                                capture_output=True, timeout=5, **subprocess_args(text=True))
                            _out = (_r.stdout + _r.stderr).lower()
                            if "pixi" in _out and "pixiv" not in _out:
                                return _c
                        except Exception:
                            pass
                return None
            found = _shutil.which(tool)
            if found:
                return found
            if _sys2.platform == "win32":
                _extras = [
                    os.path.join("C:\\Program Files\\Python314\\Scripts", f"{tool}.exe"),
                    os.path.join(os.environ.get("APPDATA", ""), "Python", "Python314",
                                 "Scripts", f"{tool}.exe"),
                    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python",
                                 "Python314", "Scripts", f"{tool}.exe"),
                ]
                for _c in _extras:
                    if os.path.isfile(_c):
                        return _c
            return None

        _tool_exe = _find_tool_exe(env_type)
        if not _tool_exe:
            try:
                import sys as _sys
                _r = subprocess.run(
                    [_sys.executable, "-m", env_type, "--version"],
                    capture_output=True, timeout=5
                , **subprocess_args(text=True))
                if _r.returncode == 0:
                    _tool_exe = _sys.executable
            except Exception:
                pass

        if not _tool_exe:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, tr("not_found").format(env_type=env_type),
                f"{env_type} is not installed or not on PATH.\n\n"
                f"Install it with:\n    {_tool_install_hints.get(env_type, f'pip install {env_type}')}\n\n"
                f"Then restart VenvStudio."
            )
            return

        # ── UI setup ─────────────────────────────────────────────────────
        # Same lock-down as the conda / uv / poetry / pipx branches: the
        # form is disabled while the worker runs and restored by the
        # done/error handler -- no auto-close.
        self.progress_bar.setVisible(True)
        self.create_btn.setEnabled(False)
        self.create_btn.setText(tr("creating"))
        self.name_input.setEnabled(False)
        self.env_type_combo.setEnabled(False)
        self.status_label.setStyleSheet(self._status_style("accent"))
        self.status_label.setText("⚙️ " + tr("creating_environment").format(env_type=env_type))

        _etype = env_type
        _name  = name
        _path  = env_path
        _py    = python_path

        try:
            from src.utils.logger import banner_start, banner_success, banner_error
        except ImportError:
            banner_start = banner_success = banner_error = lambda *a, **kw: None

        banner_start(
            f"Creating {_etype} environment '{_name}'",
            details=[f"Type: {_etype}", f"Path: {_path}", f"Python: {_py or 'system default'}"]
        )

        from src.gui.workers import CreateWorker as _CW
        import threading

        def _run():
            try:
                os.makedirs(_path, exist_ok=True)
                _hatch_env_path = ""  # populated below only for _etype == "hatch"
                if _etype == "hatch":
                    cmd = [_shutil.which("hatch") or "hatch", "new", _name]
                    r = subprocess.run(cmd, capture_output=True, 
                                       cwd=location, **subprocess_args(text=True))
                    if r.returncode != 0:
                        raise RuntimeError(r.stderr or r.stdout or "hatch new failed")
                    # `hatch new` only writes the project skeleton
                    # (pyproject.toml) -- it does NOT build the virtualenv.
                    # Without this explicit `hatch env create`, no venv
                    # exists yet, so every later `hatch env find` (used to
                    # locate the real venv for listing/installing/size)
                    # fails, silently falls back to this project dir, and
                    # that wrong path gets cached -- which is why listing
                    # and installing looked broken. This is exactly the
                    # sequence the tool's own command hint shows: new ->
                    # env create -> shell.
                    _hatch_exe = _shutil.which("hatch") or "hatch"
                    _create_cmd = [_hatch_exe, "env", "create"]
                    if _py:
                        _create_cmd += ["--python", _py]
                    _rc = subprocess.run(_create_cmd, capture_output=True, 
                                         cwd=_path, timeout=120, **subprocess_args(text=True))
                    if _rc.returncode != 0:
                        raise RuntimeError(_rc.stderr or _rc.stdout or "hatch env create failed")
                    # Resolve the real venv path now, while we're in the
                    # right cwd, and persist it below so nothing has to
                    # guess it later.
                    try:
                        _rf = subprocess.run([_hatch_exe, "env", "find"],
                                             capture_output=True, 
                                             cwd=_path, timeout=10, **subprocess_args(text=True))
                        if _rf.returncode == 0:
                            _hatch_env_path = _rf.stdout.strip()
                    except Exception:
                        pass
                elif _etype == "pdm":
                    os.makedirs(_path, exist_ok=True)
                    _pdm_exe = _shutil.which("pdm") or "pdm"
                    cmd = [_pdm_exe, "init", "--non-interactive"]
                    if _py:
                        cmd += ["--python", _py]
                    r = subprocess.run(cmd, capture_output=True, 
                                       cwd=_path, **subprocess_args(text=True))
                    if r.returncode != 0:
                        raise RuntimeError(r.stderr or r.stdout or "pdm init failed")
                    # `pdm init` only writes pyproject.toml -- like `hatch new`,
                    # it does NOT build the virtualenv. PDM keeps its venv
                    # inside the project dir (`.venv`), so unlike hatch this
                    # needs no separate real-path resolution -- just force
                    # materialization so listing/install don't find an empty
                    # project dir with no pip in it.
                    _rc = subprocess.run([_pdm_exe, "install"], capture_output=True,
                                         cwd=_path, timeout=120,
                                         **subprocess_args(text=True))
                    if _rc.returncode != 0:
                        raise RuntimeError(_rc.stderr or _rc.stdout or "pdm install failed")
                elif _etype == "pixi":
                    _pixi_exe = _tool_exe or _shutil.which("pixi") or "pixi"
                    cmd = [_pixi_exe, "init", _path]
                    r = subprocess.run(cmd, capture_output=True, 
                                       cwd=location, **subprocess_args(text=True))
                    if r.returncode != 0:
                        _combined = (r.stderr or "") + (r.stdout or "")
                        # If pixi needs migration, run migrate first then retry
                        if "migrate" in _combined.lower() or "database" in _combined.lower():
                            subprocess.run([_pixi_exe, "migrate"],
                                           capture_output=True, timeout=30,
                                           **subprocess_args(text=True))
                            r = subprocess.run(cmd, capture_output=True, 
                                               cwd=location, **subprocess_args(text=True))
                        if r.returncode != 0:
                            raise RuntimeError(r.stderr or r.stdout or "pixi init failed")
                    # `pixi init` only writes the manifest (pixi.toml) -- with
                    # NO python dependency in it. `pixi install` on that empty
                    # manifest materializes an env with no interpreter at all
                    # (confirmed 2026-08-10: real pixi errored "No Python
                    # interpreter found in the dependencies" on first install
                    # attempt). `pixi add python` is what's actually needed --
                    # it both declares the dependency AND installs it,
                    # matching what package_ops.py's install flow already
                    # does before adding pypi packages.
                    _pixi_py_spec = "python"
                    if _py:
                        try:
                            _pv = subprocess.run([_py, "--version"], capture_output=True,
                                                 timeout=5, **subprocess_args(text=True))
                            _pv_str = (_pv.stdout.strip() or _pv.stderr.strip()).replace("Python ", "")
                            if _pv_str:
                                _parts = _pv_str.split(".")
                                if len(_parts) >= 2:
                                    _pixi_py_spec = f"python=={_parts[0]}.{_parts[1]}.{_parts[2] if len(_parts) > 2 else '*'}"
                        except Exception:
                            pass
                    _rc = subprocess.run([_pixi_exe, "add", _pixi_py_spec], capture_output=True,
                                         cwd=_path, timeout=180,
                                         **subprocess_args(text=True))
                    if _rc.returncode != 0:
                        # Version-specific add can fail if that exact patch isn't
                        # in the conda channel yet -- fall back to unconstrained.
                        _rc = subprocess.run([_pixi_exe, "add", "python"], capture_output=True,
                                             cwd=_path, timeout=180,
                                             **subprocess_args(text=True))
                        if _rc.returncode != 0:
                            raise RuntimeError(_rc.stderr or _rc.stdout or "pixi add python failed")
                marker = os.path.join(_path, ".venvstudio_env")

                # Detect actual Python version if not specified
                _python_version = ""
                if _py:
                    try:
                        _rv = subprocess.run([_py, "--version"],
                                             capture_output=True, timeout=5, **subprocess_args(text=True))
                        _python_version = (_rv.stdout.strip() or _rv.stderr.strip()).replace("Python ", "")
                    except Exception:
                        pass
                if not _python_version:
                    import sys as _sys
                    _python_version = f"{_sys.version_info.major}.{_sys.version_info.minor}.{_sys.version_info.micro}"

                _marker_data = {
                    "type": _etype, "name": _name,
                    "created": datetime.datetime.now().isoformat(),
                    "python": _py or "",
                    "python_version": _python_version,
                }
                if _etype == "hatch" and _hatch_env_path:
                    _marker_data["hatch_env_path"] = _hatch_env_path
                with open(marker, "w", encoding="utf-8") as f:
                    json.dump(_marker_data, f, indent=2)

                from PySide6.QtCore import QMetaObject, Qt
                QMetaObject.invokeMethod(self, "_on_modern_done",
                                         Qt.QueuedConnection)
            except Exception as e:
                self._modern_error = str(e)
                from PySide6.QtCore import QMetaObject, Qt
                QMetaObject.invokeMethod(self, "_on_modern_error",
                                         Qt.QueuedConnection)

        self._modern_error = ""
        self._modern_name  = _name
        self._modern_etype = _etype
        self._modern_path  = _path
        t = threading.Thread(target=_run, daemon=True)
        t.start()

    def _on_modern_done(self):
        banner_success = lambda *a, **kw: None
        try:
            from src.utils.logger import banner_success
        except ImportError:
            pass
        self.progress_bar.setVisible(False)
        self.create_btn.setEnabled(True)
        self.create_btn.setText(tr("create_environment"))
        self.name_input.setEnabled(True)
        self.env_type_combo.setEnabled(True)
        banner_success(
            f"{self._modern_etype} environment '{self._modern_name}' created",
            details=[f"Path: {self._modern_path}"]
        )
        self.status_label.setStyleSheet(self._status_style("success"))
        self.status_label.setText(
            "✅ " + tr("environment_created").format(modern_etype=self._modern_etype, modern_name=self._modern_name))
        self._maybe_register_custom_location(self._modern_name, self._modern_path, self._modern_etype)
        self.env_created.emit(self._modern_name)
        # Keep dialog open so user can see commands. Cancel -> Close.
        # hatch/pdm/pixi used to call self.accept() here, closing the dialog
        # while every other env type stays open -- that was the bug.
        self.cancel_btn.setText(tr("close"))

    def _on_modern_error(self):
        banner_error = lambda *a, **kw: None
        try:
            from src.utils.logger import banner_error
        except ImportError:
            pass
        self.progress_bar.setVisible(False)
        self.create_btn.setEnabled(True)
        self.create_btn.setText(tr("create_environment"))
        self.name_input.setEnabled(True)
        self.env_type_combo.setEnabled(True)
        banner_error(
            f"Failed to create {self._modern_etype} environment '{self._modern_name}'",
            details=[self._modern_error]
        )
        self.status_label.setStyleSheet(self._status_style("danger"))
        self.status_label.setText("❌ " + tr("error_2").format(p0=self._modern_error[:80]))
        self.cancel_btn.setText(tr("close"))
