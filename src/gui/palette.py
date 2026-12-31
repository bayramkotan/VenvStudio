"""Go to anything: one box over everything VenvStudio can show or do (F64).

Ctrl+P. Environments, pages, settings, menu commands, themes and Learn topics
are in one list, and typing narrows it. Nothing here has a list of its own:
each entry is read from the place that already owns it when the box opens, so
a new menu command or Learn topic is found without anyone adding it here.
"""
from __future__ import annotations

import unicodedata

from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog, QLineEdit, QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate,
    QVBoxLayout,
)

from src.utils.i18n import tr

SHOWN = 60


def fold(text: str) -> str:
    """Lower case and without marks: "Çakışma" is found by "cakisma"."""
    text = unicodedata.normalize("NFKD", text.replace("ı", "i").replace("İ", "i"))
    return "".join(c for c in text.casefold() if not unicodedata.combining(c))


def score(query: str, text: str):
    """How well `text` answers `query`; lower is better, None is not at all.

    Every word has to be in it. The start of the text beats the start of a
    word, which beats the middle of one.
    """
    text = fold(text)
    total = 0
    for word in fold(query).split():
        at = text.find(word)
        if at < 0:
            return None
        if at == 0:
            continue
        starts = [i for i in range(1, len(text)) if not text[i - 1].isalnum()
                  and text.startswith(word, i)]
        total += 1 if starts else 3
    return total


def rank(query: str, entries: list) -> list:
    """The entries that match, best first; all of them for an empty query."""
    if not query.strip():
        return list(entries)
    found = []
    for place, entry in enumerate(entries):
        points = score(query, entry[0])
        if points is not None:
            found.append((points, place, entry))
    return [entry for _points, _place, entry in sorted(found, key=lambda f: f[:2])]


class _Row(QStyledItemDelegate):
    """The name on the left and what kind of thing it is on the right."""

    def __init__(self, colours, parent=None):
        super().__init__(parent)
        self._c = colours

    def sizeHint(self, option, index):
        return QSize(100, 36)

    def paint(self, painter, option, index):
        painter.save()
        box = option.rect.adjusted(6, 1, -6, -1)
        if option.state & QStyle.State_Selected:
            painter.setPen(Qt.NoPen)
            tint = QColor(self._c["accent"])
            tint.setAlpha(40)
            painter.setBrush(tint)
            painter.drawRoundedRect(box, 6, 6)
        kind = index.data(Qt.UserRole + 1) or ""
        side = option.fontMetrics.horizontalAdvance(kind) + 24
        rtl = option.direction == Qt.RightToLeft
        name, hint = (QRect(box.left() + (side if rtl else 12), box.top(),
                            box.width() - side - 12, box.height()),
                      QRect(box.left() + 12 if rtl else box.right() - side, box.top(),
                            side - 12, box.height()))
        start = Qt.AlignRight if rtl else Qt.AlignLeft
        end = Qt.AlignLeft if rtl else Qt.AlignRight
        painter.setPen(QColor(self._c["fg"]))
        painter.drawText(name, start | Qt.AlignVCenter | Qt.TextSingleLine,
                         option.fontMetrics.elidedText(index.data(), Qt.ElideRight, name.width()))
        painter.setPen(QColor(self._c["fg_muted"]))
        painter.drawText(hint, end | Qt.AlignVCenter | Qt.TextSingleLine, kind)
        painter.restore()


