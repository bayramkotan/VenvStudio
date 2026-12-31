"""VenvStudio - Shared GUI Widgets
Small reusable widget/delegate classes used across multiple GUI modules
(moved from main_window.py).
"""
import os
from pathlib import Path

from PySide6.QtWidgets import QPushButton, QStyledItemDelegate, QTableWidget
from PySide6.QtCore import QItemSelectionModel, Qt


class PathElideMiddleDelegate(QStyledItemDelegate):
    """
    Renders a table cell's text with middle-elision (e.g. ``C:\\Users\\…\\pppp-py3.13``)
    instead of the default right-elision Qt applies to QTableWidgetItem.

    Used for the Path column of the environment table where Poetry / pipx
    paths are long and the meaningful part (env name) is at the end, while
    the drive letter / Linux root at the start is also useful for context.
    The full path is preserved in the item's tooltip and accessible via
    ``item.toolTip()`` / ``item.text()`` regardless of how it's drawn.
    """
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        # Replace the text with a middle-elided version so Qt's normal
        # painter draws bold/foreground/selection like every other column.
        text = option.text
        if not text:
            return
        # The home directory says nothing in a column this narrow. The item's
        # own text and its tooltip keep the full path.
        home = str(Path.home())
        if text.strip().startswith(home + os.sep):
            text = text.replace(home, "~", 1)
        # Reserve a small margin (matches the QSS ::item padding 8px 12px)
        # so the ellipsis doesn't kiss the cell border.
        avail = max(0, option.rect.width() - 24)
        if avail <= 0:
            return
        option.text = option.fontMetrics.elidedText(text, Qt.ElideMiddle, avail)
        option.textElideMode = Qt.ElideMiddle
        _keep_direction(option)


def _keep_direction(option) -> None:
    """Draw "328.5 MB" and "~/venv/x" as they are written when the window
    runs right to left. Reordered, they read "MB 328.5" and "venv/x/~"."""
    if option.direction == Qt.RightToLeft and option.text:
        option.text = f"\u2066{option.text}\u2069"


class DataDelegate(QStyledItemDelegate):
    """For cells that hold a value and not a sentence."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        text = index.data() or ""
        if not any("\u0590" <= ch <= "\u08ff" for ch in str(text)):
            _keep_direction(option)


class RowTable(QTableWidget):
    """A table read by rows: headings over the start of their column, and no
    lines between the columns. Every table in VenvStudio is one."""

    def __init__(self, *args):
        super().__init__(*args)
        self.setShowGrid(False)
        self.setItemDelegate(DataDelegate(self))
        header = self.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignLeading | Qt.AlignVCenter)
        header.setHighlightSections(False)
        self.verticalHeader().setDefaultSectionSize(34)

    def selectRow(self, row: int) -> None:
        """Qt's own looks for the column at the far edge. Right to left that
        is one pixel outside the table, and no row was ever selected."""
        column = next((c for c in range(self.columnCount())
                       if not self.isColumnHidden(c)), 0)
        self.selectionModel().setCurrentIndex(
            self.model().index(row, column),
            QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)


class EnvTable(RowTable):
    """The environments. In a narrow window the date goes before the path
    does: "~/…" in eight columns' company told nobody where anything was."""

    PATH, CREATED, PATH_NEEDS = 2, 6, 150

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_columns()

    def fit_columns(self):
        header = self.horizontalHeader()
        rest = sum(max(self.sizeHintForColumn(c), header.sectionSizeHint(c))
                   for c in range(self.columnCount()) if c != self.PATH)
        self.setColumnHidden(self.CREATED, self.viewport().width() - rest < self.PATH_NEEDS)


class SidebarButton(QPushButton):
    """Custom sidebar navigation button."""

    def __init__(self, text, icon_text="", parent=None):
        display = f"  {icon_text}  {text}" if icon_text else f"  {text}"
        super().__init__(display, parent)
        self.setCheckable(True)
        self.setFixedHeight(36)
        self.setCursor(Qt.PointingHandCursor)




