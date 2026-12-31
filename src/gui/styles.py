"""
VenvStudio - Qt Stylesheets
Modern dark and light themes with multiple variants.

Themes:
  - system         : follow the desktop (default)
  - dark           : Catppuccin Mocha
  - light-latte    : Catppuccin Latte (soft, warm)
  - light-github   : GitHub Light (clean, minimal)
  - light-vscode   : VS Code Light (professional)
  - light-nord     : Nord Light (cool, muted)
"""

import re
from functools import lru_cache


# F55. Density is about SPACE, not type size: the font controls in Settings
# already let someone make the text bigger, and that is a different wish from
# wanting more rows on screen. These scale the padding in the stylesheet and
# nothing else.
#
# Measured on the Environments table at 1920x1080: compact fits 19 rows where
# normal fits 15, and wide fits 12. Below about 0.7 the text starts touching
# the cell borders, which is why compact stops there.
DENSITIES = {"compact": 0.72, "normal": 1.0, "wide": 1.30}

DENSITY_OPTIONS = [
    ("compact", "Compact — more rows on screen"),
    ("normal",  "Normal"),
    ("wide",    "Wide — more room around everything"),
]

_PX_RE = __import__("re").compile(
    r"(?P<prop>padding(?:-top|-bottom|-left|-right)?|min-height)\s*:\s*"
    r"(?P<vals>[0-9]+px(?:\s+[0-9]+px)*)\s*;")


def _apply_density(qss: str, density: str) -> str:
    """Scale the padding in a finished stylesheet (F55).

    A pass over the built QSS rather than a parameter threaded through two
    dozen hard-coded literals. That is not laziness: the literals are inside
    one 600-line f-string, and editing each by hand is how a stray
    `padding: {x}px` ends up with a colour in it. One regex, applied once,
    cannot confuse the two.

    Only `padding*` and `min-height` are touched. A bare `height:` is left
    alone on purpose -- in this stylesheet it sets scrollbar thickness and
    1px separators, which are structure, not breathing room, and a separator
    scaled to 0.72px disappears on some scale factors.

    Everything is clamped to at least 1px, so compact can tighten a 2px
    padding without deleting it.
    """
    _f = DENSITIES.get(str(density or "normal").lower(), 1.0)
    if _f == 1.0:
        return qss

    def _scale(_m):
        _out = []
        for _v in _m.group("vals").split():
            _n = int(_v[:-2])
            _out.append(f"{max(1, round(_n * _f)) if _n else 0}px")
        return f"{_m.group('prop')}: {' '.join(_out)};"

    return _PX_RE.sub(_scale, qss)


