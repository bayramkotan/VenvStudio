"""VenvStudio - Theme editor (F55).

The fourteen built-in themes are somebody else's taste. This is the dialog
that lets a user make their own: start from one of the fourteen, change the
colours that bother them, see it happen on the window behind the dialog, and
keep it -- or send it to someone else as a .json file.

Three decisions worth recording, because each one was the alternative that
looked easier:

1. The preview is the real window, not a mock-up panel. A swatch grid that
   claims to show what a theme looks like is a drawing of a theme; the only
   honest preview of a stylesheet is the application wearing it. So every
   change writes the palette and repaints the app, and Cancel puts back the
   palette and theme that were there when the dialog opened.

2. The colours are grouped and named for what they DO, not for the key they
   are stored under. `accent_press` means nothing to someone who wants the
   buttons a different blue.

3. Import validates. A theme file is a file from the internet like any other:
   unknown keys are dropped, and anything that is not a colour Qt can parse
   is refused with the key named, rather than written through to the
   stylesheet where it becomes an invisible rendering fault.
"""

import json
from src.utils.i18n import tr

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QComboBox, QColorDialog, QScrollArea, QWidget, QFileDialog, QMessageBox,
    QFrame, QDialogButtonBox,
)
from PySide6.QtGui import QColor
from PySide6.QtCore import Qt

from src.core.config_manager import ConfigManager
from src.gui.styles import (
    CUSTOM_THEME_ID, PALETTE_KEYS, THEME_OPTIONS, custom_palette, theme_label,
    get_colors, invalidate_style_cache,
)


# What each palette key paints, in the user's words. The order here is the
# order of the dialog; keys not listed still load and export, they simply do
# not get a row -- which is how a palette gains a key without this file
# having to know about it first.
GROUPS = [
    ("Window", [
        ("bg",              "Page background"),
        ("sidebar",         "Sidebar and headers"),
        ("card",            "Cards and panels"),
        ("border",          "Lines and borders"),
    ]),
    ("Text", [
        ("fg",              "Normal text"),
        ("fg_muted",        "Hints and secondary text"),
    ]),
    ("Accent", [
        ("accent",          "Primary buttons and selection"),
        ("accent_fg",       "Text on primary buttons"),
        ("accent_hover",    "Primary button, hovered"),
        ("accent_press",    "Primary button, pressed"),
    ]),
    ("States", [
        ("success",         "Success"),
        ("success_fg",      "Text on success"),
        ("success_hover",   "Success, hovered"),
        ("warning",         "Warning"),
        ("danger",          "Danger and Delete"),
        ("danger_fg",       "Text on danger"),
        ("danger_hover",    "Danger, hovered"),
    ]),
    ("Controls", [
        ("input_bg",        "Input fields"),
        ("hover",           "Row hover"),
        ("active",          "Row selected"),
        ("secondary",       "Secondary buttons"),
        ("secondary_fg",    "Text on secondary buttons"),
        ("secondary_hover", "Secondary button, hovered"),
        ("disabled_bg",     "Disabled background"),
        ("disabled_fg",     "Disabled text"),
        ("scrollbar",       "Scrollbar"),
        ("scrollbar_hover", "Scrollbar, hovered"),
    ]),
]


def _is_colour(value) -> bool:
    """Whether Qt can actually paint with this. QColor accepts #rgb, #rrggbb,
    #aarrggbb and the SVG colour names, and says so without raising."""
    return isinstance(value, str) and QColor(value.strip()).isValid()


def validate_theme_file(data) -> tuple:
    """(colors, error). Shared by the import button and its test.

    Returns the subset of `data["colors"]` that this version knows about and
    can paint with. An unknown key is dropped quietly -- a theme written for
    a later VenvStudio should still load what it can -- but a KNOWN key
    holding something that is not a colour is an error with the key named,
    because that one would have reached the stylesheet.
    """
    if not isinstance(data, dict):
        return {}, "Not a theme file: expected a JSON object."
    _colors = data.get("colors")
    if not isinstance(_colors, dict) or not _colors:
        return {}, "Not a theme file: no \"colors\" section."
    _bad = [_k for _k, _v in _colors.items()
            if _k in PALETTE_KEYS and not _is_colour(_v)]
    if _bad:
        return {}, "Not a colour: " + ", ".join(sorted(_bad)[:6])
    _keep = {_k: _v.strip() for _k, _v in _colors.items() if _k in PALETTE_KEYS}
    if not _keep:
        return {}, "No colours in this file match this version of VenvStudio."
    return _keep, ""