class Palette(QDialog):
    """`entries` are (name, kind, what to do). `search` gets the text typed
    when the last row is chosen, the one that looks in the package catalog."""

    def __init__(self, entries, colours, search=None, parent=None):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self._entries = entries
        self._search = search
        self._chosen = None
        c = colours
        self.setObjectName("palette")
        self.setWindowTitle(tr("pal.title"))
        self.setStyleSheet(
            f"QDialog#palette {{ background-color: {c['card']}; border: 1px solid {c['scrollbar_hover']}; }}"
            f"QLineEdit {{ border: none; border-bottom: 1px solid {c['border']}; border-radius: 0;"
            f" background-color: {c['card']}; font-size: 16px; padding: 10px 14px; }}"
            f"QListWidget {{ border: none; background-color: {c['card']}; }}")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 6)
        layout.setSpacing(5)
        self.box = QLineEdit()
        self.box.setPlaceholderText(tr("pal.placeholder"))
        self.box.setAccessibleName(tr("pal.title"))
        self.box.textChanged.connect(self._fill)
        self.box.returnPressed.connect(self._go)
        self.box.installEventFilter(self)
        layout.addWidget(self.box)
        self.list = QListWidget()
        self.list.setItemDelegate(_Row(c, self.list))
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.itemClicked.connect(lambda _item: self._go())
        layout.addWidget(self.list)
        self._fill("")

    def _fill(self, text):
        self.list.clear()
        found = rank(text, self._entries)[:SHOWN]
        if self._search and text.strip():
            asked = text.strip()
            found.append((tr("pal.packages").format(text=asked), tr("packages"),
                          lambda: self._search(asked)))
        for name, kind, action in found:
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, action)
            item.setData(Qt.UserRole + 1, kind)
            self.list.addItem(item)
        self.list.setCurrentRow(0)

    def eventFilter(self, watched, event):
        if watched is self.box and event.type() == QEvent.KeyPress:
            step = {Qt.Key_Down: 1, Qt.Key_Up: -1, Qt.Key_PageDown: 8,
                    Qt.Key_PageUp: -8}.get(event.key())
            if step and self.list.count():
                row = self.list.currentRow() + step
                last = self.list.count() - 1
                if abs(step) == 1:
                    row %= last + 1
                self.list.setCurrentRow(max(0, min(last, row)))
                return True
        return super().eventFilter(watched, event)

    def _go(self):
        item = self.list.currentItem()
        if item is not None:
            self._chosen = item.data(Qt.UserRole)
            self.accept()

    def chosen(self):
        """The action of the chosen row, or None."""
        return self._chosen

    def show_over(self, window):
        width = min(640, window.width() - 40)
        self.resize(width, min(440, window.height() - 120))
        corner = window.mapToGlobal(window.rect().topLeft())
        self.move(corner.x() + (window.width() - width) // 2, corner.y() + 72)
        self.box.setFocus()


class PaletteMixin:
    """What MainWindow puts in the list."""

    def _palette_entries(self) -> list:
        entries = []
        for name, path in getattr(self, "_last_env_list", None) or []:
            entries.append((name, tr("environments"),
                            lambda n=name: self._palette_open_env(n)))
        for button, index in ((self.btn_packages, 0), (self.btn_envs, 1),
                              (self.btn_projects, 4), (self.btn_settings, 2),
                              (self.btn_learn, 3)):
            entries.append((button.text().split("  ")[-1].strip(), tr("view"),
                            lambda i=index: self._switch_page(i)))
        entries += self._palette_menu(self.menuBar().actions())
        if self.settings_page is not None:
            for title, widget in self.settings_page.sections():
                entries.append((title, tr("settings"),
                                lambda w=widget: self._palette_open_setting(w)))
        from src.gui.styles import THEME_OPTIONS, theme_label
        for theme, _label in THEME_OPTIONS:
            entries.append((_bare(theme_label(theme)), tr("theme").rstrip(" :："),
                            lambda t=theme: self._set_theme(t)))
        from src.gui.learn_page import _categories
        for category in _categories():
            for topic in category.get("topics", []):
                entries.append((topic["title"], tr("nav_learn"),
                                lambda t=topic["title"]: self._open_bookmark(t)))
        return entries

    def _palette_menu(self, actions) -> list:
        out = []
        for action in actions:
            if action.menu() is not None:
                out += self._palette_menu(action.menu().actions())
            elif action.text() and action.isEnabled() and action is not getattr(self, "_palette_action", None):
                out.append((_bare(action.text().replace("&", "")), tr("pal.action"), action.trigger))
        return out

    def _palette_open_env(self, name):
        self._switch_page(1)
        self._pick_env_in_table(name)
        self._open_package_manager()

    def _palette_open_setting(self, widget):
        self._switch_page(2)
        self.settings_page.show_section(widget)

    def _palette_search(self, text):
        self._switch_page(0)
        panel = self.package_panel
        if panel is not None:
            panel.show_catalog(text)

    def _show_palette(self):
        dialog = Palette(self._palette_entries(), self._c(), self._palette_search, self)
        dialog.show_over(self)
        if dialog.exec() and dialog.chosen():
            dialog.chosen()()


def _bare(label: str) -> str:
    """A label without the icon in front of it."""
    label = label.strip()
    while label and not label[0].isalnum() and label[0] not in "(«“\"'":
        label = label[1:].lstrip()
    return label