def _build_theme(c: dict, font_family: str = "", font_size: int = 13,
                 primary_family: str = "", primary_size: int = 22,
                 tertiary_family: str = "", tertiary_size: int = 11,
                 density: str = "normal") -> str:
    """Build a complete QSS stylesheet from a color palette dict.
    3-level font system: primary (headers), secondary (base), tertiary (small).
    """
    _fallback = ('"Segoe UI", "SF Pro Display", "Ubuntu", "VenvStudio Icons Line", '
                 'sans-serif')

    def _resolve_font(family):
        if not family:
            return _fallback
        if '"' not in family:
            return f'"{family}", {_fallback}'
        return family

    font_family = _resolve_font(font_family)          # secondary = base
    primary_family = _resolve_font(primary_family)     # headers
    tertiary_family = _resolve_font(tertiary_family)   # small text

    # Font sizes — guard against 0 or negative values
    font_size     = max(int(font_size or 13),     8)
    primary_size  = max(int(primary_size or 22), 10)
    tertiary_size = max(int(tertiary_size or 11),  8)

    # Font sizes
    fs_header = primary_size                              # 22px default
    fs_subheader = max(primary_size - 8, font_size + 1)   # 14px default
    fs_base = font_size                                   # 13px default
    fs_small = max(tertiary_size, 8)                      # 11px default
    fs_tiny = max(tertiary_size, 8)                        # 11px default

    # B262: real arrows and ticks, drawn once per colour.
    from src.gui.style_icons import icon_url
    _down = icon_url("down", c['fg_muted'])
    _up = icon_url("up", c['fg_muted'])
    _check = icon_url("check", c['accent_fg'])
    # F61. One step between the page and a quiet button, whichever way round
    # the theme runs.
    _line = c['border']
    _danger = readable(c['danger'], (c['bg'], c['card']), c['fg'], 4.0)
    _faint = alpha(c['fg'], 14)
    _picked = alpha(c['accent'], 34 if not is_light(c) else 26)

    _stylesheet = f"""
/* ── Base ── */
QMainWindow, QDialog {{
    background-color: {c['bg']};
    color: {c['fg']};
}}

QWidget {{
    background-color: {c['bg']};
    color: {c['fg']};
    font-family: {font_family};
    font-size: {font_size}px;
}}

/* B262: text sits on whatever is behind it. The rule above gives every
   QWidget the page colour, and a label IS a widget, so each label painted a
   page-coloured rectangle over the card, sidebar or toolbar it stood on.
   A label that wants a background still sets its own. */
QLabel, QCheckBox, QRadioButton {{
    background-color: transparent;
}}

#sidebar QWidget {{
    background-color: transparent;
}}

#sidebar QComboBox, #sidebar QComboBox QAbstractItemView {{
    background-color: {c['input_bg']};
}}

/* The boxes that only hold a layout. ".QWidget" is Qt's way of saying
   exactly QWidget and none of its children, so inputs keep their own. */
QWidget#cell, QGroupBox .QWidget, QFrame#card .QWidget, QTableWidget .QWidget {{
    background-color: transparent;
}}

/* ── Sidebar ── */
#sidebar {{
    background-color: {c['sidebar']};
    border-right: 1px solid {_line};
}}

#sidebar QPushButton {{
    background-color: transparent;
    color: {c['fg_muted']};
    border: none;
    border-radius: 7px;
    padding: 7px 12px;
    text-align: left;
    font-weight: normal;
    font-size: {font_size}px;
}}

#sidebar QPushButton:hover {{
    background-color: {_faint};
    color: {c['fg']};
}}

#sidebar QPushButton:checked, #sidebar QPushButton[active="true"] {{
    background-color: {_picked};
    color: {c['accent']};
    font-weight: bold;
}}

#sidebar QPushButton#find {{
    background-color: {c['card']};
    color: {c['fg_muted']};
    border: 1px solid {_line};
}}

#sidebar QPushButton#find:hover {{
    border-color: {c['accent']};
    color: {c['fg']};
}}

/* ── Headers ── */
QLabel#header {{
    font-family: {primary_family};
    font-size: {fs_header}px;
    font-weight: bold;
    color: {c['fg']};
    padding: 2px 0;
}}

QLabel#subheader {{
    font-family: {primary_family};
    font-size: {fs_subheader}px;
    color: {c['fg_muted']};
    padding: 2px 0;
}}

/* ── Buttons ──
   Quiet unless named. Every button used to be filled, so on a page with
   nine of them nothing stood out; now one per view is, the one people came
   for (#primary, #success). */
QPushButton, QPushButton#secondary {{
    background-color: {c['card']};
    color: {c['fg']};
    border: 1px solid {_line};
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: normal;
    font-size: {font_size}px;
}}

QPushButton:hover, QPushButton#secondary:hover {{
    background-color: {c['hover']};
    border-color: {c['scrollbar_hover']};
}}

QPushButton:pressed, QPushButton#secondary:pressed {{
    background-color: {c['active']};
}}

QPushButton:focus {{
    border-color: {c['accent']};
}}

QPushButton#primary, QPushButton#success, QMessageBox QPushButton:default,
QDialogButtonBox QPushButton:default {{
    background-color: {c['accent']};
    color: {c['accent_fg']};
    border: 1px solid {c['accent']};
    font-weight: bold;
}}

QPushButton#primary:hover, QPushButton#success:hover,
QMessageBox QPushButton:default:hover {{
    background-color: {c['accent_hover']};
    border-color: {c['accent_hover']};
}}

QPushButton#primary:pressed, QPushButton#success:pressed {{
    background-color: {c['accent_press']};
}}

/* Outlined until the pointer is on it: filled, the button that destroys
   things was the loudest thing on the page. */
QPushButton#danger {{
    background-color: transparent;
    color: {_danger};
    border: 1px solid {alpha(c['danger'], 110)};
}}

QPushButton#danger:hover {{
    background-color: {c['danger']};
    color: {c['danger_fg']};
    border-color: {c['danger']};
}}

/* In the catalog, hundreds of them: one rule here, not a stylesheet each. */
QPushButton#pypiLink, QPushButton#docsLink {{
    background-color: {c['secondary']};
    border: 1px solid {_line};
    border-radius: 4px;
    padding: 0;
    font-size: {tertiary_size}px;
    color: {c['accent']};
}}
QPushButton#docsLink {{ color: {c['success']}; }}
QPushButton#pypiLink:hover, QPushButton#docsLink:hover {{ border-color: {c['accent']}; }}

QPushButton:disabled, QPushButton#secondary:disabled, QPushButton#danger:disabled,
QPushButton#primary:disabled, QPushButton#success:disabled {{
    background-color: transparent;
    color: {c['disabled_fg']};
    border: 1px solid {_line};
}}

/* ── Input Fields ── */
QLineEdit, QComboBox {{
    background-color: {c['input_bg']};
    color: {c['fg']};
    border: 1px solid {c['border']};
    border-radius: 7px;
    padding: 7px 11px;
    font-size: {font_size}px;
    selection-background-color: {c['accent']};
    selection-color: {c['accent_fg']};
}}

QLineEdit:focus, QComboBox:focus {{
    border-color: {c['accent']};
}}

QComboBox::drop-down {{
    border: none;
    width: 28px;
}}

QComboBox::down-arrow {{
    image: url("{_down}");
    width: 12px;
    height: 12px;
}}

QComboBox QAbstractItemView {{
    background-color: {c['input_bg']};
    color: {c['fg']};
    border: 1px solid {c['border']};
    border-radius: 8px;
    selection-background-color: {c['active']};
    selection-color: {c['fg']};
}}

/* ── Tables ──
   Rows, not a grid: a line under each row and none between the columns. */
QTableWidget, QTreeWidget, QListWidget {{
    background-color: {c['card']};
    alternate-background-color: {c['card']};
    color: {c['fg']};
    border: 1px solid {_line};
    border-radius: 9px;
    gridline-color: transparent;
    selection-background-color: transparent;
    selection-color: {c['fg']};
    outline: none;
}}

QTableWidget::item, QTreeWidget::item, QListWidget::item {{
    padding: 6px;
}}

/* No padding above and below: Qt takes it off the widgets in a cell too, and
   the check boxes and link buttons lost their top and bottom edges to it. */
QTableWidget::item {{
    padding: 0 6px;
    border-bottom: 1px solid {_line};
}}

QTableWidget::item:selected, QListWidget::item:selected, QTreeWidget::item:selected {{
    background-color: {_picked};
    color: {c['fg']};
}}

QHeaderView, QTableCornerButton::section {{
    background-color: {c['card']};
    border: none;
}}

QHeaderView::section {{
    background-color: {c['card']};
    color: {c['fg_muted']};
    border: none;
    border-bottom: 1px solid {_line};
    padding: 8px 8px;
    font-weight: normal;
}}

QScrollArea {{
    border: none;
}}

/* ── Scrollbar ── */
QScrollBar:vertical {{
    background-color: transparent;
    width: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background-color: {c['scrollbar']};
    border-radius: 5px;
    min-height: 30px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {c['scrollbar_hover']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:horizontal {{
    background-color: {c['scrollbar']};
    border-radius: 5px;
    min-width: 30px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {c['scrollbar_hover']};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── GroupBox ── */
QGroupBox {{
    background-color: {c['card']};
    border: 1px solid {_line};
    border-radius: 9px;
    margin-top: 12px;
    padding-top: 16px;
    font-weight: bold;
    color: {c['fg']};
}}

QGroupBox[title=""] {{
    margin-top: 0;
    padding-top: 4px;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 8px;
}}

/* ── Tabs ── a line under the open one, and nothing boxed */
QTabWidget::pane {{
    border: none;
    border-top: 1px solid {_line};
    background-color: {c['bg']};
}}

QTabBar {{
    background-color: transparent;
}}

QTabBar::tab {{
    background-color: transparent;
    color: {c['fg_muted']};
    border: none;
    border-bottom: 2px solid transparent;
    padding: 9px 14px;
    margin-right: 2px;
    font-weight: normal;
}}

QTabBar::tab:selected {{
    color: {c['accent']};
    font-weight: bold;
    border-bottom: 2px solid {c['accent']};
}}

QTabBar::tab:hover:!selected {{
    color: {c['fg']};
    border-bottom: 2px solid {c['scrollbar']};
}}

/* ── Settings: the list of its sections ── */
QListWidget#sections {{
    background-color: transparent;
    border: none;
    border-right: 1px solid {_line};
    border-radius: 0;
    padding: 14px 8px;
}}

QListWidget#sections::item {{
    color: {c['fg_muted']};
    border-radius: 7px;
    padding: 7px 10px;
    margin-bottom: 2px;
}}

QListWidget#sections::item:hover {{
    background-color: {_faint};
    color: {c['fg']};
}}

QListWidget#sections::item:selected {{
    background-color: {_picked};
    color: {c['accent']};
}}

/* ── Progress Bar ── */
QProgressBar {{
    background-color: {c['border']};
    border: none;
    border-radius: 6px;
    height: 8px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {c['accent']};
    border-radius: 6px;
}}

/* ── Checkbox ── */
QCheckBox {{
    spacing: 8px;
    color: {c['fg']};
}}

QCheckBox::indicator {{
    width: 17px;
    height: 17px;
    border: 1px solid {c['scrollbar_hover']};
    border-radius: 5px;
    background-color: {c['input_bg']};
}}

QCheckBox::indicator:hover {{
    border-color: {c['accent']};
}}

QCheckBox::indicator:checked {{
    background-color: {c['accent']};
    border-color: {c['accent']};
    image: url("{_check}");
}}

QCheckBox::indicator:disabled {{
    background-color: {c['disabled_bg']};
    border-color: {c['disabled_bg']};
}}

/* ── Spin Box ── */
QSpinBox {{
    background-color: {c['input_bg']};
    color: {c['fg']};
    border: 1px solid {c['border']};
    border-radius: 7px;
    padding: 7px 11px;
    min-height: 18px;
    font-size: {font_size}px;
}}

QSpinBox:focus {{
    border-color: {c['accent']};
}}

QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    border: none;
    background: transparent;
}}

QSpinBox::up-button {{
    subcontrol-position: top right;
    margin-top: 3px;
}}

QSpinBox::down-button {{
    subcontrol-position: bottom right;
    margin-bottom: 3px;
}}

QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background-color: {c['hover']};
    border-radius: 4px;
}}

QSpinBox::up-arrow {{
    image: url("{_up}");
    width: 10px;
    height: 10px;
}}

QSpinBox::down-arrow {{
    image: url("{_down}");
    width: 10px;
    height: 10px;
}}

/* ── Tooltip ── */
QToolTip {{
    background-color: {c['input_bg']};
    color: {c['fg']};
    border: 1px solid {c['border']};
    border-radius: 6px;
    padding: 6px;
}}

/* ── StatusBar ── */
QStatusBar {{
    background-color: {c['sidebar']};
    color: {c['fg_muted']};
    border-top: 1px solid {c['border']};
}}

/* ── TextEdit / PlainTextEdit ── */
QTextEdit, QPlainTextEdit {{
    background-color: {c['card']};
    color: {c['fg']};
    border: 1px solid {c['border']};
    border-radius: 9px;
    padding: 8px;
    font-family: "Cascadia Code", "Fira Code", "JetBrains Mono", "Consolas", monospace;
    font-size: {fs_small}px;
}}

/* ── Menu ── */
QMenuBar {{
    background-color: {c['sidebar']};
    color: {c['fg']};
    border-bottom: 1px solid {c['border']};
}}

QMenuBar::item:selected {{
    background-color: {c['hover']};
    border-radius: 4px;
}}

QMenu {{
    background-color: {c['card']};
    color: {c['fg']};
    border: 1px solid {c['border']};
    border-radius: 8px;
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {c['active']};
}}

QMenu::separator {{
    height: 1px;
    background: {c['border']};
    margin: 4px 8px;
}}

QPushButton::menu-indicator {{
    image: none;
    width: 0;
}}

/* Separator lines. Without this a QFrame line is drawn in the TEXT colour. */
QFrame[frameShape="4"] {{
    border: none;
    max-height: 1px;
    background-color: {c['border']};
}}

QSizeGrip {{
    background: transparent;
}}

/* ── Splitter ── */
QSplitter::handle {{
    background-color: {c['border']};
}}

/* ── Card-like frames ── */
QFrame#card {{
    background-color: {c['card']};
    border: 1px solid {c['border']};
    border-radius: 10px;
    padding: 16px;
}}

/* ── Progress Dialog ── */
QProgressDialog {{
    background-color: {c['bg']};
}}

/* ── Input Dialog ── */
QInputDialog {{
    background-color: {c['bg']};
}}

"""

    # ── B63: Linux input height fix ────────────────────────────────────────
    # On Linux, Qt uses a different font metrics engine (fontconfig/freetype)
    # which results in QLineEdit / QComboBox / QSpinBox being rendered shorter
    # than on Windows. Enforce a comfortable minimum height platform-wide.
    import sys as _sys
    if _sys.platform == "linux":
        # B262: this is the height of the TEXT area. Padding (8) and border
        # (4) come on top, so the old font + 18 made a 44px box -- and every
        # page that fixes its rows at 34 to 38 cut the bottom border off.
        # font + 9 gives 34px at the default size and still scales.
        _linux_input_height = max(font_size + 9, 20)
        _linux_text_height  = max(font_size + 16, 28)
        _stylesheet = _stylesheet + f"""
/* ── Linux input height fix (B63) ── */
QLineEdit, QComboBox {{
    min-height: {_linux_input_height}px;
    padding-top: 4px;
    padding-bottom: 4px;
}}
QSpinBox {{
    min-height: {_linux_input_height}px;
    padding-top: 4px;
    padding-bottom: 4px;
}}
QTextEdit, QPlainTextEdit {{
    min-height: {_linux_text_height * 3}px;
}}
QComboBox::drop-down {{
    min-height: {_linux_input_height}px;
}}
"""
    return _apply_density(_stylesheet, density)


