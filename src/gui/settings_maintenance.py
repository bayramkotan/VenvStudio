"""VenvStudio — Settings → Maintenance: the toolchain's disk usage.

B48. The table answers one question the user cannot answer any other way:
where did the gigabytes go, and which of them are safe to delete.

The sizes are walked on a worker thread. `os.walk` over a pip cache with
40,000 files freezes the window for seconds if it runs on the GUI thread,
and this page is inside Settings, which the user opens to change a theme --
it must not stall on the way in. Same lesson, same shape as the Projects
page's size worker (B46) and the env size worker before it.

Nothing here decides what may be deleted: src/core/tool_caches.py does,
and it marks the user's installed applications and environments as data.
This file only refuses to draw a button for them.
"""

from PySide6.QtWidgets import (
    QGroupBox, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox,
)
from PySide6.QtCore import Qt, QThread, Signal

from src.gui.flow_layout import FlowLayout
from src.utils.i18n import tr


class _CacheSizeWorker(QThread):
    """Measures one row at a time and reports as it goes.

    Row by row rather than all at once so that the first number appears
    immediately: a single signal at the end looks identical to a hang.
    """

    found = Signal(list)               # the directories, before their sizes
    measured = Signal(int, int)        # row index, bytes
    done = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._entries = []
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            from src.core.tool_caches import dir_size, find_caches
            # On this thread too: it asks pip and uv where their caches are.
            self._entries = find_caches()
            if self._stop:
                return
            self.found.emit(self._entries)
        except Exception:
            self.done.emit()
            return
        for index, entry in enumerate(self._entries):
            if self._stop:
                break
            try:
                self.measured.emit(index, dir_size(entry["path"], 3.0))
            except Exception:
                pass
        self.done.emit()


