"""VenvStudio — table cells that sort by what they MEAN, not by their text.

B46, the last item on the Projects page list: "Tablo siralanabilirligi
(sutun basligina tiklama)".

Turning sorting on is one line. Turning it on correctly is this file,
because every interesting column in that table holds a formatted string:

    Python      3.9 sorts after 3.10 as text, and 3.10 is the newer one
    Env Size    "9.8 MB" sorts after "305.0 MB", and is 30 times smaller
    Installed   "9" sorts after "112"
    anything    an em dash for "not known" belongs at one end, not
                wherever the dash happens to fall in the alphabet

A QTableWidgetItem compares with `<` on its display text unless it is told
otherwise, so each of those columns would sort wrongly in a way that looks
plausible -- the worst kind, since nothing tells the user the order is
nonsense. SortKeyItem carries the number the text was made from and
compares that.

The key functions themselves are in src/utils/sort_keys.py, with no Qt
import: a subclass of a Qt class cannot be imported at all where PySide6 is
missing, and the question of whether 3.10 is newer than 3.9 has nothing to
do with Qt.
"""

from PySide6.QtWidgets import QTableWidgetItem

from src.utils.sort_keys import (MISSING, compare_keys, number_key,
                                 version_key)

__all__ = ["MISSING", "SortKeyItem", "make_sortable", "number_item",
           "number_key", "size_item", "version_item", "version_key"]


class SortKeyItem(QTableWidgetItem):
    """A cell that shows `text` and sorts by `key`."""

    def __init__(self, text: str, key=MISSING):
        super().__init__(text)
        self.sort_key = key

    def __lt__(self, other):
        return compare_keys(
            getattr(self, "sort_key", MISSING),
            getattr(other, "sort_key", MISSING),
            self.text(), other.text())


def size_item(text: str, raw_bytes) -> SortKeyItem:
    """A size cell: shows the formatted string, sorts on the byte count."""
    return SortKeyItem(text, raw_bytes if raw_bytes else MISSING)


def version_item(text: str) -> SortKeyItem:
    return SortKeyItem(text, version_key(text))


def number_item(text: str) -> SortKeyItem:
    return SortKeyItem(text, number_key(text))


def make_sortable(table, default_column: int = -1, descending: bool = False):
    """Let the header sort the table, and show which column is sorting it.

    The indicator matters: a table that silently re-sorted on a click, with
    nothing in the header to say so, reads as the rows having moved on
    their own.
    """
    try:
        table.setSortingEnabled(True)
        header = table.horizontalHeader()
        header.setSortIndicatorShown(True)
        if default_column >= 0:
            from PySide6.QtCore import Qt
            table.sortItems(default_column,
                            Qt.DescendingOrder if descending
                            else Qt.AscendingOrder)
    except Exception:
        pass