# ═══════════════════════════════════════════════════════════════════════════════
# Color Palettes
# ═══════════════════════════════════════════════════════════════════════════════

_DARK_CATPPUCCIN = {
    'bg': '#1e1e2e', 'fg': '#cdd6f4', 'fg_muted': '#a6adc8',
    'warning': '#f9e2af',
    'sidebar': '#181825', 'border': '#313244',
    'hover': '#313244', 'active': '#45475a',
    'card': '#1e1e2e', 'input_bg': '#313244',
    'scrollbar': '#45475a', 'scrollbar_hover': '#585b70',
    'accent': '#89b4fa', 'accent_fg': '#1e1e2e',
    'accent_hover': '#b4d0fb', 'accent_press': '#74c7ec',
    'danger': '#f38ba8', 'danger_fg': '#1e1e2e', 'danger_hover': '#f5a3b8',
    'success': '#a6e3a1', 'success_fg': '#1e1e2e', 'success_hover': '#b8eab4',
    'secondary': '#45475a', 'secondary_fg': '#cdd6f4', 'secondary_hover': '#585b70',
    'disabled_bg': '#45475a', 'disabled_fg': '#6c7086',
}

_LIGHT_LATTE = {
    'bg': '#eff1f5', 'fg': '#4c4f69', 'fg_muted': '#6c6f85',
    'warning': '#df8e1d',
    'sidebar': '#e6e9ef', 'border': '#ccd0da',
    'hover': '#dce0e8', 'active': '#bcc0cc',
    'card': '#ffffff', 'input_bg': '#ffffff',
    'scrollbar': '#bcc0cc', 'scrollbar_hover': '#acb0be',
    'accent': '#1e66f5', 'accent_fg': '#ffffff',
    'accent_hover': '#4080f7', 'accent_press': '#1a5ce0',
    'danger': '#d20f39', 'danger_fg': '#ffffff', 'danger_hover': '#e03e5c',
    'success': '#40a02b', 'success_fg': '#ffffff', 'success_hover': '#56b343',
    'secondary': '#ccd0da', 'secondary_fg': '#4c4f69', 'secondary_hover': '#bcc0cc',
    'disabled_bg': '#dce0e8', 'disabled_fg': '#9ca0b0',
}

_LIGHT_GITHUB = {
    'bg': '#ffffff', 'fg': '#1f2328', 'fg_muted': '#656d76',
    'warning': '#9a6700',
    'sidebar': '#f6f8fa', 'border': '#d1d9e0',
    'hover': '#eaeef2', 'active': '#ddf4ff',
    'card': '#ffffff', 'input_bg': '#ffffff',
    'scrollbar': '#d1d9e0', 'scrollbar_hover': '#afb8c1',
    'accent': '#0969da', 'accent_fg': '#ffffff',
    'accent_hover': '#0550ae', 'accent_press': '#033d8b',
    'danger': '#cf222e', 'danger_fg': '#ffffff', 'danger_hover': '#a40e26',
    'success': '#1a7f37', 'success_fg': '#ffffff', 'success_hover': '#2da44e',
    'secondary': '#f3f4f6', 'secondary_fg': '#1f2328', 'secondary_hover': '#eaeef2',
    'disabled_bg': '#f3f4f6', 'disabled_fg': '#8b949e',
}

