"""VenvStudio — Tools → Shortcuts: see them, change them, put them back.

B39, second half. The table is src/gui/shortcuts.py; this is the window on
it. Reading comes first in the layout because that is the common need --
"what was the key for the Conflict Manager" -- and the edit column is in
the same row rather than behind a mode switch, since the whole dialog is
nine rows long.

Refuses to save a clash. Qt would accept one: two actions with the same
sequence means whichever has focus wins, so the shortcut appears to work
and then does not, which is harder to understand than a refusal.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QKeySequenceEdit,
    QMessageBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

from src.utils.i18n import tr
from src.gui import shortcuts as sc


class ShortcutsDialog(QDialog):

    def __init__(self, parent=None, config=None):
        super().__init__(parent)
        self.setWindowTitle(tr("sc.title"))
        self._config = config
        self._editors = {}

        outer = QVBoxLayout(self)

        hint = QLabel(tr("sc.explain"))
        hint.setWordWrap(True)
        outer.addWidget(hint)

        rows = sc.rows(config)
        from src.gui.widgets import RowTable
        self.table = RowTable(len(rows), 3, self)
        self.table.setHorizontalHeaderLabels(
            [tr("sc.where"), tr("sc.action"), tr("sc.keys")])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)

        for index, (action_id, where, label, keys, _is_default) in enumerate(rows):
            _w = QTableWidgetItem(where)
            _w.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.table.setItem(index, 0, _w)
            self.table.setItem(index, 1, QTableWidgetItem(label))
            editor = QKeySequenceEdit(QKeySequence(keys), self)
            self._editors[action_id] = editor
            self.table.setCellWidget(index, 2, editor)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.resizeColumnsToContents()
        try:
            from src.utils.platform_utils import fit_table_columns as _fit
            _fit(self.table, columns=[0, 2])
        except Exception:
            pass
        outer.addWidget(self.table)

        buttons = QHBoxLayout()
        _reset = QPushButton("↺️ " + tr("sc.restore_defaults"))
        _reset.setObjectName("secondary")
        _reset.clicked.connect(self._restore)
        buttons.addWidget(_reset)
        buttons.addStretch()
        _cancel = QPushButton(tr("cancel"))
        _cancel.setObjectName("secondary")
        _cancel.clicked.connect(self.reject)
        buttons.addWidget(_cancel)
        _save = QPushButton(tr("save"))
        _save.setObjectName("primary")
        _save.clicked.connect(self._save)
        buttons.addWidget(_save)
        outer.addLayout(buttons)

        self.resize(560, 420)

    # ── actions ────────────────────────────────────────────────────────────

    def _current(self) -> dict:
        return {_id: _ed.keySequence().toString()
                for _id, _ed in self._editors.items()}

    def _restore(self):
        for row in sc.DEFAULTS:
            editor = self._editors.get(row["id"])
            if editor is not None:
                editor.setKeySequence(QKeySequence(row["keys"]))

    def _save(self):
        assignments = self._current()
        _clash = sc.clashes(assignments)
        if _clash:
            _names = {_r[0]: _r[2] for _r in sc.rows(self._config)}
            _lines = ["• %s — %s" % (_keys, ", ".join(
                _names.get(_i, _i) for _i in _ids)) for _keys, _ids in _clash]
            QMessageBox.warning(self, tr("sc.title"),
                                tr("sc.clash_body").format(
                                    details="\n".join(_lines)))
            return
        if not sc.save(self._config, assignments):
            QMessageBox.warning(self, tr("sc.title"), tr("sc.save_failed"))
            return
        # Applied to the live window as well as stored, so the dialog does
        # not quietly require a restart to mean anything.
        _applied = 0
        _owner = self.parent()
        _actions = getattr(_owner, "_shortcut_actions", None) or {}
        for _id, _action in _actions.items():
            try:
                sc.apply_to(_action, _id, self._config)
                _applied += 1
            except Exception:
                pass
        QMessageBox.information(self, tr("sc.title"),
                                tr("sc.saved").format(n=_applied))
        self.accept()
