"""VenvStudio — Conflict Manager Dialog
Tools → Conflict Manager: search packages for known compatibility issues.
"""
# B237: console-flash suppression + UTF-8 decoding for every subprocess.
try:
    from src.utils.platform_utils import subprocess_args
except Exception:                                    # pragma: no cover
    def subprocess_args(**kw):
        return kw

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox, QFrame, QSizePolicy, QAbstractItemView, QProgressBar,
    QGroupBox, QFileDialog, QMessageBox,
)
from src.gui.styles import themed
from src.utils.i18n import tr
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from PySide6.QtGui import QColor
import csv
import json

from src.utils.constants import CONFLICT_RULES, CONFLICT_RULES_ALIASES
from src.utils.platform_utils import fit_table_columns as _fit_cols
from src.gui.off_ui import off_ui
from src.gui.icon_font import plain

_ENV_TYPES = ["venv", "uv", "poetry", "conda", "pipx", "hatch", "pdm", "pixi"]

_SEVERITY_COLOR = {
    "error":   ("#f38ba8", "⛔"),
    "warning": ("#f9e2af", "⚠️"),
    "ok":      ("#a6e3a1", "✅"),
}


def confirm_removal(parent, packages, python_exe, env_type: str = "") -> bool:
    """Ask before an uninstall that would break something. One function.

    B32. The Conflict Manager is supposed to sit in front of every install
    AND every removal, and the removal half did not exist: three separate
    places called pip uninstall and none of them looked at what else in the
    environment needed the package. pip does not look either -- it removes
    numpy and leaves pandas importing it.

    Written once here, rather than in each of the three, because the rule
    that keeps being learned in this project is that the same decision in
    two files becomes two different decisions. Returns True to go ahead.

    Says nothing when there is nothing to say, so the ordinary case costs
    the user no extra click. Never refuses on its own: it is the user's
    environment, and "numpy is needed by pandas" may be exactly why they
    are removing it.
    """
    if not packages:
        return True
    try:
        from src.core.conflict_resolver import check_removal
        _rep = check_removal(packages, python_exe=python_exe)
    except Exception:
        return True                     # a broken check must not block work
    if not _rep.warnings:
        return True

    _lines = []
    for _f in _rep.warnings:
        _dep = _f.get("dependents") or []
        _shown = ", ".join(_dep[:10])
        if len(_dep) > 10:
            _shown += tr("msg.and_n_more").format(n=len(_dep) - 10)
        _lines.append("• " + tr("msg.removal_breaks_one").format(
            pkg=_f.get("name", ""), n=len(_dep), dependents=_shown))

    _reply = QMessageBox.warning(
        parent, tr("dlg.removal_dependents"),
        tr("msg.removal_dependents_body").format(details="\n".join(_lines)),
        QMessageBox.Yes | QMessageBox.No,
    )
    return _reply == QMessageBox.Yes


def _normalize(pkg: str) -> str:
    return pkg.strip().lower().replace("_", "-")


def _lookup(pkg: str):
    key = _normalize(pkg)
    rule_key = CONFLICT_RULES_ALIASES.get(pkg, CONFLICT_RULES_ALIASES.get(key, key))
    return rule_key, CONFLICT_RULES.get(rule_key)


def _check_package(pkg: str, env_type: str, py_ver):
    _, rule = _lookup(pkg)
    if not rule:
        return [("ok", "No known compatibility issues.")]
    issues = []
    sev = rule.get("severity", "warning")
    if py_ver:
        max_py = rule.get("max_python")
        min_py = rule.get("min_python")
        if max_py and py_ver > tuple(int(x) for x in max_py.split(".")):
            issues.append((sev, f"Requires Python ≤ {max_py} (env has Python {py_ver[0]}.{py_ver[1]})"))
        if min_py and py_ver < tuple(int(x) for x in min_py.split(".")):
            issues.append((sev, f"Requires Python ≥ {min_py} (env has Python {py_ver[0]}.{py_ver[1]})"))
    if env_type in rule.get("blocked_envs", []):
        issues.append((sev, f"Not compatible with {env_type} environments."))
    if not issues:
        issues.append(("ok", "No issues for the selected Python/env combination."))
    note = rule.get("note", "")
    if note:
        issues.append(("note", f"ℹ️ {note}"))
    return issues