_LIGHT_VSCODE = {
    'bg': '#f3f3f3', 'fg': '#333333', 'fg_muted': '#616161',
    'warning': '#b58900',
    'sidebar': '#e8e8e8', 'border': '#c8c8c8',
    'hover': '#e0e0e0', 'active': '#d6ebff',
    'card': '#ffffff', 'input_bg': '#ffffff',
    'scrollbar': '#c1c1c1', 'scrollbar_hover': '#a0a0a0',
    'accent': '#005fb8', 'accent_fg': '#ffffff',
    'accent_hover': '#0070d1', 'accent_press': '#004f9a',
    'danger': '#c72e42', 'danger_fg': '#ffffff', 'danger_hover': '#d44a5c',
    'success': '#388a34', 'success_fg': '#ffffff', 'success_hover': '#4caf50',
    'secondary': '#e1e1e1', 'secondary_fg': '#333333', 'secondary_hover': '#d4d4d4',
    'disabled_bg': '#e8e8e8', 'disabled_fg': '#a0a0a0',
}

_DARK_DRACULA = {
    'bg': '#282a36', 'fg': '#f8f8f2', 'fg_muted': '#6272a4',
    'warning': '#f1fa8c',
    'sidebar': '#21222c', 'border': '#44475a',
    'hover': '#44475a', 'active': '#44475a',
    'card': '#282a36', 'input_bg': '#44475a',
    'scrollbar': '#44475a', 'scrollbar_hover': '#6272a4',
    'accent': '#bd93f9', 'accent_fg': '#282a36',
    'accent_hover': '#caa9fa', 'accent_press': '#a679f8',
    'danger': '#ff5555', 'danger_fg': '#f8f8f2', 'danger_hover': '#ff7777',
    'success': '#50fa7b', 'success_fg': '#282a36', 'success_hover': '#70fa93',
    'secondary': '#44475a', 'secondary_fg': '#f8f8f2', 'secondary_hover': '#6272a4',
    'disabled_bg': '#44475a', 'disabled_fg': '#6272a4',
}

_DARK_TOKYO_NIGHT = {
    'bg': '#1a1b26', 'fg': '#c0caf5', 'fg_muted': '#565f89',
    'warning': '#e0af68',
    'sidebar': '#16161e', 'border': '#292e42',
    'hover': '#292e42', 'active': '#364a82',
    'card': '#1a1b26', 'input_bg': '#292e42',
    'scrollbar': '#292e42', 'scrollbar_hover': '#364a82',
    'accent': '#7aa2f7', 'accent_fg': '#1a1b26',
    'accent_hover': '#90b4f8', 'accent_press': '#6690f6',
    'danger': '#f7768e', 'danger_fg': '#1a1b26', 'danger_hover': '#f98ba0',
    'success': '#9ece6a', 'success_fg': '#1a1b26', 'success_hover': '#b0d880',
    'secondary': '#292e42', 'secondary_fg': '#c0caf5', 'secondary_hover': '#364a82',
    'disabled_bg': '#292e42', 'disabled_fg': '#565f89',
}

_DARK_ONE_DARK = {
    'bg': '#282c34', 'fg': '#abb2bf', 'fg_muted': '#5c6370',
    'warning': '#e5c07b',
    'sidebar': '#21252b', 'border': '#3e4451',
    'hover': '#2c313c', 'active': '#3e4451',
    'card': '#282c34', 'input_bg': '#3e4451',
    'scrollbar': '#3e4451', 'scrollbar_hover': '#4b5263',
    'accent': '#61afef', 'accent_fg': '#282c34',
    'accent_hover': '#7bbef1', 'accent_press': '#4d9edd',
    'danger': '#e06c75', 'danger_fg': '#282c34', 'danger_hover': '#e88891',
    'success': '#98c379', 'success_fg': '#282c34', 'success_hover': '#a8cf8d',
    'secondary': '#3e4451', 'secondary_fg': '#abb2bf', 'secondary_hover': '#4b5263',
    'disabled_bg': '#3e4451', 'disabled_fg': '#5c6370',
}

_DARK_GRUVBOX = {
    'bg': '#282828', 'fg': '#ebdbb2', 'fg_muted': '#a89984',
    'warning': '#fabd2f',
    'sidebar': '#1d2021', 'border': '#3c3836',
    'hover': '#3c3836', 'active': '#504945',
    'card': '#282828', 'input_bg': '#3c3836',
    'scrollbar': '#504945', 'scrollbar_hover': '#665c54',
    'accent': '#83a598', 'accent_fg': '#282828',
    'accent_hover': '#9ab5a8', 'accent_press': '#689d8d',
    'danger': '#fb4934', 'danger_fg': '#282828', 'danger_hover': '#fc6355',
    'success': '#b8bb26', 'success_fg': '#282828', 'success_hover': '#c8cb48',
    'secondary': '#504945', 'secondary_fg': '#ebdbb2', 'secondary_hover': '#665c54',
    'disabled_bg': '#3c3836', 'disabled_fg': '#7c6f64',
}

_DARK_SOLARIZED = {
    'bg': '#002b36', 'fg': '#839496', 'fg_muted': '#657b83',
    'warning': '#b58900',
    'sidebar': '#073642', 'border': '#073642',
    'hover': '#073642', 'active': '#0d4f63',
    'card': '#002b36', 'input_bg': '#073642',
    'scrollbar': '#073642', 'scrollbar_hover': '#0d4f63',
    'accent': '#268bd2', 'accent_fg': '#fdf6e3',
    'accent_hover': '#3a9dde', 'accent_press': '#1a79be',
    'danger': '#dc322f', 'danger_fg': '#fdf6e3', 'danger_hover': '#e84d4a',
    'success': '#859900', 'success_fg': '#fdf6e3', 'success_hover': '#9ab100',
    'secondary': '#073642', 'secondary_fg': '#839496', 'secondary_hover': '#0d4f63',
    'disabled_bg': '#073642', 'disabled_fg': '#586e75',
}

_DARK_MATERIAL = {
    'bg': '#212121', 'fg': '#eeffff', 'fg_muted': '#546e7a',
    'warning': '#ffcb6b',
    'sidebar': '#1a1a1a', 'border': '#2d2d2d',
    'hover': '#2d2d2d', 'active': '#3d3d3d',
    'card': '#212121', 'input_bg': '#2d2d2d',
    'scrollbar': '#3d3d3d', 'scrollbar_hover': '#546e7a',
    'accent': '#82aaff', 'accent_fg': '#212121',
    'accent_hover': '#9ab8ff', 'accent_press': '#6a8eee',
    'danger': '#f07178', 'danger_fg': '#212121', 'danger_hover': '#f48a90',
    'success': '#c3e88d', 'success_fg': '#212121', 'success_hover': '#cfed9e',
    'secondary': '#2d2d2d', 'secondary_fg': '#eeffff', 'secondary_hover': '#3d3d3d',
    'disabled_bg': '#2d2d2d', 'disabled_fg': '#546e7a',
}

_LIGHT_SOLARIZED = {
    'bg': '#fdf6e3', 'fg': '#657b83', 'fg_muted': '#93a1a1',
    'warning': '#b58900',
    'sidebar': '#eee8d5', 'border': '#ddd6bf',
    'hover': '#e8e2cf', 'active': '#cfc9b8',
    'card': '#fdf6e3', 'input_bg': '#ffffff',
    'scrollbar': '#ddd6bf', 'scrollbar_hover': '#ccc5aa',
    'accent': '#268bd2', 'accent_fg': '#fdf6e3',
    'accent_hover': '#3a9dde', 'accent_press': '#1a79be',
    'danger': '#dc322f', 'danger_fg': '#fdf6e3', 'danger_hover': '#e84d4a',
    'success': '#859900', 'success_fg': '#fdf6e3', 'success_hover': '#9ab100',
    'secondary': '#ddd6bf', 'secondary_fg': '#657b83', 'secondary_hover': '#ccc5aa',
    'disabled_bg': '#eee8d5', 'disabled_fg': '#93a1a1',
}

