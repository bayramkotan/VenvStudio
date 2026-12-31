"""The About dialog.

B278. It used to be `QMessageBox.about` handed one enormous HTML string
that lived in the translation table -- tagline, blurb, five labelled
rows and four links, all inside a single key, in all eleven languages.
Two things were wrong with that.

The addresses were in there. Eleven copies of each URL, sitting inside
text a translator is expected to edit. That is B273 wearing a different
hat: an identifier inside translated prose. They live in
src/utils/links.py now and the translations carry words.

And the layout was whatever QMessageBox felt like doing with the markup,
which is how the dialog ended up with an empty rectangle beside the icon
where nothing had been asked to go. The marks go there now, and they are
buttons rather than decoration: the VenvStudio mark opens venvstudio.com
and the Kotan Tech mark opens kotan.tech.
"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QToolButton, QVBoxLayout,
)

from src.utils import links
from src.utils.constants import APP_NAME, APP_VERSION
from src.utils.i18n import tr
from src.utils.platform_utils import get_platform, open_url


class _BrandButton(QToolButton):
    """One clickable mark.

    A QToolButton rather than a QLabel with rich text: a label with an
    <a href> in it cannot be reached by keyboard and does not say it is
    clickable, and this is the one thing in the dialog Bayram asked to be
    clickable.
    """

    def __init__(self, icon_path, label, url, size, parent=None):
        super().__init__(parent)
        self._url = url
        self.setIcon(QIcon(QPixmap(icon_path)))
        self.setIconSize(QSize(size, size))
        self.setAutoRaise(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("%s  --  %s" % (label, url))
        self.setAccessibleName(label)
        self.setFocusPolicy(Qt.StrongFocus)
        self.clicked.connect(self._open)

    def _open(self):
        open_url(self._url)


class QWidgetRow(QFrame):
    """A frame with a flat horizontal layout and no margins."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)


def brand_pixmap(name, size, ratio=1.0):
    """One mark as a picture `size` high on a screen of this ratio, or None."""
    path = links.brand_icon(name, round(size * ratio))
    picture = QPixmap(str(path)) if path else QPixmap()
    if picture.isNull():
        return None
    picture = picture.scaledToHeight(round(size * ratio), Qt.SmoothTransformation)
    picture.setDevicePixelRatio(ratio)
    return picture


def brand_row(size=48, spacing=10, parent=None):
    """The marks as a widget, for the dialog and for the sidebar.

    Returns None when neither mark is installed, so a caller can leave
    the space empty rather than adding a row of nothing. A pip install
    that somehow shipped without the brand assets should lose the
    pictures and nothing else.
    """
    buttons = []
    for name, label, url in links.BRANDS:
        path = links.brand_icon(name, size)
        if path:
            buttons.append(_BrandButton(path, label, url, size, parent))
    if not buttons:
        return None
    holder = QWidgetRow(parent)
    layout = holder.layout()
    layout.setSpacing(spacing)
    for button in buttons:
        layout.addWidget(button)
    layout.addStretch()
    return holder