class _ScanWorker(QThread):
    done = Signal(list)   # list of (pkg_name, issues)

    def __init__(self, pkg_names, env_type, py_ver, parent=None):
        super().__init__(parent)
        self._pkgs    = pkg_names
        self._env_type = env_type
        self._py_ver  = py_ver

    def run(self):
        results = []
        for pkg in self._pkgs:
            issues = _check_package(pkg, self._env_type, self._py_ver)
            # Bayram (2026-08-13): "hepsi gorunsun, ister uyumlu ister
            # uyumsuz" -- show every scanned package's verdict, not just
            # the ones with a problem. This also matters for the planned
            # dependency view (5000+ packages someday): a package with no
            # issues today is still relevant context once its deps show up.
            results.append((pkg, issues))
        self.done.emit(results)


class ConflictManagerDialog(QDialog):

    def __init__(self, parent=None, env_type="venv",
                 py_version=None, installed_packages=None,
                 pip_manager=None):
        super().__init__(parent)
        self.setWindowTitle("🧩 " + tr("conflict_manager"))
        # QDialog's default flags show only a close button on most
        # platforms. Just OR-ing in the minimize/maximize hints on top
        # of the default Dialog flags (first attempt) made this an
        # "owned" child window of MainWindow -- Windows then minimizes
        # the OWNER along with an owned window to keep them together,
        # so clicking minimize here took VenvStudio down with it
        # (Bayram, 2026-08-13). Setting Qt.Window as the base flag
        # instead of Qt.Dialog makes this a genuinely independent
        # top-level window with its own taskbar entry, so minimize/
        # maximize behave independently of MainWindow.
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowMinimizeButtonHint
            | Qt.WindowMaximizeButtonHint
            | Qt.WindowCloseButtonHint
        )
        self.resize(860, 600)
        self.setMinimumWidth(760)  # button labels were clipping below this (v1.6.45/46 fix, re-applied)
        self._env_type         = env_type
        self._py_ver           = py_version      # (major, minor) or None
        self._installed_pkgs   = installed_packages or []  # list of pkg names
        self._pip_manager      = pip_manager
        self._scan_worker      = None

        self._build_ui()
        self._populate_all_table()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)

        # ── top bar ───────────────────────────────────────────────────────────
        bar = QHBoxLayout()
        bar.addWidget(QLabel(tr("env_type")))
        self._env_cb = QComboBox()
        self._env_cb.addItems(_ENV_TYPES)
        if self._env_type in _ENV_TYPES:
            self._env_cb.setCurrentText(self._env_type)
        self._env_cb.setFixedWidth(110)
        bar.addWidget(self._env_cb)

        bar.addSpacing(16)
        bar.addWidget(QLabel("Python:"))
        self._py_cb = QComboBox()
        self._py_cb.setFixedWidth(160)
        self._py_cb.setEditable(False)
        self._populate_python_dropdown()
        bar.addWidget(self._py_cb)

        bar.addStretch()
        self._scan_btn = QPushButton("🔎 " + tr("scan_installed_packages"))
        self._scan_btn.setToolTip(
            tr("check_all_packages_installed_in_the")
        )
        self._scan_btn.setEnabled(bool(self._installed_pkgs or self._pip_manager))
        bar.addWidget(self._scan_btn)
        root.addLayout(bar)

        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        root.addWidget(sep)

        # ── search ────────────────────────────────────────────────────────────
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("🔍 " + tr("search_package")))
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText(tr("type_a_package_name"))
        search_row.addWidget(self._search_edit, 1)
        self._search_btn = QPushButton(tr("check"))
        self._search_btn.setFixedWidth(80)
        search_row.addWidget(self._search_btn)
        root.addLayout(search_row)

        self._result_label = QLabel("")
        self._result_label.setWordWrap(True)
        self._result_label.setTextFormat(Qt.RichText)
        self._result_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        root.addWidget(self._result_label)

        sep2 = QFrame(); sep2.setFrameShape(QFrame.HLine)
        root.addWidget(sep2)

        # ── table (all rules + scan results) ──────────────────────────────────
        self._table_label = QLabel(tr("b_all_known_rules_b_filtered"))
        root.addWidget(self._table_label)

        filter_row = QHBoxLayout()
        self._filter_edit = QLineEdit()
        self._filter_edit.setPlaceholderText(tr("filter_by_package_name"))
        filter_row.addWidget(self._filter_edit, 1)
        self._show_all_btn = QPushButton(tr("show_all"))
        self._show_all_btn.setFixedWidth(110)  # 80px clipped "Show All" to a few middle letters (Bayram, 2026-08-14)
        self._show_all_btn.setCheckable(True)
        self._show_all_btn.setChecked(True)
        filter_row.addWidget(self._show_all_btn)
        root.addLayout(filter_row)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(4)
        root.addWidget(self._progress)

        from src.gui.widgets import RowTable
        self._table = RowTable()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(
            [tr("package"), tr("min_python"), tr("max_python"), tr("blocked_envs"), tr("note")])
        self._table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.verticalHeader().setVisible(False)
        _fit_cols(self._table)  # B269
        root.addWidget(self._table, 1)

        # ── detail panel (Bayram, 2026-08-13: "basit ama bol secenekli" --
        # stays hidden until a row is clicked, so the default view is just
        # the table; clicking a package expands into full explanation +
        # the real install command + directive action buttons) ──
        self._detail_box = QGroupBox(tr("package_detail"))
        self._detail_box.setVisible(False)
        detail_layout = QVBoxLayout(self._detail_box)
        self._detail_label = QLabel("")
        self._detail_label.setWordWrap(True)
        self._detail_label.setTextFormat(Qt.RichText)
        detail_layout.addWidget(self._detail_label)
        self._detail_cmd_label = QLabel("")
        self._detail_cmd_label.setWordWrap(True)
        self._detail_cmd_label.setStyleSheet(
            "font-family: Consolas, monospace; background-color: rgba(255,255,255,20); "
            "padding: 6px; border-radius: 4px;"
        )
        detail_layout.addWidget(self._detail_cmd_label)
        detail_btn_row = QHBoxLayout()
        self._detail_install_btn = QPushButton(plain("🚀 " + tr("install")))
        self._detail_install_btn.setObjectName("primary")
        self._detail_create_env_btn = QPushButton("🌱 " + tr("create_new_environment_2"))
        # Re-added after a lost merge (2026-08-14) -- CONFLICT_RULES has a
        # real "alternative" field on 16 packages (e.g. pygame -> pygame-ce);
        # label is set dynamically per-package in _on_row_selected so it
        # names the actual suggestion, not a generic "try something else".
        self._detail_alt_btn = QPushButton("🔄 " + tr("try_alternative"))
        self._detail_learn_btn = QPushButton("📚 " + tr("open_in_learn"))
        detail_btn_row.addWidget(self._detail_install_btn)
        detail_btn_row.addWidget(self._detail_create_env_btn)
        detail_btn_row.addWidget(self._detail_alt_btn)
        detail_btn_row.addWidget(self._detail_learn_btn)
        detail_btn_row.addStretch()
        detail_layout.addLayout(detail_btn_row)
        root.addWidget(self._detail_box)

        btn_row = QHBoxLayout()
        # Re-added after a lost merge (2026-08-14) -- exports whatever is
        # currently in the table (all-rules browse OR scan results) to a
        # file the user picks.
        export_csv_btn = QPushButton("📄 " + tr("export_csv"))
        export_json_btn = QPushButton("📄 " + tr("export_json"))
        export_csv_btn.clicked.connect(lambda: self._export_table("csv"))
        export_json_btn.clicked.connect(lambda: self._export_table("json"))
        btn_row.addWidget(export_csv_btn)
        btn_row.addWidget(export_json_btn)
        btn_row.addStretch()
        close_btn = QPushButton(tr("close"))
        close_btn.clicked.connect(self.accept)
        close_btn.setFixedWidth(90)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

        # ── connections ───────────────────────────────────────────────────────
        self._search_btn.clicked.connect(self._do_search)
        self._search_edit.returnPressed.connect(self._do_search)
        self._env_cb.currentTextChanged.connect(self._on_context_changed)
        self._py_cb.currentTextChanged.connect(self._on_context_changed)
        self._filter_edit.textChanged.connect(self._populate_all_table)
        self._show_all_btn.toggled.connect(self._populate_all_table)
        self._scan_btn.clicked.connect(self._do_scan)
        self._table.itemSelectionChanged.connect(self._on_row_selected)
        self._detail_install_btn.clicked.connect(self._on_detail_install)
        self._detail_create_env_btn.clicked.connect(self._on_detail_create_env)
        self._detail_learn_btn.clicked.connect(self._on_detail_open_learn)
        self._detail_alt_btn.clicked.connect(self._on_detail_try_alternative)

        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(200)
        self._filter_timer.timeout.connect(self._populate_all_table)
        self._filter_edit.textChanged.connect(lambda _: self._filter_timer.start())

    # ── Python dropdown ───────────────────────────────────────────────────────

    def _populate_python_dropdown(self):
        """Fill Python dropdown with Python installations from Settings → Python."""
        import subprocess, os
        try:
            from src.utils.platform_utils import find_system_pythons
            system_pythons = find_system_pythons()
        except Exception:
            system_pythons = []

        seen = {}  # version_str -> path (deduplicate)
        for version, path in system_pythons:
            try:
                r = off_ui(subprocess.run,
                    [str(path), "-c",
                     "import sys; print('%d.%d' % sys.version_info[:2])"],
                    capture_output=True, timeout=5
                , **subprocess_args(text=True))
                if r.returncode == 0:
                    v = r.stdout.strip()
                    if v not in seen:
                        seen[v] = str(path)
            except Exception:
                pass

        for v in sorted(seen.keys(), reverse=True,
                        key=lambda x: tuple(int(i) for i in x.split("."))):
            self._py_cb.addItem(f"Python {v}", v)

        # Select current env's Python version
        if self._py_ver:
            txt = f"{self._py_ver[0]}.{self._py_ver[1]}"
            for i in range(self._py_cb.count()):
                if self._py_cb.itemData(i) == txt:
                    self._py_cb.setCurrentIndex(i)
                    return
            # Not found — add it
            self._py_cb.insertItem(0, f"Python {txt}", txt)
            self._py_cb.setCurrentIndex(0)
        elif self._py_cb.count() > 0:
            self._py_cb.setCurrentIndex(0)

    # ── helpers ───────────────────────────────────────────────────────────────

    def _current_py_ver(self):
        # itemData stores "X.Y" string; fallback to parsing display text
        data = self._py_cb.currentData()
        txt  = data or self._py_cb.currentText().strip().replace("Python ", "")
        try:
            parts = txt.split(".")
            return (int(parts[0]), int(parts[1]))
        except Exception:
            return None

    def _on_context_changed(self):
        if self._search_edit.text().strip():
            self._do_search()
        self._populate_all_table()

    # ── search ────────────────────────────────────────────────────────────────

    def _do_search(self):
        pkg = self._search_edit.text().strip()
        if not pkg:
            self._result_label.setText("")
            return
        env_type = self._env_cb.currentText()
        py_ver   = self._current_py_ver()
        issues   = _check_package(pkg, env_type, py_ver)
        lines    = [f"<b>Results for <code>{pkg}</code>:</b><br>"]
        for sev, msg in issues:
            col = {"ok": "#a6e3a1", "error": "#f38ba8",
                   "warning": "#f9e2af"}.get(sev, "#89b4fa")
            icon = {"ok": "✅", "error": "⛔", "warning": "⚠️"}.get(sev, "ℹ️")
            lines.append(f'<span style="color:{col}">{icon} {msg}</span><br>')
        self._result_label.setText(themed("".join(lines)))

    # ── scan ──────────────────────────────────────────────────────────────────

    def _do_scan(self):
        """Scan installed packages in background thread."""
        self._scan_btn.setEnabled(False)
        self._progress.setVisible(True)
        self._progress.setRange(0, 0)  # indeterminate

        # Collect package names
        pkgs = list(self._installed_pkgs)
        if not pkgs and self._pip_manager:
            try:
                pkgs = [p.name for p in self._pip_manager.list_packages()]
            except Exception:
                pass

        env_type = self._env_cb.currentText()
        py_ver   = self._current_py_ver()

        self._scan_worker = _ScanWorker(pkgs, env_type, py_ver, parent=self)
        self._scan_worker.done.connect(self._on_scan_done)
        self._scan_worker.start()

    def _on_scan_done(self, results):
        self._scan_btn.setEnabled(True)
        self._progress.setVisible(False)

        if not results:
            # Only reachable now if there were literally no packages to
            # scan (empty env) -- results always has an entry per package
            # since the worker stopped discarding "ok" ones.
            self._table_label.setText(
                tr("b_scan_complete_b_no_packages"))
            self._populate_all_table()
            return

        problem_count = sum(
            1 for _, issues in results
            if any(s in ("error", "warning") for s, _ in issues)
        )
        if problem_count:
            self._table_label.setText(
                tr("b_scan_results_b_package_s").format(len=len(results), problem_count=problem_count))
        else:
            self._table_label.setText(
                tr("b_scan_results_b_package_s_2").format(len=len(results)))

        # Bayram (2026-08-13): "hepsi gorunsun, ister uyumlu ister
        # uyumsuz" -- leave the toggle as the user last set it instead of
        # forcing "problems only". The worker now includes every scanned
        # package regardless, so this table already shows everything.
        self._table.setRowCount(len(results))
        for r, (pkg, issues) in enumerate(results):
            worst = "ok"
            for sev, _ in issues:
                if sev == "error":
                    worst = "error"
                    break
                if sev == "warning":
                    worst = "warning"
            icon = _SEVERITY_COLOR.get(worst, ("", ""))[1]
            self._table.setItem(r, 0, QTableWidgetItem(f"{icon} {pkg}"))

            _, rule = _lookup(pkg)
            if rule:
                self._table.setItem(r, 1, QTableWidgetItem(rule.get("min_python") or "—"))
                self._table.setItem(r, 2, QTableWidgetItem(rule.get("max_python") or "—"))
                blocked = ", ".join(rule.get("blocked_envs", [])) or "—"
                self._table.setItem(r, 3, QTableWidgetItem(blocked))
                self._table.setItem(r, 4, QTableWidgetItem(rule.get("note", "")))
            else:
                self._table.setItem(r, 1, QTableWidgetItem("—"))
                self._table.setItem(r, 2, QTableWidgetItem("—"))
                self._table.setItem(r, 3, QTableWidgetItem("—"))
                self._table.setItem(r, 4, QTableWidgetItem(tr("st.no_known_issues")))

            if worst in ("error", "warning"):
                bg = QColor(themed(_SEVERITY_COLOR[worst][0]))
                bg.setAlpha(60)
                for c in range(5):
                    item = self._table.item(r, c)
                    if item:
                        item.setBackground(bg)

        self._table.resizeRowsToContents()

    # ── detail panel (2026-08-13, educational/directive Conflict Manager) ──

    def _install_command_for(self, pkg_name, env_type):
        """Real, literal command a user would type -- the 'live demonstration'
        part of the educational pillar. Not run automatically; shown as text
        (see _on_detail_install for the actual, safe, one-click version that
        reuses N9's real install pipeline instead of shelling out blind)."""
        cmds = {
            "venv": f"pip install {pkg_name}",
            "uv": f"uv pip install {pkg_name}",
            "poetry": f"poetry add {pkg_name}",
            "conda": f"conda install {pkg_name}",
            "pipx": f"pipx install {pkg_name}",
            "hatch": f"hatch run pip install {pkg_name}",
            "pdm": f"pdm add {pkg_name}",
            "pixi": f"pixi add {pkg_name}",
        }
        return cmds.get(env_type, f"pip install {pkg_name}")

    def _find_learn_topic(self, pkg_name):
        """Best-effort match against LEARN_CATEGORIES' existing "Library —
        Description" title convention (e.g. "NumPy — Fast N-Dimensional
        Arrays") -- no manual per-package curation needed, and packages with
        no matching topic simply get no button (Bayram, 2026-08-13: graceful
        degradation over forcing a match). A few common PyPI-name-vs-display-
        name aliases are handled explicitly since they don't share a substring
        (torch/PyTorch, scikit-learn/sklearn, transformers/Hugging Face)."""
        try:
            from src.gui.learn_content import LEARN_CATEGORIES
        except Exception:
            return None
        aliases = {
            "torch": "pytorch", "sklearn": "scikit-learn",
            "transformers": "hugging face transformers",
            "langchain": "langchain",
        }
        pkg_norm = pkg_name.lower().replace("-", "").replace("_", "")
        alt_norm = aliases.get(pkg_name.lower(), "").replace("-", "").replace(" ", "")
        for cat in LEARN_CATEGORIES:
            for topic in cat.get("topics", []):
                title = topic.get("title", "")
                subject = title.split("—")[0].strip()
                subject_norm = subject.lower().replace("-", "").replace("_", "").replace(" ", "")
                if pkg_norm and pkg_norm in subject_norm:
                    return title
                if alt_norm and alt_norm in subject_norm:
                    return title
        return None

    def _on_row_selected(self):
        rows = self._table.selectionModel().selectedRows() if self._table.selectionModel() else []
        if not rows:
            self._detail_box.setVisible(False)
            return
        item = self._table.item(rows[0].row(), 0)
        if not item:
            self._detail_box.setVisible(False)
            return
        # Column 0 text is "{icon} {pkg_name}" -- strip the icon prefix.
        raw_text = item.text()
        pkg_name = raw_text.split(" ", 1)[1].strip() if " " in raw_text else raw_text.strip()
        self._detail_pkg = pkg_name

        env_type = self._env_cb.currentText()
        py_ver = self._current_py_ver()
        issues = _check_package(pkg_name, env_type, py_ver)
        worst = "ok"
        note_lines = []
        for sev, msg in issues:
            if sev == "error":
                worst = "error"
            elif sev == "warning" and worst != "error":
                worst = "warning"
            note_lines.append(f"{_SEVERITY_COLOR.get(sev, ('', 'ℹ️'))[1]} {msg}")

        color, icon = _SEVERITY_COLOR.get(worst, ("", "✅"))
        self._detail_label.setText(
            f"<b>{icon} {pkg_name}</b><br>" + "<br>".join(note_lines)
        )
        self._detail_cmd_label.setText(self._install_command_for(pkg_name, env_type))

        # Directive buttons: Install only makes sense (and is only offered)
        # when the CURRENT env is actually compatible -- otherwise the only
        # sensible next step is creating a new, compatible one, matching
        # N9/N11's existing "don't offer a button that would just fail"
        # philosophy.
        self._detail_install_btn.setVisible(worst != "error")
        self._detail_create_env_btn.setVisible(worst == "error")

        learn_title = self._find_learn_topic(pkg_name)
        self._detail_learn_title = learn_title
        self._detail_learn_btn.setVisible(learn_title is not None)

        _, rule = _lookup(pkg_name)
        alt_pkg = rule.get("alternative") if rule else None
        self._detail_alt_pkg = alt_pkg
        if alt_pkg:
            self._detail_alt_btn.setText("🔄 " + tr("try_instead").format(alt_pkg=alt_pkg))
            self._detail_alt_btn.setVisible(True)
        else:
            self._detail_alt_btn.setVisible(False)

        self._detail_box.setVisible(True)

    def _on_detail_install(self):
        pkg_name = getattr(self, "_detail_pkg", None)
        if not pkg_name:
            return
        parent = self.parent()
        if parent is not None and hasattr(parent, "package_panel") and parent.package_panel:
            parent.package_panel._install_packages([pkg_name], hint_name="Conflict Manager")

    def _on_detail_create_env(self):
        parent = self.parent()
        if parent is not None and hasattr(parent, "_create_env"):
            parent._create_env()

    def _on_detail_open_learn(self):
        title = getattr(self, "_detail_learn_title", None)
        parent = self.parent()
        if not title or parent is None:
            return
        if hasattr(parent, "_switch_page"):
            parent._switch_page(3)
        if hasattr(parent, "learn_page") and parent.learn_page:
            parent.learn_page._jump_to_topic(title)

    def _on_detail_try_alternative(self):
        # Directive, not just informational: clicking this actually
        # installs the suggested alternative (same real pipeline as
        # the Install button), it doesn't just show text.
        alt_pkg = getattr(self, "_detail_alt_pkg", None)
        if not alt_pkg:
            return
        parent = self.parent()
        if parent is not None and hasattr(parent, "package_panel") and parent.package_panel:
            parent.package_panel._install_packages([alt_pkg], hint_name="Conflict Manager (alternative)")

    def _export_table(self, fmt):
        # Exports whatever is CURRENTLY in the table -- works the same
        # whether it's the all-rules browse view or a Scan Results view,
        # since both populate the same self._table with the same 5
        # columns (Package, Min Python, Max Python, Blocked Envs, Note).
        row_count = self._table.rowCount()
        if row_count == 0:
            QMessageBox.information(self, tr("export"), tr("nothing_to_export_the_table_is"))
            return
        headers = ["Package", "Min Python", "Max Python", "Blocked Envs", "Note"]
        rows = []
        for r in range(row_count):
            row = []
            for c in range(5):
                item = self._table.item(r, c)
                row.append(item.text() if item else "")
            rows.append(row)

        ext = "csv" if fmt == "csv" else "json"
        path, _ = QFileDialog.getSaveFileName(
            self, f"Export as {ext.upper()}", f"conflict_manager_export.{ext}",
            f"{ext.upper()} Files (*.{ext})"
        )
        if not path:
            return
        try:
            if fmt == "csv":
                with open(path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    writer.writerows(rows)
            else:
                data = [dict(zip(headers, row)) for row in rows]
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            QMessageBox.warning(self, tr("export_failed"), str(e))
            return
        QMessageBox.information(self, tr("export_complete"), tr("row_s_exported_to").format(row_count=row_count, path=path))

    # ── all-rules table ────────────────────────────────────────────────────

    def _populate_all_table(self):
        env_type = self._env_cb.currentText()
        py_ver   = self._current_py_ver()
        filt     = self._filter_edit.text().strip().lower()
        show_all = self._show_all_btn.isChecked()

        rows = []
        for pkg_key, rule in sorted(CONFLICT_RULES.items()):
            if filt and filt not in pkg_key:
                continue
            row_sev = "ok"
            if py_ver:
                max_py = rule.get("max_python")
                min_py = rule.get("min_python")
                if max_py and py_ver > tuple(int(x) for x in max_py.split(".")):
                    row_sev = rule.get("severity", "warning")
                if min_py and py_ver < tuple(int(x) for x in min_py.split(".")):
                    row_sev = rule.get("severity", "warning")
            if env_type in rule.get("blocked_envs", []):
                row_sev = rule.get("severity", "warning")
            if not show_all and row_sev == "ok":
                continue
            rows.append((pkg_key, rule, row_sev))

        self._table.setRowCount(len(rows))
        for r, (pkg_key, rule, sev) in enumerate(rows):
            icon = _SEVERITY_COLOR.get(sev, ("", ""))[1]
            self._table.setItem(r, 0, QTableWidgetItem(f"{icon} {pkg_key}"))
            self._table.setItem(r, 1, QTableWidgetItem(rule.get("min_python") or "—"))
            self._table.setItem(r, 2, QTableWidgetItem(rule.get("max_python") or "—"))
            blocked = ", ".join(rule.get("blocked_envs", [])) or "—"
            self._table.setItem(r, 3, QTableWidgetItem(blocked))
            self._table.setItem(r, 4, QTableWidgetItem(rule.get("note", "")))
            if sev in ("error", "warning"):
                bg = QColor(themed(_SEVERITY_COLOR[sev][0]))
                bg.setAlpha(50)
                for c in range(5):
                    item = self._table.item(r, c)
                    if item:
                        item.setBackground(bg)

        self._table.resizeRowsToContents()