_DARK_ROSE_PINE = {
    'bg': '#191724', 'fg': '#e0def4', 'fg_muted': '#6e6a86',
    'warning': '#f6c177',
    'sidebar': '#1f1d2e', 'border': '#26233a',
    'hover': '#26233a', 'active': '#403d52',
    'card': '#191724', 'input_bg': '#26233a',
    'scrollbar': '#403d52', 'scrollbar_hover': '#524f67',
    'accent': '#c4a7e7', 'accent_fg': '#191724',
    'accent_hover': '#d2b8eb', 'accent_press': '#b596e3',
    'danger': '#eb6f92', 'danger_fg': '#191724', 'danger_hover': '#ef87a6',
    'success': '#9ccfd8', 'success_fg': '#191724', 'success_hover': '#aad8e0',
    'secondary': '#26233a', 'secondary_fg': '#e0def4', 'secondary_hover': '#403d52',
    'disabled_bg': '#26233a', 'disabled_fg': '#6e6a86',
}


_LIGHT_NORD = {
    'bg': '#eceff4', 'fg': '#2e3440', 'fg_muted': '#4c566a',
    'warning': '#b48c33',
    'sidebar': '#e5e9f0', 'border': '#d8dee9',
    'hover': '#dde1e9', 'active': '#d2d8e4',
    'card': '#ffffff', 'input_bg': '#ffffff',
    'scrollbar': '#d8dee9', 'scrollbar_hover': '#c2c9d6',
    'accent': '#5e81ac', 'accent_fg': '#ffffff',
    'accent_hover': '#6e91bc', 'accent_press': '#4e719c',
    'danger': '#bf616a', 'danger_fg': '#ffffff', 'danger_hover': '#d08770',
    'success': '#a3be8c', 'success_fg': '#2e3440', 'success_hover': '#b3ce9c',
    'secondary': '#d8dee9', 'secondary_fg': '#2e3440', 'secondary_hover': '#c8ced9',
    'disabled_bg': '#dde1e9', 'disabled_fg': '#7b88a1',
}


# F61. VenvStudio's own pair, from its icon: ink and blue in the dark, white
# cards on grey in the light, the same light kontainy wears.
_DARK_VENVSTUDIO = {
    'bg': '#14161e', 'fg': '#e6e9f0', 'fg_muted': '#98a0b3',
    'warning': '#f0c987',
    'sidebar': '#0f1118', 'border': '#282c38',
    'hover': '#232734', 'active': '#2c3244',
    'card': '#1b1e28', 'input_bg': '#1b1e28',
    'scrollbar': '#333949', 'scrollbar_hover': '#4a5268',
    'accent': '#89b4fa', 'accent_fg': '#0f1118',
    'accent_hover': '#a6c7fb', 'accent_press': '#6f9ff0',
    'danger': '#f38ba8', 'danger_fg': '#0f1118', 'danger_hover': '#f5a3b8',
    'success': '#a6e3a1', 'success_fg': '#0f1118', 'success_hover': '#b8eab4',
    'secondary': '#232734', 'secondary_fg': '#e6e9f0', 'secondary_hover': '#2c3244',
    'disabled_bg': '#1b1e28', 'disabled_fg': '#5d6579',
}

_LIGHT_VENVSTUDIO = {
    'bg': '#eff0f2', 'fg': '#17191e', 'fg_muted': '#5b6270',
    'warning': '#9a6700',
    'sidebar': '#f8f9fa', 'border': '#dcdfe5',
    'hover': '#f0f2f5', 'active': '#dfe9f9',
    'card': '#ffffff', 'input_bg': '#ffffff',
    'scrollbar': '#cdd1d9', 'scrollbar_hover': '#aab0bc',
    'accent': '#0b5cd5', 'accent_fg': '#ffffff',
    'accent_hover': '#0a4fb8', 'accent_press': '#08439c',
    'danger': '#c02424', 'danger_fg': '#ffffff', 'danger_hover': '#a51d1d',
    'success': '#187a3e', 'success_fg': '#ffffff', 'success_hover': '#176a38',
    'secondary': '#ffffff', 'secondary_fg': '#17191e', 'secondary_hover': '#f0f2f5',
    'disabled_bg': '#e8eaee', 'disabled_fg': '#9aa1ad',
}


# ═══════════════════════════════════════════════════════════════════════════════
# Color palette registry (themes built on demand with font params)
# ═══════════════════════════════════════════════════════════════════════════════

_PALETTES = {
    'dark-venvstudio':   _DARK_VENVSTUDIO,
    'light-venvstudio':  _LIGHT_VENVSTUDIO,
    'dark':              _DARK_CATPPUCCIN,
    'dark-dracula':      _DARK_DRACULA,
    'dark-tokyo-night':  _DARK_TOKYO_NIGHT,
    'dark-one-dark':     _DARK_ONE_DARK,
    'dark-gruvbox':      _DARK_GRUVBOX,
    'dark-solarized':    _DARK_SOLARIZED,
    'dark-material':     _DARK_MATERIAL,
    'dark-rose-pine':    _DARK_ROSE_PINE,
    'light-latte':       _LIGHT_LATTE,
    'light-github':      _LIGHT_GITHUB,
    'light-vscode':      _LIGHT_VSCODE,
    'light-nord':        _LIGHT_NORD,
    'light-solarized':   _LIGHT_SOLARIZED,
    'light':             _LIGHT_LATTE,
}

THEME_OPTIONS = [
    # B196: first, and the default for a fresh install.
    ('system',           '🖥️ Follow system — light or dark'),
    ('dark-venvstudio',  '🌙 Dark — VenvStudio'),
    ('light-venvstudio', '☀️ Light — VenvStudio'),
    # Dark
    ('dark',             '🌙 Dark — Catppuccin Mocha'),
    ('dark-dracula',     '🧛 Dark — Dracula'),
    ('dark-tokyo-night', '🗼 Dark — Tokyo Night'),
    ('dark-one-dark',    '⚛️ Dark — One Dark'),
    ('dark-gruvbox',     '🪵 Dark — Gruvbox'),
    ('dark-solarized',   '🌊 Dark — Solarized'),
    ('dark-material',    '🎨 Dark — Material'),
    ('dark-rose-pine',   '🌹 Dark — Rosé Pine'),
    # Light
    ('light-latte',      '☀️ Light — Catppuccin Latte'),
    ('light-github',     '🐙 Light — GitHub'),
    ('light-vscode',     '💙 Light — VS Code'),
    ('light-nord',       '❄️ Light — Nord'),
    ('light-solarized',  '🌞 Light — Solarized'),
    # F55. Last, because it is empty until someone fills it: picking it with
    # no saved palette shows whichever theme it was started from, which is
    # the honest result rather than a broken one.
    ('custom',           '🎛️ Custom — your own colours'),
]


def theme_label(theme_id: str) -> str:
    """The name of a theme in the interface's language. THEME_OPTIONS holds
    the English one; only the theme's own name is the same everywhere."""
    from src.utils.i18n import tr
    label = dict(THEME_OPTIONS).get(theme_id, theme_id)
    icon, _, name = label.partition(" ")
    side = theme_id.split("-")[0]
    if side in ("dark", "light"):
        return f"{icon} " + tr("theme." + side).format(name=name.split(" — ")[-1])
    return f"{icon} " + tr("theme." + theme_id)