class AboutDialog(QDialog):

    def __init__(self, colors, parent=None):
        super().__init__(parent)
        self._c = colors
        self.setWindowTitle(tr("about_2").format(app_name=APP_NAME))
        self.setModal(True)
        self._build()

    # ── the rows of fact under the heading ────────────────────────────────
    def _details(self):
        import sys
        from PySide6.QtCore import __version__ as qt_version
        return (
            (tr("about_author"), "Bayram Kotan"),
            (tr("about_license"), "LGPL-3.0"),
            (tr("about_platform"), get_platform().title()),
            # Proper nouns: the same word in all eleven languages, so they
            # are written here rather than given a translation key that
            # could only ever hold one answer.
            ("Python", sys.version.split()[0]),
            ("Qt", qt_version),
        )

    def _build(self):
        c = self._c
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 20, 22, 18)
        outer.setSpacing(14)

        # Header: the marks, then the name and what it is.
        header = QHBoxLayout()
        header.setSpacing(16)

        # Side by side, not stacked. Bayram pointed at the empty space
        # beside the VenvStudio mark, and a second mark underneath it
        # leaves the blurb wrapping around an orphan.
        marks = QHBoxLayout()
        marks.setSpacing(10)
        marks.setAlignment(Qt.AlignTop)
        for name, label, url in links.BRANDS:
            path = links.brand_icon(name, 48)
            if path:
                marks.addWidget(_BrandButton(path, label, url, 48, self), 0,
                                Qt.AlignTop)
        header.addLayout(marks)

        heading = QVBoxLayout()
        heading.setSpacing(4)
        title = QLabel("%s v%s" % (APP_NAME, APP_VERSION))
        title.setStyleSheet(
            "color: %s; font-size: %dpx; font-weight: bold;"
            % (c["fg"], c["fs_header"]))
        tagline = QLabel(tr("about_tagline"))
        tagline.setStyleSheet(
            "color: %s; font-size: %dpx; font-weight: bold;"
            % (c["accent"], c["fs_subheader"]))
        tagline.setWordWrap(True)
        blurb = QLabel(tr("about_blurb"))
        blurb.setStyleSheet("color: %s; font-size: %dpx;"
                            % (c["fg_muted"], c["fs_base"]))
        blurb.setWordWrap(True)
        heading.addWidget(title)
        heading.addWidget(tagline)
        heading.addWidget(blurb)
        heading.addStretch()
        header.addLayout(heading, 1)
        outer.addLayout(header)

        rule = QFrame()
        rule.setFrameShape(QFrame.HLine)
        rule.setStyleSheet("color: %s;" % c["border"])
        outer.addWidget(rule)

        # The facts, as label/value pairs on one line each.
        for label, value in self._details():
            row = QHBoxLayout()
            row.setSpacing(8)
            key = QLabel("%s:" % label)
            key.setStyleSheet("color: %s; font-size: %dpx; font-weight: bold;"
                              % (c["fg"], c["fs_base"]))
            # Wide enough for the longest label in any language, measured
            # rather than guessed -- the Japanese and Russian labels are
            # half again as long as the English ones.
            key.setMinimumWidth(
                max(key.fontMetrics().horizontalAdvance("%s:" % l)
                    for l, _ in self._details()) + 8)
            val = QLabel(value)
            val.setStyleSheet("color: %s; font-size: %dpx;"
                              % (c["fg_muted"], c["fs_base"]))
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            row.addWidget(key)
            row.addWidget(val, 1)
            outer.addLayout(row)

        rule2 = QFrame()
        rule2.setFrameShape(QFrame.HLine)
        rule2.setStyleSheet("color: %s;" % c["border"])
        outer.addWidget(rule2)

        # The link row, built from links.ABOUT_LINKS rather than written
        # into eleven translation files.
        #
        # The anchors carry their own colour. Qt draws links in its
        # palette blue otherwise, which on this background came out very
        # nearly the same value as the background -- seven links that
        # were technically there and unreadable. A stylesheet `a` rule
        # does not reach rich text inside a QLabel; the colour has to be
        # on the anchor or in the palette.
        for index in range(len(links.ABOUT_LINK_ROWS)):
            row = QLabel(links.about_links_html(color=c["accent"], row=index))
            row.setStyleSheet("font-size: %dpx;" % c["fs_small"])
            row.setTextFormat(Qt.RichText)
            row.setTextInteractionFlags(Qt.TextBrowserInteraction)
            # Not setOpenExternalLinks: open_url is what the rest of the
            # program uses, and on Linux it works around the
            # sandboxed-browser problem QDesktopServices walks into.
            row.linkActivated.connect(open_url)
            outer.addWidget(row)

        buttons = QHBoxLayout()
        buttons.addStretch()
        ok = QPushButton(tr("close"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        buttons.addWidget(ok)
        outer.addLayout(buttons)

        self.setMinimumWidth(560)


def show_about(parent, colors):
    """Open the dialog. One call site, in main_window."""
    AboutDialog(colors, parent).exec()
