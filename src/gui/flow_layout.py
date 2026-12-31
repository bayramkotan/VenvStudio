"""Layouts that follow the width they are given (B262).

A QHBoxLayout never wraps, so a row of seven buttons sets the minimum width
of the page around it. In Settings one such row needed 1,211 pixels, and with
a window narrower than that EVERY section was cut off on the right -- the
language box, the theme button and the reset buttons included. Longer
languages than English moved the limit further out.
"""

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QGridLayout, QLayout, QSizePolicy, QWidget


class FlowLayout(QLayout):
    """Left to right, and onto the next line when the row is full.

    Mirrors itself in right-to-left languages, as the built-in layouts do.
    """

    def __init__(self, parent=None, spacing: int = 8):
        super().__init__(parent)
        self._items = []
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(spacing)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._arrange(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._arrange(rect, apply=True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        left, top, right, bottom = self.getContentsMargins()
        return size + QSize(left + right, top + bottom)

    def _arrange(self, rect, apply):
        left, top, right, bottom = self.getContentsMargins()
        area = rect.adjusted(left, top, -right, -bottom)
        parent = self.parentWidget()
        mirrored = (parent is not None
                    and parent.layoutDirection() == Qt.RightToLeft)
        x, y, line = area.x(), area.y(), 0
        for item in self._items:
            if item.widget() is not None and item.widget().isHidden():
                continue
            hint = item.sizeHint()
            if x > area.x() and x + hint.width() > area.right() + 1:
                x, y, line = area.x(), y + line + self.spacing(), 0
            if apply:
                at = x if not mirrored else (
                    area.x() + area.right() + 1 - x - hint.width())
                item.setGeometry(QRect(QPoint(at, y), hint))
            x += hint.width() + self.spacing()
            line = max(line, hint.height())
        return y + line - rect.y() + bottom


class CardGrid(QWidget):
    """Equal cards, as many to a row as fit.

    The launcher had three columns whatever the width. Equal stretch factors
    share out SPARE width only, so in a narrow window the column holding the
    longest button stayed wider and the page scrolled sideways.
    """

    def __init__(self, max_columns: int = 4, spacing: int = 16, parent=None):
        super().__init__(parent)
        self._cards = []
        self._columns = 0
        self._max = max_columns
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(spacing)
        self._grid.setAlignment(Qt.AlignTop)
        self._grid.setSizeConstraint(QLayout.SetNoConstraint)
        # The width comes from the page, never from the cards: otherwise
        # three columns would ask for the room that keeps them at three.
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

    def set_cards(self, cards):
        """Show exactly these cards, in this order."""
        keep = set(map(id, cards))
        for card in self._cards:
            self._grid.removeWidget(card)
            if id(card) not in keep:
                card.setVisible(False)
        self._cards = list(cards)
        self._columns = 0
        self._reflow()
        for card in self._cards:
            card.setVisible(True)

    def cards(self) -> list:
        return list(self._cards)

    def columns(self) -> int:
        return self._columns

    def _widest(self) -> int:
        return max((max(c.minimumSizeHint().width(), c.minimumWidth())
                    for c in self._cards), default=0)

    def minimumSizeHint(self):
        """One card wide, whatever is laid out now."""
        return QSize(self._widest(), self._grid.minimumSize().height())

    def _fit(self) -> int:
        need = self._widest()
        gap = self._grid.spacing()
        room = (self.width() + gap) // (need + gap) if need else self._max
        return max(1, min(self._max, room))

    def _reflow(self):
        columns = self._fit()
        if columns == self._columns:
            return
        self._columns = columns
        for card in self._cards:
            self._grid.removeWidget(card)
        for i, card in enumerate(self._cards):
            self._grid.addWidget(card, i // columns, i % columns)
        for col in range(self._max):
            self._grid.setColumnStretch(col, 1 if col < columns else 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reflow()