class ThemeEditorDialog(QDialog):
    """Edit the custom palette, with the application itself as the preview."""

    def __init__(self, parent=None, apply_cb=None):
        super().__init__(parent)
        self.setWindowTitle(tr("customise_colours"))
        self.setMinimumSize(560, 620)

        self.config = ConfigManager()
        # apply_cb repaints the application. Injected rather than reached for
        # through parent(), so the dialog is testable without a MainWindow.
        self._apply_cb = apply_cb or (lambda: None)

        # What to put back if they press Cancel: both the palette AND the
        # selected theme, because opening this dialog switches the app to the
        # custom theme so the preview is visible at all.
        self._restore_theme = self.config.get("theme", "dark")
        self._restore_custom = json.loads(json.dumps(
            self.config.get("custom_theme", {}) or {}))

        _stored = self.config.get("custom_theme", {}) or {}
        self._base = _stored.get("base") or self._restore_theme or "dark"
        self._colors = dict(custom_palette(self._base))

        self._swatches = {}
        self._build()
        self._preview()

    # ── UI ───────────────────────────────────────────────────────────────
    def _build(self):
        _outer = QVBoxLayout(self)
        _outer.setSpacing(10)

        _intro = QLabel(
            tr("pick_a_theme_to_start_from"))
        _intro.setWordWrap(True)
        _outer.addWidget(_intro)

        _base_row = QHBoxLayout()
        _base_row.addWidget(QLabel(tr("start_from")))
        self.base_combo = QComboBox()
        for _id, _label in THEME_OPTIONS:
            if _id in ("system", CUSTOM_THEME_ID):
                continue
            self.base_combo.addItem(theme_label(_id), _id)
        _idx = self.base_combo.findData(self._base)
        self.base_combo.setCurrentIndex(_idx if _idx >= 0 else 0)
        self.base_combo.currentIndexChanged.connect(self._on_base_changed)
        _base_row.addWidget(self.base_combo, 1)
        _outer.addLayout(_base_row)

        _scroll = QScrollArea()
        _scroll.setWidgetResizable(True)
        _scroll.setFrameShape(QFrame.NoFrame)
        _inner = QWidget()
        _grid = QVBoxLayout(_inner)
        _grid.setSpacing(4)

        for _title, _rows in GROUPS:
            _h = QLabel(_title)
            _h.setStyleSheet("font-weight: bold; padding-top: 8px;")
            _grid.addWidget(_h)
            _g = QGridLayout()
            _g.setContentsMargins(8, 0, 0, 0)
            _g.setHorizontalSpacing(10)
            _g.setVerticalSpacing(4)
            for _r, (_key, _label) in enumerate(_rows):
                if _key not in self._colors:
                    continue
                _g.addWidget(QLabel(_label), _r, 0)
                _btn = QPushButton()
                _btn.setFixedSize(92, 24)
                _btn.setCursor(Qt.PointingHandCursor)
                _btn.clicked.connect(
                    lambda _checked=False, _k=_key: self._pick(_k))
                self._swatches[_key] = _btn
                _g.addWidget(_btn, _r, 1)
            _grid.addLayout(_g)

        _grid.addStretch()
        _scroll.setWidget(_inner)
        _outer.addWidget(_scroll, 1)

        _tools = QHBoxLayout()
        _imp = QPushButton(tr("import"))
        _imp.setObjectName("secondary")
        _imp.clicked.connect(self._import)
        _tools.addWidget(_imp)
        _exp = QPushButton(tr("export_2"))
        _exp.setObjectName("secondary")
        _exp.clicked.connect(self._export)
        _tools.addWidget(_exp)
        _rst = QPushButton(tr("reset_to_base"))
        _rst.setObjectName("secondary")
        _rst.clicked.connect(self._reset)
        _tools.addWidget(_rst)
        _tools.addStretch()
        _outer.addLayout(_tools)

        _bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        _bb.accepted.connect(self.accept)
        _bb.rejected.connect(self.reject)
        _outer.addWidget(_bb)

        self._refresh_swatches()

    def _refresh_swatches(self):
        for _key, _btn in self._swatches.items():
            _hex = self._colors.get(_key, "")
            _c = QColor(_hex)
            _fg = "#000000" if _c.isValid() and _c.lightness() > 140 else "#ffffff"
            _btn.setText(_hex)
            _btn.setStyleSheet(
                f"QPushButton {{ background: {_hex}; color: {_fg}; "
                f"border: 1px solid rgba(128,128,128,0.6); border-radius: 4px; "
                f"font-family: monospace; font-size: 11px; }}")

    # ── Actions ──────────────────────────────────────────────────────────
    def _pick(self, key):
        _c = QColorDialog.getColor(
            QColor(self._colors.get(key, "#000000")), self,
            f"Colour for: {key}")
        if not _c.isValid():
            return
        self._colors[key] = _c.name()
        self._refresh_swatches()
        self._preview()

    def _on_base_changed(self):
        """Starting again from a different theme.

        This replaces every colour rather than merging: 'start from Gruvbox'
        means the Gruvbox palette, and a merge would leave half the previous
        theme behind and produce something neither of them.
        """
        self._base = self.base_combo.currentData()
        self._colors = dict(get_colors(self._base))
        self._colors = {_k: _v for _k, _v in self._colors.items()
                        if _k in PALETTE_KEYS}
        self._refresh_swatches()
        self._preview()

    def _reset(self):
        self._on_base_changed()

    def _preview(self):
        """Write the palette and repaint. This is what makes the preview real."""
        self.config.set("custom_theme",
                        {"base": self._base, "colors": dict(self._colors)})
        self.config.set("theme", CUSTOM_THEME_ID)
        invalidate_style_cache()
        try:
            self._apply_cb()
        except Exception:
            pass

    def _export(self):
        _path, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_theme"), "venvstudio-theme.json",
            tr("flt.theme"))
        if not _path:
            return
        if not _path.lower().endswith(".json"):
            _path += ".json"
        try:
            with open(_path, "w", encoding="utf-8") as _f:
                json.dump({"name": "VenvStudio theme",
                           "base": self._base,
                           "colors": dict(self._colors)},
                          _f, indent=2, ensure_ascii=False, sort_keys=True)
        except OSError as _e:
            QMessageBox.critical(self, tr("export"), tr("could_not_write_it").format(e=_e))
            return
        QMessageBox.information(self, tr("export"), tr("saved_to_2").format(path=_path))

    def _import(self):
        _path, _ = QFileDialog.getOpenFileName(
            self, tr("dlg.import_theme"), "", tr("flt.theme"))
        if not _path:
            return
        try:
            with open(_path, encoding="utf-8") as _f:
                _data = json.load(_f)
        except (OSError, ValueError) as _e:
            QMessageBox.critical(self, tr("import_"), tr("could_not_read_it").format(e=_e))
            return
        _colors, _err = validate_theme_file(_data)
        if _err:
            QMessageBox.critical(self, tr("import_"), _err)
            return
        _base = _data.get("base")
        if isinstance(_base, str) and self.base_combo.findData(_base) >= 0:
            self._base = _base
            self.base_combo.blockSignals(True)
            self.base_combo.setCurrentIndex(self.base_combo.findData(_base))
            self.base_combo.blockSignals(False)
        # Merge onto the base, so a file that carries only the four accent
        # colours gives a complete palette rather than a half-painted window.
        _merged = dict(custom_palette(self._base))
        _merged.update(_colors)
        self._colors = _merged
        self._refresh_swatches()
        self._preview()

    def reject(self):
        """Put back what was there before the dialog opened."""
        self.config.set("custom_theme", self._restore_custom)
        self.config.set("theme", self._restore_theme)
        invalidate_style_cache()
        try:
            self._apply_cb()
        except Exception:
            pass
        super().reject()