# ═══════════════════════════════════════════════════════════════════════════════
# "system": whatever the desktop is set to
# ═══════════════════════════════════════════════════════════════════════════════

# What a stored theme looks like when nobody has chosen one.
SYSTEM_THEME_IDS = ("", "system", "auto")

# Which concrete palette each side of the desktop setting means.
SYSTEM_DARK_THEME = "dark-venvstudio"
SYSTEM_LIGHT_THEME = "light-venvstudio"

_SCHEME_CACHE = None


def system_color_scheme(refresh: bool = False) -> str:
    """"dark", "light", or "" when the desktop does not say.

    B196. VenvStudio had no system detection at all: a grep of src/ for
    colorScheme, styleHints and AppsUseLightTheme returned nothing, and
    DEFAULT_SETTINGS hard-coded "dark", so a first run on a light desktop
    opened dark. The AppImage catalog test rejected the v1.6.109 build for
    exactly that -- "the application seems to default to a dark theme,
    although the test system is not set to dark mode".

    Qt 6.5 answers this directly through QStyleHints.colorScheme(), the
    only source that works on all three platforms, so it is asked first.
    It returns Unknown when no platform theme is loaded -- a bare X
    session, or a sandbox with no desktop portal -- and the fallbacks
    below cover the cases where a cheap answer exists.

    Unknown stays "", and the caller then picks light: a light window is
    readable on every desktop, while a dark one is wrong on most.

    Cached for the process. The desktop can change this while VenvStudio
    is open, and WindowThemeMixin listens for that; refresh=True is how it
    asks again.
    """
    global _SCHEME_CACHE
    if _SCHEME_CACHE is not None and not refresh:
        return _SCHEME_CACHE
    _SCHEME_CACHE = _detect_color_scheme()
    return _SCHEME_CACHE


