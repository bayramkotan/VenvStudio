"""What the environments weigh, as one bar (F62).

A virtual environment is a folder of copies, and the copies add up: the
question behind most deletions is "which of these is the big one". The bar is
all of them side by side, each as wide as its share of the disk and in the
colour of the tool that made it. It is the coloured bar of VenvStudio's icon.
"""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from src.gui.styles import active_theme, get_colors, is_light
from src.gui.widgets import DataDelegate

# One colour per tool: (on a dark page, on a light page).
ENV_COLOURS = {
    "venv":   ("#89b4fa", "#2f6fdb"),
    "uv":     ("#f0c987", "#a06a00"),
    "poetry": ("#cba6f7", "#7c3fc4"),
    "conda":  ("#a6e3a1", "#2c8a3e"),
    "pixi":   ("#94e2d5", "#157a72"),
    "pdm":    ("#f5a3c7", "#b5307a"),
    "hatch":  ("#fab387", "#c2500f"),
    "pipx":   ("#89dceb", "#0b7490"),
}


def env_colour(env_type: str) -> str:
    """The colour of an environment type in the active theme."""
    pair = ENV_COLOURS.get(env_type or "venv", ENV_COLOURS["venv"])
    return pair[1 if is_light(get_colors(active_theme())) else 0]


_UNITS = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}


def size_bytes(text) -> float:
    """"328.5 MB" -> 344457216.0, and 0 for anything that is not a size."""
    try:
        number, unit = str(text).split()
        return float(number) * _UNITS[unit]
    except (ValueError, KeyError):
        return 0.0


def size_text(size: float) -> str:
    for unit in _UNITS:
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return ""


def shares(sizes: list, width: float, gap: float = 2, least: float = 5) -> list:
    """The width of each piece of a bar `width` wide.

    In proportion, except that nothing gets thinner than `least`: a 2 MB
    environment beside a 6 GB one is still there to be pointed at. The wide
    pieces make the room for it.
    """
    room = width - gap * (len(sizes) - 1)
    if not sizes or room <= 0:
        return []
    if room <= least * len(sizes):
        return [room / len(sizes)] * len(sizes)
    small = set()
    while True:
        rest = sum(s for i, s in enumerate(sizes) if i not in small)
        free = room - least * len(small)
        more = {i for i, s in enumerate(sizes)
                if i not in small and (rest <= 0 or s / rest * free < least)}
        if not more:
            break
        small |= more
        if len(small) == len(sizes):
            return [room / len(sizes)] * len(sizes)
    return [least if i in small else s / rest * free for i, s in enumerate(sizes)]


class DiskRibbon(QWidget):
    """Click a piece to select its environment."""

    picked = Signal(str)
    HEIGHT = 12

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []        # (name, bytes, type), largest first
        self._selected = ""
        self._hover = -1
        self.setMouseTracking(True)
        self.setFixedHeight(self.HEIGHT + 6)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setVisible(False)

    def sizeHint(self):
        return QSize(200, self.HEIGHT + 6)

    def set_envs(self, envs) -> None:
        items = [(e.name, size_bytes(e.size), getattr(e, "env_type", "venv")) for e in envs]
        self._items = sorted((i for i in items if i[1] > 0), key=lambda i: (-i[1], i[0]))
        self._hover = -1
        # One environment is a full bar, which says nothing.
        self.setVisible(len(self._items) > 1)
        self.setAccessibleDescription(", ".join(
            f"{name} {size_text(size)}" for name, size, _ in self._items))
        self.update()

    def set_selected(self, name: str) -> None:
        if name != self._selected:
            self._selected = name or ""
            self.update()

    def pieces(self) -> list:
        """(rect, name, bytes, type) for each piece, in reading order."""
        out, x = [], 0.0
        for item, width in zip(self._items, shares([i[1] for i in self._items], self.width())):
            left = (self.width() - x - width
                    if self.layoutDirection() == Qt.RightToLeft else x)
            out.append((QRectF(left, 3, width, self.HEIGHT), *item))
            x += width + 2
        return out

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        outline = QPainterPath()
        outline.addRoundedRect(QRectF(0, 3, self.width(), self.HEIGHT), 5, 5)
        known = any(i[0] == self._selected for i in self._items)
        for index, (rect, name, _size, kind) in enumerate(self.pieces()):
            colour = QColor(env_colour(kind))
            if index == self._hover:
                pass
            elif known and name != self._selected:
                colour.setAlphaF(0.42)
            piece = QPainterPath()
            piece.addRect(rect)
            painter.fillPath(piece.intersected(outline), colour)

    def _at(self, x: float) -> int:
        for index, (rect, *_rest) in enumerate(self.pieces()):
            if rect.left() - 1 <= x <= rect.right() + 1:
                return index
        return -1

    def mouseMoveEvent(self, event):
        index = self._at(event.position().x())
        if index != self._hover:
            self._hover = index
            self.setCursor(Qt.PointingHandCursor if index >= 0 else Qt.ArrowCursor)
            self.update()
        if index >= 0:
            name, size, kind = self._items[index]
            whole = sum(i[1] for i in self._items) or 1
            QToolTip.showText(event.globalPosition().toPoint(),
                              f"{name}  ({kind})\n{size_text(size)}, {size / whole:.0%}", self)

    def leaveEvent(self, event):
        self._hover = -1
        self.update()

    def mousePressEvent(self, event):
        index = self._at(event.position().x())
        if event.button() == Qt.LeftButton and index >= 0:
            self.picked.emit(self._items[index][0])


class SizeBarDelegate(DataDelegate):
    """The Size column: the number, and under it the same share as a line."""

    TYPE_COLUMN = 1

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        model = index.model()
        sizes = [size_bytes((model.index(r, index.column()).data() or "").strip())
                 for r in range(model.rowCount())]
        most = max(sizes, default=0)
        if most <= 0 or len(sizes) < 2 or not sizes[index.row()]:
            return
        kind = model.index(index.row(), self.TYPE_COLUMN).data(Qt.UserRole)
        room = option.rect.width() - 38
        width = max(3.0, room * sizes[index.row()] / most)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(env_colour(kind)))
        left = (option.rect.right() - 20 - width if option.direction == Qt.RightToLeft
                else option.rect.left() + 20)
        painter.drawRoundedRect(QRectF(left, option.rect.bottom() - 9,
                                       width, 3), 1.5, 1.5)
        painter.restore()