class MaintenanceMixin:
    """Settings → Maintenance. Mixed into SettingsPage like its siblings."""

    def _setup_maintenance_section(self, layout):
        group = QGroupBox("🧹 " + tr("mnt.title"))
        box = QVBoxLayout()

        note = QLabel(tr("mnt.explain"))
        note.setWordWrap(True)
        box.addWidget(note)

        from src.gui.widgets import RowTable
        self.cache_table = RowTable(0, 5)
        self.cache_table.setHorizontalHeaderLabels([
            tr("tool"), tr("mnt.what"), tr("mnt.size"),
            tr("mnt.cleaned_by"), tr("location_2"),
        ])
        self.cache_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.cache_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.cache_table.verticalHeader().setVisible(False)
        _h = self.cache_table.horizontalHeader()
        _h.setSectionResizeMode(4, QHeaderView.Stretch)
        self.cache_table.setMaximumHeight(260)
        box.addWidget(self.cache_table)

        row = FlowLayout()
        self._cache_scan_btn = QPushButton("🔄 " + tr("mnt.measure"))
        self._cache_scan_btn.setObjectName("secondary")
        self._cache_scan_btn.clicked.connect(self._refresh_caches)
        row.addWidget(self._cache_scan_btn)

        self._cache_clean_btn = QPushButton("🧹 " + tr("mnt.clean_selected"))
        self._cache_clean_btn.setObjectName("secondary")
        self._cache_clean_btn.clicked.connect(self._clean_selected_cache)
        self._cache_clean_btn.setEnabled(False)
        row.addWidget(self._cache_clean_btn)

        self._cache_clean_all_btn = QPushButton("🧹 " + tr("mnt.clean_all"))
        self._cache_clean_all_btn.setObjectName("danger")
        self._cache_clean_all_btn.clicked.connect(self._clean_all_caches)
        self._cache_clean_all_btn.setEnabled(False)
        row.addWidget(self._cache_clean_all_btn)

        self._cache_total = QLabel("")
        row.addWidget(self._cache_total)
        box.addLayout(row)

        group.setLayout(box)
        layout.addWidget(group)

        self._cache_rows = []
        self._cache_worker = None
        self.cache_table.itemSelectionChanged.connect(self._cache_selection)

        # Measured on first view rather than on startup: finding the
        # directories asks uv and pip where their caches are, and two
        # subprocesses on the launch path is exactly what B29 removed.
        try:
            self._refresh_caches()
        except Exception:
            pass

    # ── the table ──────────────────────────────────────────────────────────

    def _refresh_caches(self):
        if self._cache_worker is not None:
            try:
                self._cache_worker.stop()
                self._cache_worker.wait(1500)
            except Exception:
                pass
            self._cache_worker = None

        self._cache_rows = []
        self.cache_table.setRowCount(0)
        self._cache_total.setText("")
        self._cache_clean_btn.setEnabled(False)
        self._cache_clean_all_btn.setEnabled(False)

        self._cache_worker = _CacheSizeWorker(self)
        self._cache_worker.found.connect(self._cache_found)
        self._cache_worker.measured.connect(self._cache_measured)
        self._cache_worker.done.connect(self._cache_done)
        self._cache_worker.start()

    def _cache_found(self, rows: list):
        from src.core.tool_caches import clean_plan, human, DATA
        self._cache_rows = list(rows)
        self.cache_table.setRowCount(len(self._cache_rows))
        for index, entry in enumerate(self._cache_rows):
            kind, detail = clean_plan(entry)
            _what = (tr("mnt.kind_data") if entry["kind"] == DATA
                     else tr("mnt.kind_cache"))
            if entry.get("label") and entry["label"] not in ("cache", "data"):
                _what += " — " + entry["label"]
            _by = {
                "command": detail,
                "delete": tr("mnt.by_venvstudio"),
                "none": tr("mnt.by_nothing"),
            }.get(kind, "")
            for col, text in enumerate(
                    (entry["tool"], _what, human(None), _by, str(entry["path"]))):
                item = QTableWidgetItem(text)
                if col == 2:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.cache_table.setItem(index, col, item)

    def _cache_measured(self, index: int, size: int):
        from src.core.tool_caches import human
        if 0 <= index < len(self._cache_rows):
            self._cache_rows[index]["size"] = size
            item = self.cache_table.item(index, 2)
            if item:
                item.setText(human(size))

    def _cache_done(self):
        from src.core.tool_caches import human, CACHE
        _reclaimable = sum(e.get("size") or 0 for e in self._cache_rows
                           if e["kind"] == CACHE)
        _all = sum(e.get("size") or 0 for e in self._cache_rows)
        self._cache_total.setText(tr("mnt.total").format(
            total=human(_all), reclaimable=human(_reclaimable)))
        self._cache_clean_all_btn.setEnabled(_reclaimable > 0)
        self._cache_selection()
        try:
            from src.utils.platform_utils import fit_table_columns as _fit
            _fit(self.cache_table, columns=[0, 1, 2, 3])
        except Exception:
            pass

    def _cache_selection(self):
        from src.core.tool_caches import CACHE
        self._cache_clean_btn.setEnabled(
            any(e["kind"] == CACHE for e in self._selected_cache_rows()))

    def _selected_cache_rows(self):
        rows = sorted({i.row() for i in self.cache_table.selectedIndexes()})
        return [self._cache_rows[r] for r in rows
                if 0 <= r < len(self._cache_rows)]

    # ── cleaning ───────────────────────────────────────────────────────────

    def _clean_selected_cache(self):
        from src.core.tool_caches import CACHE
        self._clean_cache_rows([e for e in self._selected_cache_rows()
                                if e["kind"] == CACHE])

    def _clean_all_caches(self):
        from src.core.tool_caches import CACHE
        self._clean_cache_rows([e for e in self._cache_rows
                                if e["kind"] == CACHE])

    def _clean_cache_rows(self, entries):
        from src.core.tool_caches import clean, clean_plan, human
        from src.gui.off_ui import off_ui

        if not entries:
            return
        _freed = sum(e.get("size") or 0 for e in entries)
        _lines = ["• %s — %s (%s)" % (e["tool"], e["path"], human(e.get("size")))
                  for e in entries]
        if QMessageBox.warning(
                self, tr("mnt.confirm_title"),
                tr("mnt.confirm_body").format(
                    n=len(entries), size=human(_freed),
                    details="\n".join(_lines)),
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return

        _ok, _failed = 0, []
        for entry in entries:
            _done, _msg = off_ui(clean, entry)
            if _done:
                _ok += 1
                try:
                    from src.utils.logger import get_logger
                    get_logger("venvstudio.install").info(
                        "🧹 [Cache] cleaned %s via %s -- %s"
                        % (entry["path"], clean_plan(entry)[0], _msg))
                except Exception:
                    pass
            else:
                _failed.append("%s: %s" % (entry["tool"], _msg))

        if _failed:
            QMessageBox.warning(self, tr("mnt.title"),
                                tr("mnt.partly_failed").format(
                                    ok=_ok, failed="\n".join(_failed)))
        else:
            QMessageBox.information(self, tr("mnt.title"),
                                    tr("mnt.cleaned").format(
                                        n=_ok, size=human(_freed)))
        self._refresh_caches()