def _detect_color_scheme() -> str:
    # 1. Qt itself. Needs a QGuiApplication, and colorScheme() arrived in
    #    Qt 6.5 -- hence the getattr rather than a version check.
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication
        _app = QGuiApplication.instance()
        if _app is not None:
            _fn = getattr(_app.styleHints(), "colorScheme", None)
            if callable(_fn):
                _v = _fn()
                if _v == Qt.ColorScheme.Dark:
                    return "dark"
                if _v == Qt.ColorScheme.Light:
                    return "light"
    except Exception:
        pass

    import os as _os
    import sys as _sys

    # 2. Windows: the same value the taskbar reads.
    if _sys.platform == "win32":
        try:
            import winreg as _wr
            with _wr.OpenKey(
                _wr.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes"
                r"\Personalize"
            ) as _k:
                return "light" if int(
                    _wr.QueryValueEx(_k, "AppsUseLightTheme")[0]) else "dark"
        except Exception:
            pass

    # 3. An explicit GTK_THEME costs nothing to read. Only a -dark suffix
    #    means anything: a bare theme name says nothing about preference.
    if (_os.environ.get("GTK_THEME") or "").lower().endswith(
            (":dark", "-dark", "_dark")):
        return "dark"

    # 4. Linux desktops that publish the preference. One subprocess with a
    #    1.5s cap, and only once everything above has been silent --
    #    startup time is the thing this project measures most.
    #    gsettings answers 'default' when the user has never chosen, which
    #    is not the same as choosing light, so it falls through to "".
    if _sys.platform.startswith("linux"):
        try:
            import shutil as _sh
            import subprocess as _sp
            if _sh.which("gsettings"):
                _out = _sp.run(
                    ["gsettings", "get", "org.gnome.desktop.interface",
                     "color-scheme"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1.5
                ).stdout.strip().strip("'\"").lower()
                if "prefer-dark" in _out:
                    return "dark"
                if "prefer-light" in _out:
                    return "light"
        except Exception:
            pass
    return ""


CUSTOM_THEME_ID = "custom"

# Every key a palette must carry. Written out rather than derived from one of
# the built-in dicts so that an imported .json is checked against something
# deliberate: a theme file missing `danger_fg` must be rejected at import,
# not discovered later as unreadable text on a Delete button.
PALETTE_KEYS = tuple(sorted(_DARK_CATPPUCCIN.keys()))


def custom_palette(base: str = "dark") -> dict:
    """The user's own palette (F55), or the base theme when there is none.

    Read from the config on every call rather than cached in this module:
    the colour dialog writes it and then asks for an immediate repaint, and
    a module-level copy would be one edit behind for the whole session.
    The QSS cache above is what keeps this cheap, and the dialog clears it.

    Unknown keys in the stored dict are dropped and missing ones fall back
    to the base theme, so a half-finished palette renders rather than
    throwing a KeyError halfway down a 600-line f-string.
    """
    _base = _PALETTES.get(base if base in _PALETTES else "dark",
                          _DARK_CATPPUCCIN).copy()
    try:
        from src.core.config_manager import ConfigManager
        _cfg = ConfigManager()
        _stored = _cfg.get("custom_theme", {}) or {}
        _parent = str(_stored.get("base", "") or "")
        if _parent in _PALETTES:
            _base = _PALETTES[_parent].copy()
        for _k, _v in (_stored.get("colors", {}) or {}).items():
            if _k in _base and isinstance(_v, str) and _v.strip():
                _base[_k] = _v.strip()
    except Exception:
        pass
    return _base


def _palette_for(name: str) -> dict:
    # Copied: _legible writes into it, and the tables are shared.
    return _legible(custom_palette() if name == CUSTOM_THEME_ID
                    else dict(_PALETTES.get(name, _PALETTES['dark'])))


def resolve_theme(name: str) -> str:
    """A concrete palette id, following the desktop when asked to.

    Every page in VenvStudio reads the theme straight out of the config
    with config.get("theme", "dark") -- more than twenty call sites -- and
    they all end up here or in get_colors(). Resolving at these two
    functions is the only place where one change covers all of them.
    """
    if (name or "").strip().lower() in SYSTEM_THEME_IDS:
        return (SYSTEM_DARK_THEME if system_color_scheme() == "dark"
                else SYSTEM_LIGHT_THEME)
    return name


def get_theme(name: str = "dark", font_family: str = "", font_size: int = 13,
              primary_family: str = "", primary_size: int = 22,
              tertiary_family: str = "", tertiary_size: int = 11,
              density: str = "normal") -> str:
    """Return stylesheet for the given theme name with 3-level font settings.

    PERF: cached on (name, fonts, sizes). The returned QSS is a 600+ line
    f-string that is identical for identical inputs — building it on every
    env switch / tab change was wasteful. The cache is global and bounded.
    """
    # B196: resolved BEFORE the cache, so a cached entry is always keyed on
    # a concrete palette and never on the word "system".
    global _ACTIVE_THEME
    _ACTIVE_THEME = resolve_theme(name)
    return _get_theme_cached(_ACTIVE_THEME, font_family, font_size,
                             primary_family, primary_size,
                             tertiary_family, tertiary_size,
                             str(density or "normal"))


@lru_cache(maxsize=64)
def _get_theme_cached(name: str, font_family: str, font_size: int,
                      primary_family: str, primary_size: int,
                      tertiary_family: str, tertiary_size: int,
                      density: str = "normal") -> str:
    # F55: _palette_for, not _PALETTES[...], so the custom palette is read
    # from the config. The cache is keyed on the NAME, which is the same
    # "custom" before and after an edit -- the colour dialog calls
    # invalidate_style_cache() when it saves, exactly as the theme and font
    # controls already do.
    palette = _palette_for(name)
    return _build_theme(palette, font_family=font_family, font_size=font_size,
                        primary_family=primary_family, primary_size=primary_size,
                        tertiary_family=tertiary_family, tertiary_size=tertiary_size,
                        density=density)


# B262. Roughly 230 colours across the GUI were written out as the hex values
# of ONE theme, Catppuccin Mocha: status texts, chips, buttons and borders that
# were right in the dark and wrong everywhere else -- a pale yellow heading on
# white, a black button on a light card. Each of those values has a role in
# Mocha's own palette, so the literal can be read back as the role it stood for.
_MOCHA_ROLES = {
    '#1e1e2e': 'bg', '#181825': 'sidebar', '#11111b': 'strip',
    '#313244': 'border', '#45475a': 'active', '#585b70': 'fg_muted',
    '#6c7086': 'fg_muted', '#a6adc8': 'fg_muted', '#bac2de': 'fg',
    '#cdd6f4': 'fg', '#89b4fa': 'accent', '#a6e3a1': 'success',
    '#f38ba8': 'danger', '#f9e2af': 'warning',
}
# Mocha has colours no palette here names. They tell things apart rather than
# mean something, so a dark theme keeps them and a light one gets a shade that
# can be read on white.
_MOCHA_EXTRAS_ON_LIGHT = {
    '#cba6f7': '#8839ef', '#74c7ec': '#0f7c93', '#89dceb': '#0277a8',
    '#b4befe': '#5468d4', '#fab387': '#c2410c', '#94e2d5': '#147a80',
    '#f5c2e7': '#b83280', '#eba0ac': '#c0364c',
}
_ACTIVE_THEME = None


def is_light(c: dict) -> bool:
    """Whether a palette has a light page, by luminance rather than by name."""
    h = c['bg'].lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (0.299 * r + 0.587 * g + 0.114 * b) > 128


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two #rrggbb colours, 1 to 21."""
    def _lum(h):
        parts = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b_ = (p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4
                    for p in parts)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def readable(colour: str, on: tuple, towards: str, ratio: float = 4.5) -> str:
    """`colour`, moved towards `towards` only as far as reading it needs.

    Several published palettes use their comment colour for muted text:
    Tokyo Night's is 2.9:1 against its own background and Dracula's 3.0:1,
    and VenvStudio writes descriptions, hints and tab names in it. A colour
    that is readable already comes back untouched.
    """
    def _rgb(h):
        return [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    try:
        start, end = _rgb(colour), _rgb(towards)
        for step in range(21):
            t = step / 20
            now = "#" + "".join(f"{round(s + (e - s) * t):02x}"
                                for s, e in zip(start, end))
            if min(contrast(now, b) for b in on) >= ratio:
                return colour if step == 0 else now
        return towards
    except (ValueError, IndexError):
        return colour


def _legible(c: dict) -> dict:
    """A palette whose muted text can be read on every surface it is put on."""
    surfaces = (c['bg'], c['card'], c['sidebar'])
    c['fg_muted'] = readable(c['fg_muted'], surfaces, c['fg'])
    for role in ('accent', 'success', 'danger'):
        # Only where the published pair cannot be read (Dracula's Delete
        # button, 2.9:1); everything else keeps its author's choice.
        if contrast(c[role], c[role + '_fg']) < 3.0:
            c[role + '_fg'] = max(('#ffffff', '#11111b'),
                                  key=lambda x: contrast(c[role], x))
    return c


def active_theme() -> str:
    """The palette the window is wearing now."""
    if _ACTIVE_THEME:
        return _ACTIVE_THEME
    try:
        from src.core.config_manager import ConfigManager
        return resolve_theme(ConfigManager().get("theme", ""))
    except Exception:
        return SYSTEM_DARK_THEME


@lru_cache(maxsize=32)
def _themed_map(name: str) -> tuple:
    c = _palette_for(name)
    light = is_light(c)
    pairs = []
    for old, role in _MOCHA_ROLES.items():
        value = _strip_bg(c['input_bg']) if role == 'strip' else c[role]
        # These four are written as TEXT nearly everywhere themed() is used.
        # Nord Light's green, say, is made to sit behind dark letters and is
        # 2:1 as a letter itself.
        if role in ('accent', 'success', 'danger', 'warning'):
            value = readable(value, (c['bg'], c['card']), c['fg'], 4.0)
        pairs.append((old, value))
    if light:
        pairs += list(_MOCHA_EXTRAS_ON_LIGHT.items())
    return tuple(pairs)


def alpha(colour: str, opacity: int) -> str:
    """`colour` at an opacity of 0-255, written the way Qt reads it.

    The web writes transparency as #RRGGBBAA. Qt reads eight digits as
    #AARRGGBB, so "#1e66f5" + "22" was not a faint blue but a green at 12%
    opacity -- which is what the selected row in Learn was painted with.
    """
    h = colour.lstrip('#')
    if len(h) != 6:
        return colour
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {opacity})"


def plain(text: str) -> str:
    """Text for a button, tab or check box, shown exactly as written.

    Qt takes the character after an ampersand as the keyboard shortcut and
    hides the ampersand: "Statistics & Math" was on screen as
    "Statistics _Math". Doubling it is how Qt is told it is only a letter.
    """
    return text.replace("&&", "&").replace("&", "&&")


def themed(css: str) -> str:
    """Read Mocha's hex values in `css` as roles, in the active theme.

        label.setStyleSheet(themed("color: #a6e3a1;"))   # success, any theme

    rgba(137, 180, 250, .1) forms of the same colours are followed too.
    Everything happens in one pass, so a value one theme writes is never
    picked up and rewritten as another role.
    """
    table = dict(_themed_map(active_theme()))

    def _rgb(h):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

    triples = {_rgb(k): _rgb(v) for k, v in table.items()
               if len(v) == 7 and v.startswith('#')}

    def _swap(m):
        if m.group(1) is not None:
            return table.get(m.group(1).lower(), m.group(1))
        got = tuple(int(m.group(i)) for i in (2, 3, 4))
        return "rgba(" + ", ".join(map(str, triples.get(got, got))) + ","

    return _THEMED_RE.sub(_swap, css)


_THEMED_RE = __import__("re").compile(
    r"(#[0-9a-fA-F]{6})\b|rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,")


def _strip_bg(base: str) -> str:
    """A background one step away from `base`, for a command strip.

    B120. The Environments panel put each command on #11111b against a
    #181825 panel -- a strip slightly DARKER than what surrounds it, so the
    commands read as separate blocks. Substituting the palette's `bg` for
    that hex reversed it: #1e1e2e is lighter than the panel, and the strips
    stopped looking like strips.

    No palette carries a "one shade darker than the input background" key,
    so it is derived: darken on a dark theme, lighten on a light one. That
    keeps the effect the same whichever way round the theme runs, which a
    fixed second hex could not.
    """
    try:
        _h = base.lstrip("#")
        _r, _g, _b = (int(_h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return base
    _light = (0.299 * _r + 0.587 * _g + 0.114 * _b) > 128
    # -7 matches the original pair exactly: #181825 -> #11111b was seven
    # points of luminance, not fourteen.
    _d = -7 if not _light else 6
    return "#" + "".join(
        f"{max(0, min(255, _v + _d)):02x}" for _v in (_r, _g, _b))


def cmd_html(c: dict, size: int = 18) -> dict:
    """HTML fragment builders for a Command Reference panel.

    B120 (Bayram: the Projects panel is "renksiz, hic anlasilmiyor"). He was
    right and the difference was not the stylesheet: the Environments panel
    builds coloured HTML -- command in blue, arguments in green, placeholders
    in mauve, comments in grey italics, each line on its own dark strip --
    while Projects called setPlainText and got a wall of one colour.

    These used to be six local functions inside a method in main_window, with
    the colours written in as Catppuccin hex, which is why nothing else could
    reuse them and why they did not follow a light theme. Returned as a dict
    of callables so a caller can do `h = cmd_html(self._c())` and then
    `h["cmd"]("poetry")`.

    Keys:
      cmd    the executable          arg   an argument or path
      ph     a <placeholder>         title a heading with icon and colour
      line   one command line        note  an italic explanation
    """
    from src.utils.i18n import get_language, ui_text
    # Scripts with no italic get a mechanical slant, hard to read this small.
    _slant = "normal" if get_language() in ("ar", "zh", "ja", "ko") else "italic"

    def _shown(t):
        # "<new_path>" is something to fill in, not a tag. Written as it
        # stood, Qt took it for an unknown element and drew nothing, and the
        # panel taught `create -p --clone` with the target missing.
        return re.sub(r"<(?!/?span\b)", "&lt;", str(t))

    _mono = "font-family: Consolas, monospace"
    return {
        "cmd": lambda t: (
            f"<span style='color:{c['accent']};{_mono};font-size:{size}px;"
            f"font-weight:bold;'>{_shown(t)}</span>"),
        "arg": lambda t: (
            f"<span style='color:{c['success']};{_mono};font-size:{size}px;"
            f"font-weight:bold;'>{_shown(t)}</span>"),
        "ph": lambda t: (
            f"<span style='color:{c.get('warning', c['accent'])};{_mono};"
            f"font-weight:bold;font-size:{size}px;'>{_shown(t)}</span>"),
        "title": lambda icon, txt, col=None: (
            f"<p style='font-size:{size}px;font-weight:bold;"
            f"color:{col or c['accent']};margin:6px 0 4px 0;'>"
            f"{icon}&nbsp; {ui_text(txt)}</p>"),
        "line": lambda t: (
            f"<p style='margin:3px 0;font-size:{size - 1}px;font-weight:bold;{_mono};"
            f"color:{c['fg']};background:{_strip_bg(c['input_bg'])};"
            f"padding:5px 10px;"
            f"border-radius:4px;'>{t}</p>"),
        "note": lambda t: (
            f"<p style='margin:6px 0 2px 0;font-size:12px;"
            f"color:{c['fg_muted']};font-style:{_slant};'>{ui_text(t)}</p>"),
        # The palette itself, so a caller that needs a heading colour can
        # name the MEANING -- success, danger, warning -- instead of pasting
        # a hex value that belongs to one theme.
        "c": c,
    }


def cmd_panel_styles(c: dict) -> tuple:
    """(title, live, hints) stylesheets for a Command Reference panel.

    B120 (Bayram: the Projects panel "bir tuhaf cikiyor" -- not the same font
    or size as the Environments one). It was not: the hints box was 18px
    under Environments and 16px under Projects. Two panels showing the same
    thing, written out twice, drifted.

    They also carried hard-coded Catppuccin values -- #89b4fa, #f9e2af,
    #181825, #cdd6f4 -- so neither followed a light theme. Projects was fixed
    for that and Environments was missed, which is the same two-copies
    problem in its other form.

    This lives in styles.py rather than in either page: projects_page is a
    mixin that MainWindow composes, so importing one from the other would
    invite a circular import.
    """
    return (
        f"font-size: 14px; font-weight: bold; color: {c['accent']}; "
        f"padding: 4px 2px 2px 2px;",

        # The live command keeps the yellow it always had. Bayram: "virtual
        # env'in fontunda backcolor'unda bir problem yoktu!! neden
        # degistirdin!!!" -- he was right; swapping it for the accent colour
        # changed something that was working. Every palette now carries its
        # own 'warning', taken from that theme's published palette, so the
        # dark themes keep their yellow and the light ones get one that can
        # actually be read on a pale background.
        f"color: {c['warning']}; font-size: 20px; font-weight: bold; "
        f"font-family: Consolas, monospace; padding: 10px 12px; "
        f"background: {c['input_bg']}; "
        #
        # B193 (Bayram: "baska yere focus yapmama ragmen gitmiyor. Project
        # kisminda da ayni."). It never was focus. The box carried a 2px
        # ring in the warning colour at all times, and a full bright ring
        # around a single widget is the shape every toolkit uses for "this
        # has keyboard focus" -- so the eye read it as focus that would not
        # clear and looked for a way to dismiss it. There was nothing to
        # dismiss.
        #
        # MEASURED before changing anything: the theme's :focus rules cover
        # QLineEdit, QComboBox and QSpinBox only, and both live boxes are
        # QLabels, so no focus styling reaches them from anywhere. The
        # permanent ring was the whole of it.
        #
        # The emphasis stays, as a left accent bar -- a callout, which
        # reads as "look here" rather than "you are typing here" -- and the
        # box now shares the hints box's 1px border, so the two halves of
        # the panel read as one panel.
        f"border: 1px solid {c['border']}; "
        f"border-left: 4px solid {c['warning']}; border-radius: 6px;",

        f"background-color: {c['input_bg']}; "
        f"border: 1px solid {c['border']}; "
        f"border-radius: 8px; padding: 8px; color: {c['fg']}; "
        f"font-family: Consolas, monospace; font-size: 18px; "
        f"font-weight: bold;",
    )


def get_colors(name: str = "dark", font_size: int = 13,
               primary_size: int = 22, tertiary_size: int = 11) -> dict:
    """Return the color palette dict for the given theme name.
    Use this in widgets that apply inline styles.
    Includes font size hierarchy values.

    PERF: cached internally. Returns a fresh dict copy on every call so
    callers can safely mutate without poisoning the cache.
    """
    # Guard against 0 or negative font sizes (causes QFont::setPointSize errors)
    font_size     = max(int(font_size or 13),     8)
    primary_size  = max(int(primary_size or 22),  10)
    tertiary_size = max(int(tertiary_size or 11),  8)
    cached = _get_colors_cached(resolve_theme(name), font_size,
                                primary_size, tertiary_size)
    return dict(cached)  # fresh dict per call, cache holds an immutable mapping


@lru_cache(maxsize=128)
def _get_colors_cached(name: str, font_size: int,
                       primary_size: int, tertiary_size: int) -> tuple:
    """Internal cache returning a tuple of (key, value) pairs (immutable, hashable)."""
    result = _palette_for(name)
    result['fs_header'] = primary_size
    result['fs_subheader'] = max(primary_size - 8, font_size + 1)
    result['fs_base'] = font_size
    result['fs_small'] = max(tertiary_size, 8)
    result['fs_tiny'] = max(tertiary_size, 8)
    return tuple(result.items())


def invalidate_style_cache() -> None:
    """Clear the QSS / palette cache. Call this when settings (theme, font
    size) change at runtime so the next get_theme() / get_colors() call
    rebuilds with the new values.

    B196: the detected desktop scheme is dropped too. It is cached for the
    process, and the one moment a caller asks for a rebuild is the moment
    that cache is most likely to be out of date.
    """
    global _SCHEME_CACHE
    _SCHEME_CACHE = None
    _themed_map.cache_clear()
    _get_theme_cached.cache_clear()
    _get_colors_cached.cache_clear()
