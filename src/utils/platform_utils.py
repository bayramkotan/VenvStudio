"""
VenvStudio - Platform-specific utilities
Cross-platform support for Windows, macOS, and Linux
"""

import logging
import os
import sys
import platform
import re
import subprocess
import shutil
from pathlib import Path
from typing import Optional, List, Tuple


# ── Windows console suppression ──
# Windows'ta subprocess çağrılarında konsol penceresi açılmasını engelle
CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

# AppImage variables that cause re-launch when inherited by subprocesses
_APPIMAGE_VARS = frozenset({
    # AppImage re-launch / identity vars
    "APPIMAGE", "APPDIR", "ARGV0", "OWD",
    "APPIMAGE_EXTRACT_AND_RUN", "APPIMAGE_STARTUP_NET_WM_PID",
    # Library path vars AppImage injects — these break PyQt5/PyQtWebEngine
    # installed inside a venv because the linker finds AppImage's .so first
    "LD_LIBRARY_PATH", "LD_PRELOAD",
    # Python path vars AppImage may set — would shadow venv's site-packages
    "PYTHONPATH", "PYTHONHOME",
    # GLib/GDK module dirs AppImage sets — can conflict with PyQt5's platform plugins
    "GDK_PIXBUF_MODULEDIR", "GDK_PIXBUF_MODULE_FILE",
    "GIO_MODULE_DIR", "GIO_EXTRA_MODULES",
    "GSETTINGS_SCHEMA_DIR",
    "XDG_DATA_DIRS",   # AppImage prepends its own share/ — can confuse Qt theme lookup
})


def appimage_clean_env() -> dict | None:
    """
    If running inside an AppImage, return a cleaned copy of os.environ
    with AppImage re-launch variables stripped out.
    Returns None if not inside an AppImage (no overhead).
    """
    if not os.environ.get("APPIMAGE"):
        return None
    return {k: v for k, v in os.environ.items() if k not in _APPIMAGE_VARS}


def subprocess_args(**kwargs):
    """
    Build kwargs for subprocess.run / subprocess.Popen:
    - Adds CREATE_NO_WINDOW on Windows to suppress console flashing.
    - On Linux inside an AppImage, strips AppImage env vars so subprocesses
      don't accidentally re-launch the AppImage instead of the intended binary.
    - In text mode, decodes as UTF-8 and never raises on a stray byte.
    Use: subprocess.run(cmd, **subprocess_args(capture_output=True, text=True))
    """
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", CREATE_NO_WINDOW)
    elif sys.platform == "linux":
        clean = appimage_clean_env()
        if clean is not None:
            kwargs.setdefault("env", clean)

    # ── B221 (Bayram, 2026-12-04): decode as UTF-8, not as the locale ──
    #
    # `text=True` with no encoding makes Python decode the child's output
    # with locale.getpreferredencoding(False). On a Turkish Windows that is
    # cp1254, and cp1254 has no mapping for most bytes a modern tool emits:
    # pip's progress bars and box drawing, uv's and poetry's coloured
    # output, and any package summary with an accent in it.
    #
    # The failure is not a wrong character. subprocess decodes through a
    # TextIOWrapper with errors='strict', so ONE such byte raises
    # UnicodeDecodeError out of subprocess.run itself -- the install does
    # not report a problem, it blows up, and the traceback names a codec
    # rather than anything the user did.
    #
    # Every tool this app runs writes UTF-8 (pip forces it on its own
    # streams), so UTF-8 is the right reading of these bytes on every
    # platform, and errors='replace' means a genuinely odd byte costs one
    # question mark instead of the whole command.
    #
    # Fixed here rather than at the call sites because there are 169 of
    # them and they would drift apart again. setdefault throughout, so a
    # caller that asks for a specific encoding still gets it.
    if kwargs.get("text") or kwargs.get("universal_newlines"):
        kwargs.setdefault("encoding", "utf-8")
        kwargs.setdefault("errors", "replace")
        # B285: "pip forces it on its own streams" above was not true. A
        # Python child whose stdout is a pipe encodes with the ANSI code
        # page on Windows, so `pip freeze` of an editable install under
        # C:\Users\Şükrü came back as cp1254 bytes, and reading those as
        # UTF-8 loses the letters. Asking the child for UTF-8 makes both
        # ends agree. Streams only: PYTHONUTF8 would also change how the
        # child opens files, which is not ours to decide.
        if sys.platform == "win32":
            env = dict(kwargs.get("env") or os.environ)
            env.setdefault("PYTHONIOENCODING", "utf-8")
            kwargs["env"] = env
    return kwargs


def powershell_command(command: str) -> list:
    """argv for a PowerShell one-liner whose output is read back (B285).

    Windows PowerShell writes redirected output in the console's OEM code
    page (cp857 on a Turkish machine), which is neither UTF-8 nor the ANSI
    page Python would guess. The prefix makes it write UTF-8.
    """
    return ["powershell", "-NoProfile", "-Command",
            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + command]


def powershell_quote(value) -> str:
    """The inside of a single-quoted PowerShell string.

    Only the apostrophe is special there, and it is escaped by doubling.
    PowerShell also accepts the typographic apostrophes as quote marks, so
    they are doubled too.
    """
    text = str(value)
    for mark in ("'", "\u2018", "\u2019", "\u201a", "\u201b"):
        text = text.replace(mark, mark * 2)
    return text


def write_powershell_script(path, script: str) -> None:
    """Write a .ps1 that Windows PowerShell reads correctly (B285).

    Windows PowerShell 5.1 decodes a script WITHOUT a byte order mark as
    the ANSI code page. These scripts set PATH, so for a user whose folder
    is C:\\Users\\Şükrü the entry written to the registry was mojibake
    and the Python it pointed at was never found. utf-8-sig writes the mark.
    """
    with open(path, "w", encoding="utf-8-sig") as fh:
        fh.write(script)


def write_batch_script(path, body: str) -> None:
    """Write a .bat/.cmd that cmd.exe reads correctly (B285).

    cmd.exe reads a batch file in the console's OEM code page and does not
    honour a byte order mark -- it would try to run it. Switching the code
    page on the first line is what works; it is left out when the script is
    plain ASCII and there is nothing to protect.
    """
    lines = body.replace("\r\n", "\n")
    if not lines.isascii():
        first, _, rest = lines.partition("\n")
        lines = f"{first}\nchcp 65001 >nul\n{rest}"
    with open(path, "wb") as fh:
        fh.write(lines.replace("\n", "\r\n").encode("utf-8"))


def read_windows_path(scope: str) -> str:
    """The stored PATH of 'user' or 'system' (B285), from the registry.

    It used to be asked of PowerShell, a second per question and read back
    in the wrong code page. The registry API returns text, so there is no
    encoding to get wrong. Variables are expanded, which is what
    [Environment]::GetEnvironmentVariable did. '' when there is no value.
    """
    import winreg
    if scope == "user":
        root, key = winreg.HKEY_CURRENT_USER, "Environment"
    else:
        root, key = (winreg.HKEY_LOCAL_MACHINE,
                     r"SYSTEM\CurrentControlSet\Control\Session Manager"
                     r"\Environment")
    try:
        with winreg.OpenKey(root, key) as handle:
            value, _kind = winreg.QueryValueEx(handle, "Path")
    except FileNotFoundError:
        return ""
    return winreg.ExpandEnvironmentStrings(value or "").strip()


def _project_dir_for_env(env_path, env_type: str):
    """Project directory that owns a hatch/pdm/pixi/poetry env, or None.

    N60 (Bayram, 2026-08-22). These four tools compute their environment FROM
    THE PROJECT. Running `hatch shell` from inside the env directory does not
    just fail -- hatch decides there is no project here and CREATES A NEW,
    EMPTY ENVIRONMENT. Bayram's htc env showed it plainly: the real env at
    .../virtual/htc/tWMad1mk/htc holds 237 packages and was created at 09:43,
    while .../virtual/htc/4-rJeEWq/htc holds 3 and was created at 09:44 --
    the moment he clicked Open Terminal. Every click left another one behind.

    The project directory is the one holding the `.venvstudio_env` marker, and
    the marker records the env path (`hatch_env_path`, `poetry_venv_path`...),
    so the env can be matched back to its project by scanning the base dir.
    That scan is a handful of small JSON reads over a directory the user
    already keeps their envs in.
    """
    import json as _json
    try:
        base = _get_config_path_override("venv_base_dir_enabled", "venv_base_dir") \
            or str(get_default_venv_base_dir())
        base = Path(base)
        if not base.is_dir():
            return None
        target = str(Path(env_path).resolve())
        for item in base.iterdir():
            if not item.is_dir():
                continue
            marker = item / ".venvstudio_env"
            if not marker.is_file():
                continue
            try:
                data = _json.loads(marker.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                continue
            if data.get("type") != env_type:
                continue
            for key, val in data.items():
                if not key.endswith(("_env_path", "_venv_path", "_project_dir")):
                    continue
                if not val:
                    continue
                try:
                    if str(Path(val).resolve()) == target or key.endswith("_project_dir"):
                        return item if not key.endswith("_project_dir") else Path(val)
                except Exception:
                    continue
            # Same env, matched by name alone -- weaker, but better than
            # letting the tool invent a fresh environment.
            if data.get("name") and Path(env_path).parts[-2:-1] == (data["name"],):
                return item
    except Exception:
        return None
    return None



def install_qt_message_filter(logger=None):
    """Route Qt's own messages into the log, dropping the known-noisy ones.

    N93 (Bayram, 2026-09-03): this used to live inside main()'s body, so only
    `python main.py` installed it. Everything started through `vs` -- which is
    every pip installation -- ran with no handler at all.

    That single fact explains a bug chased across four attempts and three
    releases. `QFont::setPointSize: Point size <= 0 (-1)` is emitted on BOTH
    paths, by Qt, because this application styles its tables with pixel font
    sizes and Qt reports pointSize as -1 whenever a pixel size is set. It is
    cosmetic and was deliberately filtered here long ago. The source checkout
    looked clean, the installed copy did not, and the difference was never in
    the font code at all -- it was that only one of the two entry points ever
    installed the filter.

    Four separate "fixes" went into font-copying code that was working
    correctly. The lesson is in the handoff: an absent warning does not mean a
    fixed bug; it can mean a filter.
    """
    # ── Qt message handler → route to logger ──
    # Imported here, not at module scope: platform_utils is used by the
    # CLI too, which must stay Qt-free and fast.
    from PySide6.QtCore import QtMsgType, qInstallMessageHandler
    from src.utils.logger import get_logger

    qt_log = logger or get_logger("venvstudio.qt")

    def _qt_message_handler(mode, context, message):
        # Suppress noisy QFont::setPointSize warnings (caused by px-based stylesheets)
        if "QFont::setPointSize" in message:
            return
        # Suppress QWindowsWindow::setGeometry positioning warnings
        if "QWindowsWindow::setGeometry" in message:
            qt_log.debug(f"Qt geometry: {message}")
            return
        # QFileSystemModel emits one of these per file every time a
        # non-native QFileDialog closes — 18 warnings for a single Export.
        # Nothing is wrong; the model is just tearing down its watcher
        # nodes. Keep them at debug so the log stays readable.
        if "No node found for item that was just removed" in message:
            return

        if mode == QtMsgType.QtDebugMsg:
            qt_log.debug(f"Qt: {message}")
        elif mode == QtMsgType.QtInfoMsg:
            qt_log.info(f"Qt: {message}")
        elif mode == QtMsgType.QtWarningMsg:
            qt_log.warning(f"Qt: {message}")
        elif mode == QtMsgType.QtCriticalMsg:
            qt_log.error(f"Qt CRITICAL: {message}")
        elif mode == QtMsgType.QtFatalMsg:
            qt_log.critical(f"Qt FATAL: {message}")

    # Install handler early — will be re-installed after QApplication
    qInstallMessageHandler(_qt_message_handler)

def setup_application_font(app, logger=None):
    """Detect the UI font, wire up emoji fallback, and apply it to `app`.

    N91 (Bayram, 2026-09-02): lifted out of main() so BOTH entry points can
    call it. `python main.py` always did this; `vs`, which comes in through
    src/main.py, never did -- and without an application font Qt keeps a
    default whose pointSize() is -1. Every table copying `table.font()` then
    inherited that, and Qt printed

        QFont::setPointSize: Point size <= 0 (-1), must be greater than 0

    on every start of the installed copy, but never from a source checkout.
    Three attempts went into blaming the font-copying code, which was fine;
    the two logs side by side settled it, one showing `UI font: ...` and the
    other showing no such line at all.
    """
    import sys
    from PySide6.QtGui import QFont
    if logger is None:
        import logging
        logger = logging.getLogger('venvstudio')

    # ── Font setup with emoji fallback ─────────────────────────────
    # Detect the best UI font (Segoe UI on Windows, Inter/Cantarell on Linux
    # if available, Helvetica on macOS) and make sure at least ONE emoji
    # font is in the fallback chain so icons like 🔄 ⭐ 📁 render.
    from PySide6.QtGui import QFontDatabase

    # QFontDatabase methods are static since Qt 6 — no instance needed.
    try:
        available_fonts = set(QFontDatabase.families())
    except Exception:
        available_fonts = set()

    # Pick the best UI font for the platform
    if sys.platform == "darwin":
        ui_font_candidates = ["SF Pro Text", "Helvetica Neue", "Helvetica", "Arial"]
    elif sys.platform == "win32":
        ui_font_candidates = ["Segoe UI Variable Display", "Segoe UI", "Tahoma", "Arial"]
    else:  # linux / bsd
        ui_font_candidates = ["Inter", "Cantarell", "Ubuntu", "Noto Sans",
                              "DejaVu Sans", "Liberation Sans", "Arial"]

    ui_font_family = None
    for candidate in ui_font_candidates:
        if not available_fonts or candidate in available_fonts:
            ui_font_family = candidate
            break
    ui_font_family = ui_font_family or "sans-serif"

    # Detect an emoji-capable font
    emoji_font_candidates = [
        "Noto Color Emoji",      # Linux standard (Fedora/openSUSE may lack it)
        "Segoe UI Emoji",        # Windows
        "Apple Color Emoji",     # macOS
        "Twemoji Mozilla",       # Firefox / older distros
        "EmojiOne Color",        # Community
        "JoyPixels",             # Community
        "Symbola",               # Monochrome unicode fallback
        "DejaVu Sans",           # Basic unicode (last resort, no color)
    ]
    emoji_font_family = None
    for candidate in emoji_font_candidates:
        if not available_fonts or candidate in available_fonts:
            emoji_font_family = candidate
            break

    if not emoji_font_family:
        logger.warning(
            "No emoji-capable font detected. Emoji (🔄 ⭐ 📁) may render as boxes. "
            "Install 'noto-fonts-emoji' (Linux) or equivalent."
        )
        # Still set Symbola as safe fallback target
        emoji_font_family = "Symbola"

    logger.info(f"UI font: {ui_font_family}  |  Emoji font: {emoji_font_family}")

    # Qt font substitution: when the primary font is missing a glyph, Qt
    # walks the substitute chain. Register emoji font as substitute for
    # the main UI font so icons in labels/buttons fall back correctly.
    try:
        QFont.insertSubstitution(ui_font_family, emoji_font_family)
        # Also register common fallbacks so Qt can find SOMETHING for any glyph
        for fb in ("DejaVu Sans", "Noto Sans"):
            if fb != emoji_font_family and (not available_fonts or fb in available_fonts):
                QFont.insertSubstitution(ui_font_family, fb)
    except Exception as _e:
        logger.debug(f"Font substitution failed: {_e}")

    # Build application font
    font = QFont(ui_font_family, 10)
    font.setStyleHint(QFont.SansSerif)
    # Use PreferDefault → Qt applies substitutions; PreferMatch would skip them
    try:
        font.setStyleStrategy(QFont.PreferDefault)
    except Exception:
        pass
    app.setFont(font)

    # N91: main() still needs this for the Linux emoji-font prompt
    # below, so hand it back rather than making the caller rebuild it.
    return available_fonts

def terminal_icon() -> str:
    """The glyph for every "Open Terminal" control, with its trailing space.

    N75 (Bayram, 2026-08-28): there were THREE of these and all three differed
    -- main_window.py used U+1F5A5, env_list.py's context menu used the same
    codepoint plus VS16 (which asks for emoji presentation and renders
    differently again), and package_panel.py had just been changed to ">_" for
    Linux in v1.6.63. Bayram picked that last one and asked for it everywhere.

    Copying the string to the other two would have left four places to keep in
    step, so it lives here instead.

    N96 (Bayram, 2026-09-04): the same glyph on every platform now.

    It used to be U+1F5A5 on Windows and ">_" elsewhere, on the reasoning that
    Segoe UI Symbol draws the monitor as tidy monochrome. Having seen both, he
    asked for ">_" throughout, and it is the better choice for a reason beyond
    taste: ">_" is a prompt, which is what the button opens, and it reads the
    same in every font on every system. An emoji codepoint does not -- it is
    monochrome in one font, full colour in another, absent in a third, and its
    width changes with each.

    F67: still ">_", drawn as an icon like the ones next to it when the icon
    fonts are there: they have a framed ">_" at this character. Without them
    it is the two characters again.

    Keeping the trailing space: callers concatenate this directly with a label.
    """
    try:
        from src.gui.icon_font import draws_emoji
        if draws_emoji():
            return "\U0001f4df "
    except Exception:
        pass
    return ">_ "


def bold_font_from(widget, weight=None):
    """A bold copy of a widget's font, without Qt's unset-size warning.

    N88 (Bayram, 2026-09-02): the Qt message handler added in v1.6.66 finally
    caught the long-standing

        QFont::setPointSize: Point size <= 0 (-1), must be greater than 0

    and its stack pointed at tabs.setCurrentIndex -- meaning the bad font was
    on a widget INSIDE the tab, complained about only when Qt came to draw it.

    The cause is this pattern, used in six places:

        f = QFont(table.font()); f.setBold(True)

    When the table's size comes from a stylesheet in PIXELS -- as the toolchain
    table's does, `font-size: {fs_base}px` -- pointSize() is -1, Qt's marker
    for "unset". The copy inherits the -1 and Qt objects when it is used.

    Copying the pixel size across keeps the intent (same size as the table,
    but bold) and leaves no unset value behind.
    """
    from PySide6.QtGui import QFont
    src = widget.font()
    out = QFont(src)
    if src.pointSize() <= 0:
        _px = src.pixelSize()
        if _px > 0:
            out.setPixelSize(_px)
    if weight is not None:
        out.setWeight(weight)
    else:
        out.setBold(True)
    return out


def fit_button_width(button, minimum: int = 0, padding: int = 10):
    """Widen a button when its label needs more room than `minimum`.

    N74 (Bayram, 2026-08-28): setFixedWidth pins a button to a number chosen
    while looking at one machine. Those numbers were picked on Windows with
    Segoe UI; on his CachyOS box Cantarell is wider and the same buttons read
    "Detec", "Rese", "Browse..", "Open Termi". There are 38 setFixedWidth calls
    in the GUI, so raising each number by hand only moves the problem to the
    next font, the next translation, or the next label edit.

    Qt already knows how wide the text is. Treat the old number as a FLOOR --
    it keeps rows of buttons visually even, which is why the fixed widths were
    there -- and let sizeHint win whenever the text genuinely needs more.
    """
    try:
        needed = button.sizeHint().width() + padding
        button.setMinimumWidth(max(int(minimum), int(needed)))
    except Exception:
        if minimum:
            try:
                button.setMinimumWidth(int(minimum))
            except Exception:
                pass
    return button


def fit_table_columns(table, padding: int = 18, columns=None):
    """Widen columns until the header and every cell in them fit.

    B269 (Bayram, 2026-12-11, with a screenshot): in Turkish the editors
    table read "/arsayilan Yap" and "initimi kaldir" and the Projects header
    showed "Ortam Boyutu" cut in half. Nothing was broken -- the widths were
    simply measured against the English words. "Set Default" is 11
    characters, "Varsayilan Yap" is 14, and German is longer still.

    fit_button_width already answered this for single buttons (N74). A
    button inside a table cell is clipped by the COLUMN rather than by its
    own width, so the same measurement has to be made one level up: ask the
    header for the text it has to draw, ask each cell widget for its size
    hint, and raise the column to the larger of the two. Columns are only
    ever widened, never narrowed, so a width chosen deliberately for a
    stretch or a hand-resized column survives.
    """
    try:
        from PySide6.QtWidgets import QHeaderView
    except Exception:
        return
    try:
        header = table.horizontalHeader()
        metrics = header.fontMetrics()
        for col in range(table.columnCount()):
            if columns is not None and col not in columns:
                continue
            if header.sectionResizeMode(col) in (
                    QHeaderView.Stretch, QHeaderView.ResizeToContents):
                continue
            needed = 0
            item = table.horizontalHeaderItem(col)
            if item is not None and item.text():
                # The sort indicator and the cell margins live in this
                # padding; measuring the text alone clips by a few pixels.
                needed = metrics.horizontalAdvance(item.text()) + padding + 16
            for row in range(table.rowCount()):
                widget = table.cellWidget(row, col)
                if widget is not None:
                    needed = max(needed, widget.sizeHint().width() + padding)
            if needed and table.columnWidth(col) < needed:
                table.setColumnWidth(col, int(needed))
    except Exception:
        pass


def get_platform() -> str:
    """Return normalized platform name."""
    system = platform.system().lower()
    if system == "darwin":
        return "macos"
    return system  # 'windows' or 'linux'


def get_default_venv_base_dir() -> Path:
    """Return the default base directory for virtual environments."""
    system = get_platform()
    if system == "windows":
        return Path("C:/venv")
    elif system == "macos":
        return Path.home() / "venv"
    else:  # linux
        return Path.home() / "venv"


def panel_env_label(owner) -> str:
    """The project label the package panel is showing, or "".

    B149. `_explicit_env_label` lives on the PackagePanel, not on MainWindow,
    so the banners written from the window have to reach through to it. One
    function rather than the same getattr chain at six call sites.
    """
    return getattr(getattr(owner, "package_panel", None),
                   "_explicit_env_label", "") or ""


def env_context(name: str, is_project: bool = False) -> str:
    """"(project: px_test)" or "(env: ml)" for a command banner.

    B148d (Bayram: "Project olacak!!! env: degil!!!"). Ten call sites wrote
    `f"... (env: {name})"` by hand, so every banner called a project an
    environment -- and named it after its directory, which for uv and pdm is
    `.venv`:

        COMMAND - Launch IPython (env: .venv)

    The header above already distinguishes the two ("Project:" against
    "Environment:", B45). The banners did not, because each one built its own
    string.

    Returns the parenthesised part only, so callers keep their own wording
    for what happened.
    """
    _n = str(name or "").strip()
    if not _n:
        return ""
    return f"({'project' if is_project else 'env'}: {_n})"


def poetry_env_display_name(dir_name: str) -> str:
    """`pppp` from `pppp-InEhWoJ9-py3.14`, or the name unchanged.

    B141. venv_manager derived this with `rsplit("-", 2)`, which breaks on
    the DOUBLE HYPHEN poetry sometimes produces:

        pppp-GwxGrfX--py3.14  ->  ['pppp-GwxGrfX', '', 'py3.14']

    so the table showed `pppp-GwxGrfX` while the same environment's sibling
    showed `pppp`. Measured against five real directory names from Bayram's
    machine: rsplit got two of them wrong, the pattern got all five right.

    The second thing rsplit got wrong was a directory that is not a poetry
    environment at all -- `tuhaf-bir-ad` became `tuhaf`. A name that does not
    match the shape is returned untouched, because cutting an unrelated
    folder's name is worse than leaving a long one.

    pip_manager._poetry_project_name already carried this pattern; this is
    the one place now, rather than a second copy that could drift.
    """
    import re as _re
    _m = _re.match(r"^(?P<n>.+)-[A-Za-z0-9_-]{8}-py\d+\.\d+$", dir_name or "")
    return _m.group("n") if _m else (dir_name or "")


def icon_search_roots(start=None) -> list:
    """Prefixes an installed icon could sit under, most trustworthy first.

    B185. `sys.prefix` is not where pip put the files.

    MEASURED on Bayram's Debian test machine, VenvStudio 1.6.104 installed
    with `sudo pip install venvstudio`:

        package          /usr/local/lib/python3.13/dist-packages
        data-files       /usr/local/share/...
        sys.prefix       /usr
        searched         /usr/share/...          <- nothing there

    Debian and Ubuntu send a root pip install to /usr/local while leaving
    sys.prefix at /usr, so asking the interpreter where it lives answers a
    different question from "where was this package installed". The icon was
    on disk the whole time; the RECORD listed it and `ls` found it.

    So the first root is derived from this file's own path: walk up from
    .../dist-packages/src/utils/platform_utils.py until a directory with a
    share/ beside it appears, which is the prefix the package was actually
    installed into. That works for /usr/local, for a venv, for pipx and for
    --user without knowing which of them is in play.

    `start` exists for testing: it stands in for __file__ so a synthetic
    install tree can be walked without installing anything.
    """
    import sys as _sys
    from pathlib import Path as _P

    _roots = []

    def _add(_p):
        try:
            _p = _P(_p).resolve()
        except Exception:
            return
        if _p not in _roots:
            _roots.append(_p)

    # 1. Where this package actually sits. This is the one that fixes B185.
    try:
        for _anc in _P(start or __file__).resolve().parents:
            if (_anc / "share").is_dir():
                _add(_anc)
    except Exception:
        pass

    # 2. What the interpreter thinks. Correct for a venv, and for Windows,
    #    where pip and the interpreter agree about the prefix.
    _add(_sys.prefix)
    _add(getattr(_sys, "exec_prefix", _sys.prefix))

    # 3. site's view, which on some distributions lists /usr/local too, and
    #    the per-user base that `pip install --user` writes to.
    try:
        import site as _site
        for _p in getattr(_site, "PREFIXES", ()) or ():
            _add(_p)
        _add(_site.getuserbase())
    except Exception:
        pass

    return _roots


def find_app_icon_sizes(ext: str = ".png") -> dict:
    """Every hicolor size this installation shipped: {48: path, 128: path, ...}.

    B253 (the open half of B186). find_app_icon() answers "give me ONE icon",
    which is the right question for a window icon and the wrong one for
    installing into an icon theme. A theme picks the size it wants; handing it
    a single 512x512 file and hoping is what left the icon on disk and
    invisible on MATE -- MEASURED on CachyOS, ~/.local/share/icons/hicolor/
    contained 512x512/apps/venvstudio.png and nothing else.

    Roots are searched in order and the first root that has a given size wins,
    so a venv install does not get a stray size from /usr. Returns {} when the
    package shipped no hicolor tree at all, and the caller then falls back to
    the single-file path.
    """
    from pathlib import Path as _P
    _n = f"icon{ext}"
    _out = {}

    def _collect(_hicolor):
        try:
            _dirs = [_d for _d in _hicolor.iterdir() if _d.is_dir()]
        except OSError:
            return
        for _d in _dirs:
            _w = _d.name.split("x")[0]
            if not _w.isdigit():
                continue
            _size = int(_w)
            if _size in _out:
                continue
            _f = _d / "apps" / _n
            try:
                if _f.is_file():
                    _out[_size] = str(_f)
            except OSError:
                continue

    for _root in icon_search_roots():
        _collect(_P(_root) / "share" / "icons" / "hicolor")

    # A source checkout, for development: assets/icons/<size>x<size>/icon.png
    # is laid out the same way on purpose, so this function and data-files
    # read one structure rather than two.
    if not _out:
        _here = _P(__file__).resolve()
        for _a in (_here.parent.parent.parent / "assets" / "icons",
                   _here.parent.parent / "assets" / "icons"):
            if _out:
                break
            # The checkout has no apps/ level: assets/icons/48x48/icon.png
            try:
                _dirs = sorted(_a.iterdir()) if _a.is_dir() else ()
            except OSError:
                continue
            for _d in _dirs:
                _w = _d.name.split("x")[0]
                if not (_d.is_dir() and _w.isdigit()):
                    continue
                _f = _d / _n
                try:
                    if _f.is_file():
                        _out.setdefault(int(_w), str(_f))
                except OSError:
                    continue

    return _out


def find_app_icon(ext: str = ".png") -> str:
    """Where this installation's icon actually is, or "" (B132, B185).

    Returns "" rather than guessing. MEASURED (B132): the wheel shipped no
    image at all, because package-data paths resolve inside packages and
    assets/ sits at the repository root -- so the shortcut code fell back to
    using the ELF binary as an icon, which no desktop can render. Fixed in
    pyproject.toml with data-files; this is the other half.

    B185 widened the search: see icon_search_roots for why sys.prefix alone
    was the wrong question to ask. The hicolor sizes are globbed rather than
    pinned to 512x512, so an icon installed at any size is still found.

    Lives here, not in window_menu or main, because THREE places want it:
    the window icon, the taskbar icon and the .desktop file. src/main.py
    already carries a comment about being a partial copy of main.py and the
    bugs that caused.
    """
    from pathlib import Path as _P
    _here = _P(__file__).resolve()
    _n = f"icon{ext}"

    for _root in icon_search_roots():
        _share = _root / "share"
        _cands = [_share / "pixmaps" / _n]
        # Any installed size, largest first -- a desktop scales down better
        # than it scales up, and B186 left this icon at 512 alone.
        try:
            _sizes = sorted(
                (_d for _d in (_share / "icons" / "hicolor").iterdir()
                 if _d.is_dir()),
                key=lambda _d: int(_d.name.split("x")[0])
                if _d.name.split("x")[0].isdigit() else 0,
                reverse=True)
            _cands += [_d / "apps" / _n for _d in _sizes]
        except Exception:
            pass
        for _c in _cands:
            try:
                if _c.is_file():
                    return str(_c)
            except OSError:
                continue

    # A source checkout, for development.
    for _c in (_here.parent.parent.parent / "assets" / _n,
               _here.parent.parent / "assets" / _n):
        try:
            if _c.is_file():
                return str(_c)
        except OSError:
            continue

    # B185: say so. The old silence is half of why this took three sessions
    # to find -- _create_desktop_shortcut simply omitted the Icon= line and
    # wrote a shortcut that worked and had no picture.
    try:
        from src.utils.logger import get_logger as _gl
        _gl("venvstudio.platform").warning(
            "[Icon] no icon%s found; searched %s",
            ext, ", ".join(str(_r / "share") for _r in icon_search_roots()))
    except Exception:
        pass
    return ""


def externally_managed() -> bool:
    """True when this interpreter refuses `pip install` (PEP 668).

    Debian, Ubuntu, Fedora and Arch all ship the marker now. Telling
    someone on such a system to run `pip install PySide6` is telling them
    to run a command that will be refused, which is worse than saying
    nothing -- they conclude the application is broken.
    """
    import sys as _sys
    import sysconfig as _sc
    from pathlib import Path as _P
    for _key in ("stdlib", "platstdlib", "purelib"):
        try:
            _d = _sc.get_paths().get(_key)
            if _d and (_P(_d) / "EXTERNALLY-MANAGED").is_file():
                return True
        except Exception:
            continue
    try:
        if (_P(_sys.prefix) / "EXTERNALLY-MANAGED").is_file():
            return True
    except Exception:
        pass
    return False


def qt_missing_help(exc=None) -> str:
    """What to actually DO when the GUI cannot start for want of PySide6.

    B40. `pip install venvstudio` can leave a machine where the command
    runs and no window appears. The two realistic causes are both at
    install time: no PySide6 wheel for that Python (3.14 at the moment),
    or PEP 668 refusing the install on Linux.

    Both entry points used to answer this badly. src/main.py said "Make
    sure PySide6 is installed: pip install PySide6" -- a command an
    externally-managed system refuses, leaving the reader stuck on a
    sentence that cannot be followed. main.py printed a traceback.

    Returned as text rather than printed, because the two callers and any
    future one should say the SAME thing. This file is where shared
    helpers live for exactly that reason -- see the N92 note on
    setup_application_font, which was duplicated and reached nobody who
    had used pip.

    Qt-free on purpose: it has to run on a machine where importing Qt is
    the thing that just failed.
    """
    import shutil as _sh
    import sys as _sys

    _py = f"{_sys.version_info.major}.{_sys.version_info.minor}"
    _lines = [
        "VenvStudio could not start: PySide6 is missing.",
        "",
        f"PySide6 is the GUI toolkit. This is Python {_py} at {_sys.executable}.",
        "",
    ]
    if exc is not None:
        _lines += [f"    {type(exc).__name__}: {exc}", ""]

    # pipx first when it is there: it is the right way to install a GUI
    # application, it sidesteps PEP 668 entirely, and it does not touch
    # the system Python.
    if _sh.which("pipx"):
        _lines += [
            "Recommended -- pipx is already installed:",
            "    pipx install venvstudio",
            "",
        ]

    if externally_managed():
        _lines += [
            "This Python is externally managed (PEP 668), so a plain",
            "`pip install` into it will be refused. Pick one:",
            "",
            "    pipx install venvstudio          (installs it properly, on its own)",
            f"    {_sys.executable} -m pip install --user PySide6",
            f"    {_sys.executable} -m pip install --break-system-packages PySide6",
            "",
            "Your distribution may also package it:",
            "    apt install python3-pyside6    /    dnf install python3-pyside6",
            "    pacman -S pyside6",
            "",
        ]
    else:
        _lines += [
            "Install it with:",
            f"    {_sys.executable} -m pip install PySide6",
            "",
        ]

    _lines += [
        f"If pip reports that no PySide6 wheel exists for Python {_py},",
        "that version is newer than PySide6 supports. Installing VenvStudio",
        "under an older Python is the way round it.",
        "",
        "The command line works without the GUI, and without PySide6:",
        "    vs list        vs packages ENV        vs --help",
    ]
    return "\n".join(_lines)


def browse_start_dir(path: str) -> str:
    """A directory QFileDialog will actually honour as a starting point.

    B138 (Bayram: Settings shows ~/.venvstudio/pkg-cache but Browse opens
    somewhere else entirely). The path was passed correctly -- it simply did
    not EXIST yet. QFileDialog silently ignores a starting directory that is
    not there and falls back to whatever it used last, which looks like the
    setting being ignored.

    Measured on his machine: ~/.venvstudio had never been created, because
    the shared cache is only made when it is first used.

    Walks up to the nearest directory that does exist, so a cache path of
    ~/.venvstudio/pkg-cache opens at the home directory rather than at the
    last folder someone happened to visit.
    """
    from pathlib import Path as _P
    _s = (path or "").strip()
    if not _s:
        return str(_P.home())
    try:
        _p = _P(_s).expanduser()
    except Exception:
        return str(_P.home())
    for _cand in [_p] + list(_p.parents):
        try:
            if _cand.is_dir():
                return str(_cand)
        except OSError:
            break
    return str(_P.home())


def get_config_dir() -> Path:
    """Return the platform-appropriate config directory."""
    system = get_platform()
    if system == "windows":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif system == "macos":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    config_dir = base / "VenvStudio"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def env_root(venv_path) -> Path:
    """The directory that holds bin/ or Scripts/.

    B301. For most environments that is the environment. PDM and pixi keep
    theirs INSIDE the project -- .venv and .pixi/envs/default -- and were
    asked for project/bin/python, which does not exist: `vs doctor` called a
    working PDM environment broken, the Installed tab was empty, and running
    or launching anything in it failed.
    """
    path = Path(venv_path)
    if (path / "pyvenv.cfg").is_file() or (path / "conda-meta").is_dir():
        return path
    for inner in (path / ".venv", path / ".pixi" / "envs" / "default"):
        if (inner / "pyvenv.cfg").is_file() or (inner / "conda-meta").is_dir():
            return inner
    return path


def get_python_executable(venv_path: Path) -> Path:
    """Return the python executable path inside a venv."""
    import sys as _sys, json as _json
    marker = venv_path / ".venvstudio_env"
    if marker.exists():
        try:
            with open(marker, encoding="utf-8") as _f:
                _data = _json.load(_f)
            _type = _data.get("type", "")
            if _type == "pipx":
                _py = _data.get("python_path", "")
                if _py and Path(_py).exists():
                    return Path(_py)
                return Path(_sys.executable)
            if _type == "poetry":
                _pvenv = _data.get("poetry_venv_path", "")
                if _pvenv and Path(_pvenv).exists():
                    _scripts = "Scripts" if get_platform() == "windows" else "bin"
                    _exe = "python.exe" if get_platform() == "windows" else "python"
                    return Path(_pvenv) / _scripts / _exe
            if _type == "pixi" and env_root(venv_path) == Path(venv_path):
                # Pixi stores the python inside its own cache, not under venv_path.
                # Ask pixi where it put python for this project directory.
                # Cache result in marker to avoid repeated subprocess calls.
                _py_cached = _data.get("python_path", "")
                if _py_cached and Path(_py_cached).exists():
                    return Path(_py_cached)
                try:
                    import subprocess as _sp
                    _pixi_bin = __import__("shutil").which("pixi") or \
                        str(Path.home() / ".pixi" / "bin" / "pixi")
                    _r = _sp.run(
                        [_pixi_bin, "run", "which", "python"]
                        if get_platform() != "windows" else
                        [_pixi_bin, "run", "where", "python"],
                        cwd=str(venv_path),
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10
                    )
                    _found = (_r.stdout or "").strip().splitlines()
                    for _line in _found:
                        _line = _line.strip()
                        if _line and Path(_line).exists():
                            # Cache in marker so next call is instant
                            try:
                                _data["python_path"] = _line
                                with open(marker, "w", encoding="utf-8") as _wf:
                                    _json.dump(_data, _wf, indent=2)
                            except Exception:
                                pass
                            return Path(_line)
                except Exception:
                    pass
                # Fallback: system python
                return Path(_sys.executable)
        except Exception:
            pass
    venv_path = env_root(venv_path)
    if get_platform() == "windows":
        # conda envs put python.exe at the ROOT, not under Scripts\\.
        # Probing Scripts\\python.exe (which doesn't exist) caused
        # "[WinError 2] cannot find the file specified" when installing
        # pip apps (e.g. Gradio) into a conda env.
        _root_py = venv_path / "python.exe"
        _scripts_py = venv_path / "Scripts" / "python.exe"
        if _root_py.exists() and not _scripts_py.exists():
            return _root_py
        return _scripts_py
    return venv_path / "bin" / "python"


def get_pip_executable(venv_path: Path) -> Path:
    """Return the pip executable path inside a venv."""
    import sys as _sys, json as _json
    marker = venv_path / ".venvstudio_env"
    if marker.exists():
        try:
            with open(marker, encoding="utf-8") as _f:
                _data = _json.load(_f)
            _type = _data.get("type", "")
            if _type == "pipx":
                _py = _data.get("python_path", "") or _sys.executable
                _py_path = Path(_py)
                if get_platform() == "windows":
                    _pip = _py_path.parent / "Scripts" / "pip.exe"
                else:
                    _pip = _py_path.parent / "pip"
                if _pip.exists():
                    return _pip
                return _py_path.parent / ("Scripts/pip.exe" if get_platform() == "windows" else "pip")
            if _type == "poetry":
                _pvenv = _data.get("poetry_venv_path", "")
                if _pvenv and Path(_pvenv).exists():
                    _scripts = "Scripts" if get_platform() == "windows" else "bin"
                    _exe = "pip.exe" if get_platform() == "windows" else "pip"
                    return Path(_pvenv) / _scripts / _exe
        except Exception:
            pass
    venv_path = env_root(venv_path)
    if get_platform() == "windows":
        # conda: pip.exe (if present) sits in Scripts\\, but python is at root.
        _scripts_pip = venv_path / "Scripts" / "pip.exe"
        if _scripts_pip.exists():
            return _scripts_pip
        return _scripts_pip  # caller uses python -m pip when missing
    return venv_path / "bin" / "pip"

def get_pipx_executable() -> Optional[str]:
    """Find pipx executable — prefer direct binary, fallback sys.executable -m pipx."""
    import shutil, sys, os
    is_win = get_platform() == "windows"
    # 1. Direct binary in PATH
    found = shutil.which("pipx")
    if found:
        return found
    # 2. User local bin (~/.local/bin/pipx or %USERPROFILE%\.local\bin\pipx.exe)
    _bin_name = "pipx.exe" if is_win else "pipx"
    user_local = os.path.join(os.path.expanduser("~"), ".local", "bin", _bin_name)
    if os.path.isfile(user_local):
        return user_local
    # 3. AppData\Roaming\Python scripts (Windows pip install --user pipx)
    if is_win:
        appdata = os.environ.get("APPDATA", "")
        for py_ver in ("Python313", "Python312", "Python311", "Python314", "Python310"):
            candidate = os.path.join(appdata, "Python", py_ver, "Scripts", "pipx.exe")
            if os.path.isfile(candidate):
                return candidate
    # 4. Python Scripts dir next to sys.executable
    scripts = os.path.join(os.path.dirname(sys.executable),
                           "Scripts" if is_win else "bin",
                           "pipx.exe" if is_win else "pipx")
    if os.path.isfile(scripts):
        return scripts
    # 5. Check if pipx is available as a module (python3 -m pipx)
    try:
        import subprocess
        r = subprocess.run([sys.executable, "-m", "pipx", "--version"],
                           **subprocess_args(capture_output=True, text=True, timeout=5))
        if r.returncode == 0:
            return sys.executable  # caller should use [exe, "-m", "pipx", ...]
    except Exception:
        pass
    return None


def get_pipx_cmd() -> list:
    """Return the command list to invoke pipx.
    Returns ['pipx'] if binary found, or [sys.executable, '-m', 'pipx'] as fallback.
    """
    import sys as _sys
    exe = get_pipx_executable()
    if exe is None:
        return []
    # If exe == sys.executable, pipx is only available as a module
    import os as _os
    if _os.path.normpath(exe) == _os.path.normpath(_sys.executable):
        return [exe, "-m", "pipx"]
    return [exe]


def get_configured_terminal() -> str:
    """The terminal the user chose in Settings, or "" if they chose none.

    B62 (Bayram, 2026-09-05: "Open terminal'i standard bir hale getirelim!
    Bir tip terminal tipi acilsin sadece ve settings altinda var!!!!").

    The setting existed and open_terminal_at accepted it -- as a PARAMETER,
    which meant every caller had to remember to pass it, and three of the five
    did not:

        env_list.py:969        passes it
        package_panel.py:854   passes it
        window_menu.py:209     does NOT
        window_menu.py:843     does NOT
        projects_page.py:1841  does NOT

    So the same user got their chosen terminal from the Environments and
    Packages pages and whatever auto-detection found first from the menu and
    the Projects page -- which is exactly the inconsistency he reported. A
    default that each caller must opt into is not a default. Reading it here
    means a caller can still override it deliberately, but cannot forget it
    by accident, and a sixth caller inherits the behaviour for free.

    B76 (Bayram, 2026-09-07: "Neden poetry'yi open terminal yaptigimizda cmd
    acilirken venv'i open terminal dedigimizde powershell'i aciyor. Ya
    arkadasim zaten ayarlar altinda default terminal yok?????????").

    THE SETTING WAS NEVER READ BY ANYONE. Settings writes the key
    `default_terminal` (settings_advanced.py) while every reader asked for
    `terminal_type` -- env_list.py, package_panel.py, and this function as it
    was first written for B62. Two different names, so the read always came
    back empty and each path fell through to its own auto-detection, which is
    exactly why one route opened cmd and another opened PowerShell. B62 made
    the callers ask; they were asking the wrong drawer.

    `default_terminal` wins because that is the name already sitting in every
    existing user's config. `terminal_type` is still read afterwards so that
    anyone who set it by some other route is not silently reset; it can go
    once no config carries it.

    The values line up, and that was checked rather than assumed: Settings
    stores "powershell", "pwsh", "cmd", "wt", "git-bash", "terminal",
    "iterm2", "default", and open_terminal_at branches on those same strings.

    Same lazy import as _get_config_path_override above, for the same reason:
    platform_utils is imported very early in startup.
    """
    try:
        from src.core.config_manager import ConfigManager as _CM
        _cfg = _CM()
        # A MISSING key means "never configured" -> fall back to the legacy
        # name. An EMPTY one means the user unticked the box and asked for
        # auto-detection, and that must not be overridden by a stale value
        # under the old name. `or` alone could not tell those two apart.
        _sentinel = object()
        _v = _cfg.get("default_terminal", _sentinel)
        if _v is _sentinel:
            _v = _cfg.get("terminal_type", "")
        return _v or ""
    except Exception:
        return ""


def _get_config_path_override(key_enabled: str, key_path: str) -> Optional[str]:
    """Return a user-configured path override from VenvStudio config, or None.

    Reads config only when the matching ``key_enabled`` flag is True and the
    stored path is non-empty. Importing config_manager here (inside the
    function) avoids a circular import because platform_utils is imported very
    early in the startup sequence.
    """
    try:
        from src.core.config_manager import ConfigManager as _CM
        _cfg = _CM()
        if _cfg.get(key_enabled, False) and _cfg.get(key_path, ""):
            _p = _cfg.get(key_path, "")
            if _p:
                return _p
    except Exception:
        pass
    return None


# The Settings → Package Manager Custom Paths rows used to hard-code POSIX
# strings ("~/.cache/pypoetry/virtualenvs (platform default)") as their
# placeholders, so a Windows user was told to look in a directory that does
# not exist on Windows -- while the code below already knew the right answer.
# These three helpers exist so the UI can show the real default WITHOUT
# consulting the user's override, which is what a "(platform default)" hint
# has to mean. (Bayram, 2026-08-19.)
def get_default_poetry_venvs_path() -> str:
    """Poetry's own default virtualenvs directory for this platform."""
    import sys as _sys, os as _os
    if _sys.platform == "win32":
        return str(
            Path(_os.environ.get("LOCALAPPDATA", _os.environ.get("APPDATA", "")))
            / "pypoetry" / "Cache" / "virtualenvs"
        )
    elif _sys.platform == "darwin":
        return str(Path.home() / "Library" / "Caches" / "pypoetry" / "virtualenvs")
    return str(Path.home() / ".cache" / "pypoetry" / "virtualenvs")


def get_default_pipx_home() -> str:
    """pipx's own default home directory for this platform."""
    import sys as _sys, os as _os
    if _sys.platform == "win32":
        return str(Path(_os.environ.get("LOCALAPPDATA",
                                        _os.environ.get("APPDATA", ""))) / "pipx")
    elif _sys.platform == "darwin":
        return str(Path.home() / ".local" / "pipx")
    return str(Path.home() / ".local" / "share" / "pipx")


def get_default_conda_envs_dir() -> str:
    """micromamba's own default envs directory for this platform."""
    import sys as _sys, os as _os
    if _sys.platform == "win32":
        return str(Path(_os.environ.get("APPDATA", "")) / "mamba" / "envs")
    return str(Path.home() / ".local" / "share" / "mamba" / "envs")


def get_poetry_venvs_path() -> Optional[str]:
    """Return the poetry virtualenvs directory.

    Returns the user-configured override (Settings → Paths → Poetry virtualenvs)
    when enabled, otherwise falls back to the platform default that poetry uses.
    """
    override = _get_config_path_override(
        "poetry_venvs_path_enabled", "poetry_venvs_path"
    )
    if override:
        return override
    return get_default_poetry_venvs_path()


def get_conda_envs_dir() -> Optional[str]:
    """Return the conda/micromamba envs directory override, or None (use default)."""
    return _get_config_path_override("conda_envs_dir_enabled", "conda_envs_dir")


_PIPX_HOME_CACHE = []          # B212: one slot; [] = not looked yet


def _pipx_home_candidates():
    """Where pipx keeps its venvs, in the order pipx itself would pick.

    B212. This list used to hold ~/pipx and ~/.local/pipx, which is where
    pipx put things BEFORE 1.5. Since then the default on Linux and macOS
    is $XDG_DATA_HOME/pipx, i.e. ~/.local/share/pipx -- and that is where
    Bayram's own pipx lives. The list therefore missed on exactly the
    machines it was written for, every launch fell through to asking pipx
    itself, and that subprocess is what the startup was waiting on.
    """
    import os
    _home = os.path.expanduser("~")
    _xdg = os.environ.get("XDG_DATA_HOME") or os.path.join(_home, ".local", "share")
    _local = os.environ.get("LOCALAPPDATA", "")
    _roaming = os.environ.get("APPDATA", "")
    _out = [
        os.path.join(_xdg, "pipx"),                     # pipx >= 1.5, POSIX
        os.path.join(_local, "pipx") if _local else "",  # pipx >= 1.5, Windows
        os.path.join(_home, ".local", "pipx"),          # pipx < 1.5, POSIX
        os.path.join(_home, "pipx"),                    # pipx < 1.5
        os.path.join(_roaming, "pipx") if _roaming else "",
    ]
    return [p for p in _out if p]


def get_pipx_home() -> Optional[str]:
    """Find pipx home directory (where venvs are stored).

    B212 (2026-12-02). MEASURED with cProfile on a folder of eight
    environments, VenvStudio v1.6.115:

        list_venvs_fast   1305 ms
          get_pipx_home   1264 ms   <- one call
          get_venv_size     26 ms   <- all eight
          package counts     6 ms   <- all eight

    After B205 made the per-environment work nearly free, this single call
    was the whole of the startup scan. It was spending that time on
    `pipx environment --value PIPX_HOME`, a Python program started to
    report a directory path -- and the reason it had to ask is the stale
    candidate list described in _pipx_home_candidates.

    Two changes. The candidates are now correct and are checked BEFORE
    anything is started, so an ordinary machine answers from a single
    os.path.isdir. And the answer is remembered: it cannot change while
    the program runs, yet six call sites were each paying for it.

    pipx is still asked, but only when the disk gave no answer -- a
    PIPX_HOME set somewhere this cannot see. That is the case the
    subprocess was always for.
    """
    import subprocess, os, sys
    if _PIPX_HOME_CACHE:
        return _PIPX_HOME_CACHE[0]

    def _remember(value):
        _PIPX_HOME_CACHE.append(value)
        return value

    # 0. VenvStudio config override (Settings → Paths → Pipx home)
    _override = _get_config_path_override("pipx_home_enabled", "pipx_home")
    if _override:
        return _remember(_override)
    # 1. Env var override
    env_home = os.environ.get("PIPX_HOME")
    if env_home and os.path.isdir(env_home):
        return _remember(env_home)
    # 2. The usual places. Free, and right on almost every machine.
    for candidate in _pipx_home_candidates():
        if os.path.isdir(os.path.join(candidate, "venvs")):
            return _remember(candidate)
    # 3. Only now ask pipx, for a home none of the above knows about.
    pipx_exe = get_pipx_executable()
    if pipx_exe:
        try:
            r = subprocess.run(
                [pipx_exe, "environment", "--value", "PIPX_HOME"],
                **subprocess_args(capture_output=True, text=True, timeout=10)
            )
            if r.returncode == 0 and r.stdout.strip():
                p = os.path.expanduser(r.stdout.strip())
                if os.path.isdir(p):
                    return _remember(p)
        except Exception:
            pass
    # 4. A home that exists but holds no venvs yet still counts: pipx
    #    creates venvs/ on first install, and ensure_pipx_env wants the
    #    directory before that happens.
    for candidate in _pipx_home_candidates():
        if os.path.isdir(candidate):
            return _remember(candidate)
    return _remember(None)


def invalidate_pipx_home_cache():
    """Forget the remembered pipx home.

    B212: called when the user changes the Pipx home override in Settings,
    which is the one thing that can make the answer wrong mid-session.
    """
    _PIPX_HOME_CACHE.clear()


def list_pipx_apps(pipx_home) -> list:
    """List (app_name, venv_path) for pipx-installed apps under
    pipx_home/venvs/*. A pipx home is a container of many independently
    activatable venvs, not one env itself, so terminal activation needs to
    know WHICH app's venv to enter -- this is how the caller finds out
    what's available. Only entries with a real activate script are kept."""
    import os
    apps = []
    try:
        venvs_dir = os.path.join(str(pipx_home), "venvs")
        if not os.path.isdir(venvs_dir):
            return apps
        _win = get_platform() == "windows"
        for name in sorted(os.listdir(venvs_dir)):
            venv_path = os.path.join(venvs_dir, name)
            activate = os.path.join(
                venv_path, "Scripts" if _win else "bin",
                "activate.bat" if _win else "activate")
            if os.path.isfile(activate):
                apps.append((name, venv_path))
    except Exception:
        pass
    return apps


def get_activate_command(venv_path: Path) -> str:
    """Return the activation command for a venv (for display purposes)."""
    system = get_platform()
    venv_path = env_root(venv_path)
    if system == "windows":
        return str(venv_path / "Scripts" / "activate.bat")
    import shlex
    return f"source {shlex.quote(str(venv_path / 'bin' / 'activate'))}"


_PY_VER_CACHE = None


def _python_version_stamp(exe_path) -> str:
    """Size and mtime -- enough to notice an upgraded interpreter."""
    try:
        st = os.stat(exe_path)
        return f"{int(st.st_mtime)}:{st.st_size}"
    except OSError:
        return ""


def _python_version_from_cache(exe_path) -> str:
    """A previously recorded version for this exact executable, or ""."""
    global _PY_VER_CACHE
    if _PY_VER_CACHE is None:
        try:
            import json
            from pathlib import Path as _P
            with open(_P(get_config_dir()) / "python_versions.json",
                      "r", encoding="utf-8") as fh:
                _PY_VER_CACHE = json.load(fh)
            if not isinstance(_PY_VER_CACHE, dict):
                _PY_VER_CACHE = {}
        except Exception:
            _PY_VER_CACHE = {}

    _stamp = _python_version_stamp(exe_path)
    if not _stamp:
        return ""
    hit = _PY_VER_CACHE.get(os.path.normcase(os.path.abspath(exe_path)))
    if isinstance(hit, dict) and hit.get("stamp") == _stamp:
        return hit.get("version", "")
    return ""


def _python_version_to_cache(exe_path, version: str) -> None:
    """Record it. Best-effort: a failure costs one subprocess, nothing more."""
    global _PY_VER_CACHE
    _stamp = _python_version_stamp(exe_path)
    if not _stamp or not version:
        return
    if _PY_VER_CACHE is None:
        _PY_VER_CACHE = {}
    _PY_VER_CACHE[os.path.normcase(os.path.abspath(exe_path))] = {
        "stamp": _stamp, "version": version}
    try:
        import json
        from pathlib import Path as _P
        fp = _P(get_config_dir()) / "python_versions.json"
        fp.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(fp) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(_PY_VER_CACHE, fh, indent=1)
        os.replace(tmp, fp)
    except Exception:
        pass


def find_system_pythons() -> List[Tuple[str, str]]:
    """
    Find available Python installations on the system.
    Returns list of (version_string, executable_path) tuples.
    Searches PATH, Windows Registry, and known install directories.
    No version range limit — future-proof.
    """
    pythons = []
    seen_paths = set()

    # EXE/AppImage path — subprocess çağrısında bunlar tekrar başlatılmamalı
    _self_exe = os.path.normcase(os.path.normpath(sys.executable))

    def _try_add(exe_path: str):
        if not exe_path or not os.path.isfile(exe_path):
            return
        normalized = os.path.normcase(os.path.normpath(exe_path))
        if "windowsapps" in normalized:
            return
        # Kendimizi (EXE/AppImage) listeye ekleme
        if normalized == _self_exe:
            return
        if normalized in seen_paths:
            return
        seen_paths.add(normalized)

        # N87 (Bayram, 2026-09-01): ask each interpreter once, ever.
        #
        # This ran `<python> --version` for every Python on the machine every
        # time the list was wanted, and each one flashed up a console window
        # on his box. Deferring the scan in v1.6.69 moved the flashing rather
        # than removing it.
        #
        # A version only changes when the executable does, so the answer is
        # kept against the file's size and mtime. An upgraded or rebuilt
        # interpreter has a different mtime and is asked again.
        _cached = _python_version_from_cache(exe_path)
        if _cached:
            if _cached[0].isdigit():
                pythons.append((_cached, exe_path))
            return

        try:
            result = subprocess.run(
                [exe_path, "--version"],
                **subprocess_args(capture_output=True, text=True, timeout=5)
            )
            version = (result.stdout.strip() or result.stderr.strip()).replace("Python ", "")
            if version and version[0].isdigit():
                pythons.append((version, exe_path))
                _python_version_to_cache(exe_path, version)
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass

    # 1) PATH'deki python / python3 komutları
    # NOT: Windows EXE (PyInstaller frozen) içinde shutil.which("python") EXE'nin
    # kendisini döndürebilir — bu durumda PATH aramasını atla
    if not (os.name == "nt" and getattr(sys, "frozen", False)):
        for candidate in ["python", "python3"]:
            exe = shutil.which(candidate)
            if exe:
                _try_add(exe)

    # 2) Windows: Registry + bilinen kurulum dizinleri
    if os.name == "nt":
        try:
            import winreg
            for hive in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
                for reg_path in [
                    r"SOFTWARE\Python\PythonCore",
                    r"SOFTWARE\WOW6432Node\Python\PythonCore",
                ]:
                    try:
                        with winreg.OpenKey(hive, reg_path) as key:
                            i = 0
                            while True:
                                try:
                                    ver = winreg.EnumKey(key, i)
                                    i += 1
                                    with winreg.OpenKey(key, ver + r"\InstallPath") as ip:
                                        install_dir = winreg.QueryValue(ip, None)
                                        exe = os.path.join(install_dir.rstrip("\\"), "python.exe")
                                        _try_add(exe)
                                except OSError:
                                    break
                    except OSError:
                        continue
        except ImportError:
            pass

        # Bilinen Windows kurulum dizinleri
        search_roots = [
            os.environ.get("PROGRAMFILES", r"C:\Program Files"),
            os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
            os.environ.get("LOCALAPPDATA", ""),
            os.path.expanduser("~"),
        ]
        for root in search_roots:
            if not root or not os.path.isdir(root):
                continue
            try:
                for entry in os.scandir(root):
                    if entry.is_dir() and entry.name.lower().startswith("python"):
                        exe = os.path.join(entry.path, "python.exe")
                        _try_add(exe)
            except PermissionError:
                continue

    # 3) Linux/macOS: /usr/bin, /usr/local/bin, pyenv, .local/bin
    else:
        search_dirs = [
            "/usr/bin", "/usr/local/bin", "/opt/homebrew/bin",
            os.path.expanduser("~/.local/bin"),
            os.path.expanduser("~/.pyenv/shims"),
        ]
        for d in search_dirs:
            if not os.path.isdir(d):
                continue
            try:
                for entry in os.scandir(d):
                    # "python3.13-config" and "python-argcomplete-..." are
                    # not interpreters, and were started one by one.
                    if (re.fullmatch(r"python(\d+(\.\d+)*t?)?", entry.name)
                            and entry.is_file()):
                        _try_add(entry.path)
            except PermissionError:
                continue

    def _ver_key(v):
        try:
            return tuple(int(x) for x in v[0].split("."))
        except Exception:
            return (0,)
    pythons.sort(key=_ver_key, reverse=True)
    return pythons
# B142. What open_terminal_at actually ran, so the Command Reference panel
# can show it instead of an invented example.
#
# Recorded rather than re-derived: the activation line differs by platform,
# by terminal and by environment type, and there are already six branches
# producing it. A seventh that only builds a string to display would drift
# from the six that matter -- which is the failure this codebase produces
# most often.
_LAST_TERMINAL_CMD: str = ""


def last_terminal_command() -> str:
    """The command the most recent open_terminal_at launched, or ""."""
    return _LAST_TERMINAL_CMD


def env_python_version(env: Path) -> str:
    """"3.13.18" of an environment, read and not asked.

    pyvenv.cfg has it (venv writes `version`, uv and virtualenv
    `version_info`). The interpreter is started only when the file does not
    say, because this runs on every click in the environment list.
    """
    env = Path(env)
    try:
        for line in (env / "pyvenv.cfg").read_text(
                encoding="utf-8", errors="replace").splitlines():
            key, _, value = line.partition("=")
            if key.strip() in ("version", "version_info"):
                found = re.match(r"\s*(\d+\.\d+(?:\.\d+)?)", value)
                if found:
                    return found.group(1)
    except OSError:
        pass
    exe = get_python_executable(env)
    if not exe or not Path(exe).is_file():
        return ""
    try:
        done = subprocess.run([str(exe), "--version"], **subprocess_args(
            capture_output=True, text=True, timeout=5))
        return (done.stdout.strip() or done.stderr.strip()).replace("Python ", "")
    except Exception:
        return ""


def host_python() -> str:
    """A Python to run `-m something` with.

    Not sys.executable: in the .exe and the AppImage that is VenvStudio, and
    every `[sys.executable, "-m", "pip", ...]` started the whole application
    again, which unpacked itself, did not know the command and gave up
    (B319). "python3" when there is none, so the caller gets the
    FileNotFoundError it already handles.
    """
    if not getattr(sys, "frozen", False):
        return sys.executable
    for name in ("python3", "python"):
        exe = shutil.which(name)
        if exe and "windowsapps" not in exe.lower():
            return exe
    if os.name == "nt":
        for name in ("py",):
            exe = shutil.which(name)
            if exe:
                return exe
    return "python3"


def open_terminal_at(path: Path, terminal_type: str = "",
                     env_type: str = "venv", run_after: str = "") -> bool:
    """Open a terminal/console at the given path.
    
    env_type:
      "venv"         → activate the Python venv (Scripts/activate.bat etc.)
      "conda"        → micromamba activate <path>
      "system_tools" → just cd into the folder, no activation
    """
    global _LAST_TERMINAL_CMD
    # Callers hand us whatever they have -- a Path, a str from a config file,
    # a str read out of a marker. Everything below composes paths with `/`, so
    # a str argument blew up with
    #     TypeError: unsupported operand type(s) for /: 'str' and 'str'
    # and, because the whole body sits in a try/except that only LOGS, the
    # window silently did nothing while the status bar cheerfully reported
    # "Running 'poetry show'..." (Bayram, 2026-08-22). Normalise once, here.
    path = Path(path)
    # B62: no terminal named by the caller means "use the one the user chose",
    # not "guess". Only an explicit argument overrides the setting.
    if not terminal_type:
        terminal_type = get_configured_terminal()
    system = get_platform()

    # ── Build activation command based on env_type ────────────────────────
    def _find_git_bash() -> Optional[str]:
        """Git Bash's bash.exe -- NOT whatever `bash` resolves to.

        B87 (Bayram, 2026-09-08: "git bash calismadi"). shutil.which("bash")
        on his machine returns

            C:\\Users\\...\\AppData\\Local\\Microsoft\\WindowsApps\\bash.exe

        which is the WSL launcher stub, not Git Bash. Running it opens WSL or
        prints an install prompt, and the activation written for Git Bash
        means nothing there. Git Bash is at C:\\Program Files\\Git\\bin\\bash.exe
        and was present all along.

        This is the same trap v1.6.58 hit with the WindowsApps alias for
        powershell during the pixi install. WindowsApps entries are execution
        aliases, on PATH ahead of real programs, and which() cannot tell the
        difference -- so the known install locations are checked FIRST and
        that directory is refused outright.
        """
        import os as _o
        _cands = []
        for _root in (_o.environ.get("ProgramFiles", r"C:\Program Files"),
                      _o.environ.get("ProgramFiles(x86)", ""),
                      _o.environ.get("LOCALAPPDATA", "")):
            if not _root:
                continue
            _cands += [Path(_root) / "Git" / "bin" / "bash.exe",
                       Path(_root) / "Git" / "usr" / "bin" / "bash.exe",
                       Path(_root) / "Programs" / "Git" / "bin" / "bash.exe"]
        for _c in _cands:
            try:
                if _c.is_file():
                    return str(_c)
            except OSError:
                pass
        _w = shutil.which("bash")
        # Refuse the alias: it is a stub for WSL, not a shell we can activate in.
        if _w and "windowsapps" not in _w.replace("/", "\\").lower():
            return _w
        return None

    def _wrap_windows(terminal_type: str, cd_dir, cmd_act: str = "",
                      ps_act: str = "", sh_act: str = "") -> str:
        """Wrap an ACTIVATION in the terminal the user chose.

        B85 (Bayram, 2026-09-07: "Birini powershell de aciyor digerini cmd
        de!!!!!"). Each env_type used to dispatch on terminal_type itself, and
        no two did it the same way. Measured across the six branches:

            conda           wt · git-bash · pwsh · powershell · (cmd default)
            poetry          wt · pwsh                      -> everything else cmd
            pipx/system     wt · git-bash                  -> everything else cmd
            hatch/pdm/pixi  wt · pwsh · powershell · git-bash
            venv/uv         cmd · pwsh · wt · powershell · git-bash

        So "Windows PowerShell" was honoured for a venv and ignored for a
        poetry env -- one screenshot, two terminals, one setting. Six copies
        of one decision, five of them incomplete.

        The two questions are separate and are now separated: WHICH SHELL is
        this function, WHAT TO RUN IN IT is the env_type's business. Adding a
        terminal is one edit here; adding an env type touches nothing here.

        THE CHOICE ALWAYS WINS. If an activation script is missing, the chosen
        terminal still opens -- unactivated -- rather than silently becoming
        cmd. Picking a shell and getting a different one is worse than picking
        a shell and having to activate by hand, and the old code did the
        former in five branches out of six.
        """
        _sep_cmd = f" && {cmd_act}" if cmd_act else ""
        _sep_ps = f"; {ps_act}" if ps_act else ""

        if terminal_type == "cmd":
            return f'start cmd /k "cd /d {cd_dir}{_sep_cmd}"'

        if terminal_type in ("powershell", "pwsh"):
            _exe = "powershell"
            if terminal_type == "pwsh":
                # pwsh is a separate install; falling back to powershell is
                # closer to what was asked for than dropping to cmd.
                _exe = "pwsh" if shutil.which("pwsh") else "powershell"
            return (f'start {_exe} -NoExit -Command '
                    f'"Set-Location \'{cd_dir}\'{_sep_ps}"')

        if terminal_type == "wt" and shutil.which("wt"):
            if ps_act:
                return (f'start wt -d "{cd_dir}" powershell -NoExit -Command '
                        f'"{ps_act}"')
            if cmd_act:
                return f'start wt -d "{cd_dir}" cmd /k "{cmd_act}"'
            return f'start wt -d "{cd_dir}"'

        if terminal_type == "git-bash" and _find_git_bash():
            _bash = _find_git_bash()
            _inner = f"cd '{cd_dir}'"
            if sh_act:
                _inner += f" && {sh_act}"
            return f'start "" "{_bash}" --login -c "{_inner} && exec bash"'

        # No explicit choice (or one whose program is not installed):
        # Windows Terminal, then PowerShell, then cmd.
        if shutil.which("wt"):
            if ps_act:
                return (f'start wt -d "{cd_dir}" powershell -NoExit -Command '
                        f'"{ps_act}"')
            if cmd_act:
                return f'start wt -d "{cd_dir}" cmd /k "{cmd_act}"'
            return f'start wt -d "{cd_dir}"'
        if ps_act:
            return (f'start powershell -NoExit -Command '
                    f'"Set-Location \'{cd_dir}\'{_sep_ps}"')
        return f'start cmd /k "cd /d {cd_dir}{_sep_cmd}"'

    def _make_cmd_windows(path: Path, terminal_type: str) -> str:
        if env_type in ("system_tools", "pipx"):
            # B85: no activation exists for these -- just the folder. The
            # terminal choice is still honoured, which it was not before:
            # anything other than wt or git-bash became cmd.
            return _wrap_windows(terminal_type, path)

        elif env_type == "conda":
            from src.core.micromamba_installer import get_micromamba_exe
            mamba = get_micromamba_exe()
            mamba_str = str(mamba) if mamba else "micromamba"
            # MAMBA_ROOT_PREFIX — use parent of the mamba executable or user home
            import os as _os
            mamba_root = _os.environ.get("MAMBA_ROOT_PREFIX", "")
            if not mamba_root and mamba:
                mamba_root = str(Path(mamba).parent.parent)
                if not mamba_root or mamba_root == ".":
                    mamba_root = str(Path.home() / "micromamba")
            if not mamba_root:
                mamba_root = str(Path.home() / "micromamba")

            # Find the mamba_hook.bat (installed by 'micromamba shell init --shell cmd.exe')
            # Default locations on Windows
            def _find_mamba_hook_bat() -> Optional[str]:
                candidates = [
                    Path(_os.environ.get("APPDATA", "")) / "mamba" / "condabin" / "mamba_hook.bat",
                    Path(_os.environ.get("LOCALAPPDATA", "")) / "mamba" / "condabin" / "mamba_hook.bat",
                    Path(mamba_root) / "condabin" / "mamba_hook.bat",
                    Path.home() / ".local" / "share" / "mamba" / "condabin" / "mamba_hook.bat",
                ]
                for c in candidates:
                    if c.exists():
                        return str(c)
                return None

            # Find Activate.ps1 for PowerShell hook (also installed by 'shell init')
            def _find_mamba_hook_ps1() -> Optional[str]:
                candidates = [
                    Path(_os.environ.get("APPDATA", "")) / "mamba" / "condabin" / "Conda.psm1",
                    Path(mamba_root) / "condabin" / "Conda.psm1",
                ]
                for c in candidates:
                    if c.exists():
                        return str(c.parent)  # parent dir of the module
                return None

            mamba_hook_bat = _find_mamba_hook_bat()

            # Ensure shell init has been run — if hook files missing, run init once
            if not mamba_hook_bat:
                try:
                    subprocess.run(
                        [mamba_str, "shell", "init", "--shell", "cmd.exe",
                         "--root-prefix", mamba_root],
                        **subprocess_args(capture_output=True, text=True, timeout=30),
                    )
                    mamba_hook_bat = _find_mamba_hook_bat()
                except Exception:
                    pass
                try:
                    subprocess.run(
                        [mamba_str, "shell", "init", "--shell", "powershell",
                         "--root-prefix", mamba_root],
                        **subprocess_args(capture_output=True, text=True, timeout=30),
                    )
                except Exception:
                    pass

            # cmd.exe activation: set MAMBA_ROOT_PREFIX, CALL mamba_hook.bat, activate
            if mamba_hook_bat:
                cmd_activate = (
                    f'set "MAMBA_ROOT_PREFIX={mamba_root}" '
                    f'&& CALL "{mamba_hook_bat}" '
                    f'&& micromamba activate "{path}"'
                )
            else:
                # Fallback: run shell directly inside the env (no activation prompt, but paths work)
                cmd_activate = f'"{mamba_str}" run -p "{path}" cmd /k'

            # PowerShell activation: the init creates a profile hook; we just need to activate.
            # Try loading Conda.psm1 if present, otherwise fall back to shell hook pipe.
            ps_activate = (
                f'$env:MAMBA_ROOT_PREFIX=\'{mamba_root}\'; '
                f'try {{ (& \'{mamba_str}\' shell hook -s powershell) | Out-String | Invoke-Expression }} '
                f'catch {{ Write-Host \'Hook failed, trying direct run...\'; & \'{mamba_str}\' run -p \'{path}\' powershell -NoExit; exit }}; '
                f'micromamba activate \'{path}\''
            )

            bash_activate = (
                f"export MAMBA_ROOT_PREFIX='{mamba_root}'; "
                f"eval \"$('{mamba_str}' shell hook -s bash)\"; "
                f"micromamba activate '{path}'"
            )
            # B85: conda was the ONE branch that already covered every
            # terminal, so nothing is lost here -- it just says it once.
            return _wrap_windows(terminal_type, path,
                                 cmd_act=cmd_activate,
                                 ps_act=ps_activate,
                                 sh_act=bash_activate)

        elif env_type in ("hatch", "pdm", "pixi"):
            # Hatch/PDM/Pixi: cd into project dir and run the tool's shell command.
            # `hatch shell`/`pixi shell`/`pdm run cmd` all drop into an
            # INTERACTIVE nested shell that blocks until the user exits
            # it -- a run_after chained with && would silently wait
            # there and never execute (Bayram, 2026-08-14 caught this
            # via the "Run Command" context menu). When run_after is
            # set, use each tool's "run one command and return" mode
            # instead of its "enter a shell" mode.
            import shutil as _sh2, os as _os2
            # Run from the PROJECT, not the env dir -- otherwise these
            # tools decide there is no project and make a new env.
            _pdir = _project_dir_for_env(path, env_type) or path
            if env_type == "hatch":
                _tool = _sh2.which("hatch") or "hatch"
                _shell_cmd = f'"{_tool}" run {run_after}' if run_after else f'"{_tool}" shell'
            elif env_type == "pixi":
                _pixi_cands = [
                    _os2.path.join(_os2.environ.get("USERPROFILE", ""), ".pixi", "bin", "pixi.exe"),
                    _os2.path.join(_os2.environ.get("LOCALAPPDATA", ""), ".pixi", "bin", "pixi.exe"),
                ]
                _tool = next((c for c in _pixi_cands if _os2.path.isfile(c)), None) \
                        or _sh2.which("pixi") or "pixi"
                _shell_cmd = f'"{_tool}" run {run_after}' if run_after else f'"{_tool}" shell'
            else:  # pdm
                _tool = _sh2.which("pdm") or "pdm"
                _shell_cmd = f'"{_tool}" run {run_after}' if run_after else f'"{_tool}" run cmd'

            # B85: the same tool command works in every shell, so it is
            # passed as all three.
            return _wrap_windows(terminal_type, _pdir,
                                 cmd_act=_shell_cmd, ps_act=_shell_cmd,
                                 sh_act=_shell_cmd)

        elif env_type == "poetry":
            # Same self-heal as POSIX: the marker may lack poetry_venv_path
            # for envs created before that key existed, or if Poetry has
            # since recreated the venv. Fall back to asking Poetry directly.
            import json as _j
            _marker = path / ".venvstudio_env"
            _poetry_venv = ""
            _proj_dir = ""
            if _marker.exists():
                try:
                    _mdata = _j.loads(_marker.read_text(encoding="utf-8", errors="replace"))
                    _poetry_venv = _mdata.get("poetry_venv_path", "")
                    _proj_dir = _mdata.get("poetry_project_dir", "") or str(path)
                except Exception:
                    pass
            else:
                _proj_dir = str(path)
            if (not _poetry_venv or not Path(_poetry_venv).exists()) and _proj_dir:
                try:
                    _poetry_exe = shutil.which("poetry") or shutil.which("poetry.exe")
                    if _poetry_exe and Path(_proj_dir).is_dir():
                        _r = subprocess.run(
                            [_poetry_exe, "env", "info", "--path"],
                            cwd=_proj_dir, **subprocess_args(
                                capture_output=True, text=True, timeout=10))
                        _cand = _r.stdout.strip().splitlines()[-1].strip() if _r.stdout.strip() else ""
                        if _cand and Path(_cand).exists():
                            _poetry_venv = _cand
                except Exception:
                    pass
            _pv = Path(_poetry_venv) if _poetry_venv and Path(_poetry_venv).exists() else path
            activate_bat = _pv / "Scripts" / "activate.bat"
            activate_ps1 = _pv / "Scripts" / "Activate.ps1"
            # N59: activate the venv (_pv) but SIT IN the project (_cd) -- see
            # the POSIX branch below for why. Poetry's commands read
            # pyproject.toml from the working directory.
            _cd = Path(_proj_dir) if _proj_dir and Path(_proj_dir).is_dir() else _pv
            # B85: THIS is the branch in Bayram's screenshot. It knew only
            # pwsh and wt, so "Windows PowerShell" -- and cmd, and git-bash --
            # all ended at `start cmd /k`, while the venv branch beside it
            # honoured the same setting. Activate the venv but SIT IN the
            # project (see N59 and the POSIX branch): poetry reads
            # pyproject.toml from the working directory.
            return _wrap_windows(
                terminal_type, _cd,
                # No inner quotes: this lands inside cmd /k "..." and a
                # nested quote closes the outer one early.
                cmd_act=str(activate_bat) if activate_bat.exists() else "",
                ps_act=f"& '{activate_ps1}'" if activate_ps1.exists() else "",
                sh_act=(f"source '{_pv / 'Scripts' / 'activate'}'"
                        if (_pv / "Scripts" / "activate").exists() else ""))
        else:  # venv / uv
            # B85: this branch was the most complete of the six, which is
            # why a venv opened the right terminal while a poetry env did
            # not. It now says the same thing in two lines.
            activate_bat = path / "Scripts" / "activate.bat"
            activate_ps1 = path / "Scripts" / "Activate.ps1"
            _act_sh = path / "Scripts" / "activate"
            return _wrap_windows(
                terminal_type, path,
                cmd_act=str(activate_bat) if activate_bat.exists() else "",
                ps_act=f"& '{activate_ps1}'" if activate_ps1.exists() else "",
                sh_act=f"source '{_act_sh}'" if _act_sh.exists() else "")

    def _make_cmd_posix(path: Path) -> str:
        if env_type in ("system_tools", "pipx"):
            return f"cd '{path}'"
        elif env_type in ("hatch", "pdm", "pixi"):
            # Same "shell blocks, run_after would never fire" issue as
            # the Windows branch above -- use each tool's "run one
            # command and return" mode when run_after is set.
            import shutil as _sh3, os as _os3
            # Run these from the PROJECT, never from the env directory -- see
            # _project_dir_for_env for what happens otherwise.
            _pdir = _project_dir_for_env(path, env_type) or path
            if env_type == "hatch":
                _tool = _sh3.which("hatch") or "hatch"
                if run_after:
                    return f"cd '{_pdir}' && '{_tool}' run {run_after}"
                # N63 (Bayram, 2026-08-22): activate directly instead of
                # `hatch shell`. Hatch's shell command spawns a NESTED bash and
                # sources the env's activate script from inside it, so the user
                # sees the source line echoed twice and then needs two exits to
                # get out. A hatch environment is an ordinary virtualenv and we
                # already know exactly where it is (`path`), so source it once
                # and stay in the same shell -- same result, none of the noise.
                _hact = Path(path) / "bin" / "activate"
                if _hact.is_file():
                    return f"cd '{_pdir}' && source '{_hact}'"
                return f"cd '{_pdir}' && '{_tool}' shell"
            elif env_type == "pixi":
                _pixi = _os3.path.expanduser("~/.pixi/bin/pixi")
                if not _os3.path.isfile(_pixi):
                    _pixi = _sh3.which("pixi") or "pixi"
                if run_after:
                    return f"cd '{_pdir}' && '{_pixi}' run {run_after}"
                return f"cd '{_pdir}' && '{_pixi}' shell"
            else:  # pdm
                _tool = _sh3.which("pdm") or "pdm"
                if run_after:
                    return f"cd '{_pdir}' && '{_tool}' run {run_after}"
                return f"cd '{_pdir}' && '{_tool}' run bash"
        elif env_type == "poetry":
            # Poetry venv is in ~/.cache/pypoetry/virtualenvs/
            import json as _j
            _marker = path / ".venvstudio_env"
            _poetry_venv = ""
            _proj_dir = ""
            if _marker.exists():
                try:
                    _mdata = _j.loads(_marker.read_text(encoding="utf-8", errors="replace"))
                    _poetry_venv = _mdata.get("poetry_venv_path", "")
                    _proj_dir = _mdata.get("poetry_project_dir", "") or str(path)
                except Exception:
                    pass
            else:
                _proj_dir = str(path)
            # Self-heal: envs created before poetry_venv_path was added to
            # the marker (or a venv poetry has since recreated) have no
            # usable stored path. Ask Poetry itself, from the project dir.
            if (not _poetry_venv or not Path(_poetry_venv).exists()) and _proj_dir:
                try:
                    _poetry_exe = shutil.which("poetry")
                    if _poetry_exe and Path(_proj_dir).is_dir():
                        _r = subprocess.run(
                            [_poetry_exe, "env", "info", "--path"],
                            cwd=_proj_dir, **subprocess_args(
                                capture_output=True, text=True, timeout=10))
                        _cand = _r.stdout.strip().splitlines()[-1].strip() if _r.stdout.strip() else ""
                        if _cand and Path(_cand).exists():
                            _poetry_venv = _cand
                except Exception:
                    pass
            if _poetry_venv and Path(_poetry_venv).exists():
                _pa = Path(_poetry_venv) / "bin" / "activate"
                # N59 (Bayram, 2026-08-22): land in the PROJECT, not the venv.
                # This used to cd into _poetry_venv, i.e.
                # ~/.cache/pypoetry/virtualenvs/<hash>, where poetry's own
                # commands cannot work at all:
                #   "Poetry could not find a pyproject.toml file in ... or its
                #    parents"
                # The venv is still what gets ACTIVATED -- only the working
                # directory changes -- so `pip list` and friends behave exactly
                # as before while `poetry show` now has its project.
                _cwd = _proj_dir if _proj_dir and Path(_proj_dir).is_dir() \
                    else _poetry_venv
                return f"cd '{_cwd}' && source '{_pa}'"
            return f"cd '{path}'"
        elif env_type == "conda":
            # Ask the installer where OUR micromamba is, exactly as the
            # Windows branch above already does.
            #
            # N61 (Bayram, 2026-08-22): this branch used to start at
            # shutil.which("micromamba") and then try a handful of hardcoded
            # locations -- none of which was
            #   ~/.local/share/VenvStudio/micromamba/micromamba
            # i.e. the copy VenvStudio downloads and uses for everything else.
            # With micromamba absent from PATH the lookup found nothing, no
            # activation command was produced, and the terminal opened into an
            # unactivated shell where `conda list` and `conda info` naturally
            # failed. Package installs worked the whole time because THAT code
            # asks get_micromamba_exe() -- the same question, asked properly.
            _mamba = ""
            try:
                from src.core.micromamba_installer import get_micromamba_exe
                _exe = get_micromamba_exe()
                if _exe and Path(_exe).exists():
                    _mamba = str(_exe)
            except Exception:
                pass
            if not _mamba:
                _mamba = shutil.which("micromamba") or ""
            _conda = shutil.which("conda") if not _mamba else None
            # Detect mamba from common install paths if still nothing
            if not _mamba and not _conda:
                import os as _os
                for _candidate in (
                    Path.home() / ".local" / "share" / "VenvStudio" / "micromamba" / "micromamba",
                    Path.home() / ".local" / "bin" / "micromamba",
                    Path.home() / "micromamba" / "bin" / "micromamba",
                    Path("/usr/local/bin/micromamba"),
                    Path("/opt/homebrew/bin/micromamba"),
                ):
                    if _candidate.exists():
                        _mamba = str(_candidate)
                        break

            if _mamba:
                import os as _os
                mamba_root = _os.environ.get("MAMBA_ROOT_PREFIX", "")
                if not mamba_root:
                    mamba_root = str(Path(_mamba).parent.parent)
                    if not mamba_root or mamba_root in ("", "."):
                        mamba_root = str(Path.home() / "micromamba")
                # bash/zsh hook → eval → activate
                # Works on Linux, macOS, FreeBSD — any POSIX shell with eval
                return (
                    f"cd '{path}' && "
                    f"export MAMBA_ROOT_PREFIX='{mamba_root}' && "
                    f"eval \"$('{_mamba}' shell hook -s bash)\" && "
                    f"micromamba activate '{path}'"
                )
            elif _conda:
                # Fallback for full conda: try 'conda activate' after sourcing profile
                return (
                    f"cd '{path}' && "
                    f"source \"$(dirname '{_conda}')/../etc/profile.d/conda.sh\" 2>/dev/null && "
                    f"conda activate '{path}' 2>/dev/null || cd '{path}'"
                )
            # Nothing found — just cd
            return f"cd '{path}'"
        else:
            activate = path / "bin" / "activate"
            if activate.exists():
                return f"cd '{path}' && source '{activate}'"
            return f"cd '{path}'"

    try:
        if system == "windows":
            if run_after:
                # First attempt spliced run_after into whatever quoting
                # style _make_cmd_windows happened to produce (cmd.exe,
                # PowerShell -Command, or wt -d ... wrapping either) --
                # wt.exe parses its OWN command line before handing off
                # to the inner shell, and a spliced ';'/'&&' can get
                # misread as wt's tab separator instead of staying
                # inside the inner command (Bayram, 2026-08-14: saw a
                # spurious extra "pip list" tab that failed to launch).
                # Force plain cmd.exe here instead -- single quote pair,
                # no wt/PowerShell nesting, most reliable place to chain
                # a command onto activation. Costs the user's preferred
                # terminal_type for just this feature; "Open Terminal"
                # (no run_after) is completely unaffected.
                cmd = _make_cmd_windows(path, "cmd")
                # hatch/pdm/pixi already bake run_after into their own
                # "run <command>" mode above (instead of "enter shell")
                # -- splicing it in again here would duplicate it.
                if env_type not in ("hatch", "pdm", "pixi"):
                    _sep = "; " if "-Command " in cmd else " && "
                    _stripped = cmd.rstrip()
                    if _stripped.endswith('"'):
                        _idx = len(_stripped) - 1
                        _exec_marker = "&& exec bash"
                        _exec_pos = cmd.rfind(_exec_marker, 0, _idx)
                        if _exec_pos != -1:
                            cmd = cmd[:_exec_pos] + f"&& {run_after} " + cmd[_exec_pos:]
                        else:
                            cmd = cmd[:_idx] + _sep + run_after + cmd[_idx:]
            else:
                cmd = _make_cmd_windows(path, terminal_type)
            _LAST_TERMINAL_CMD = cmd if isinstance(cmd, str) else " ".join(map(str, cmd))
            subprocess.Popen(cmd, shell=True)

        elif system == "macos":
            posix_cmd = _make_cmd_posix(path)
            _LAST_TERMINAL_CMD = posix_cmd
            # hatch/pdm/pixi already bake run_after into their own
            # "run <command>" mode inside _make_cmd_posix (instead of
            # "enter shell") -- appending it again here would duplicate it.
            if run_after and env_type not in ("hatch", "pdm", "pixi"):
                posix_cmd = f"{posix_cmd} && {run_after}"
            if terminal_type == "iterm2":
                script = (
                    f'tell application "iTerm" to create window with default profile '
                    f'command "cd \'{path}\' && {posix_cmd}"'
                )
            else:
                script = (
                    f'tell application "Terminal" to do script '
                    f'"cd \'{path}\' && {posix_cmd}"'
                )
            subprocess.Popen(["osascript", "-e", script])

        else:  # linux
            posix_cmd = _make_cmd_posix(path)
            _LAST_TERMINAL_CMD = posix_cmd
            # hatch/pdm/pixi already bake run_after into their own
            # "run <command>" mode inside _make_cmd_posix (instead of
            # "enter shell") -- appending it again here would duplicate it.
            if run_after and env_type not in ("hatch", "pdm", "pixi"):
                posix_cmd = f"{posix_cmd} && {run_after}"

            # AppImage bundles override PATH — resolve the real system PATH
            host_path = os.environ.get("PATH", "")
            system_dirs = [
                "/usr/local/bin", "/usr/bin", "/bin",
                "/usr/local/sbin", "/usr/sbin", "/sbin",
                os.path.expanduser("~/.local/bin"),
            ]
            for d in reversed(system_dirs):
                if d not in host_path:
                    host_path = d + ":" + host_path

            system_bash = "/bin/bash"
            for d in ["/usr/bin", "/bin", "/usr/local/bin"]:
                candidate = os.path.join(d, "bash")
                if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                    system_bash = candidate
                    break

            # ── Build an rcfile so shell functions (micromamba, conda activate)
            # remain loaded in the INTERACTIVE bash session.
            # Old approach `{posix_cmd} && exec bash` loses functions defined
            # via `eval $(mamba shell hook -s bash)` because exec starts a new
            # shell that re-reads ~/.bashrc only.
            import tempfile as _tempfile
            _rc_content = (
                "# VenvStudio-generated rcfile (temporary)\n"
                "# Load user's normal init so prompt/aliases work\n"
                "[ -f ~/.bashrc ] && source ~/.bashrc\n"
                "\n"
                "# VenvStudio: activate environment\n"
                f"{posix_cmd}\n"
            )
            _rc_file = _tempfile.NamedTemporaryFile(
                mode="w", suffix=".venvstudio-rc", prefix="vs-",
                delete=False, encoding="utf-8",
            )
            _rc_file.write(_rc_content)
            _rc_file.close()
            _rc_path = _rc_file.name

            # Interactive bash with our rcfile → env activated, prompt shows
            # (env) prefix, functions loaded, Ctrl-D / exit closes the shell.
            bash_cmd = f'{system_bash} --rcfile "{_rc_path}" -i'

            # Schedule rcfile cleanup: add a trap in the rcfile so when the
            # shell exits, the temp file is removed.
            _cleanup_trap = (
                f"\n# Cleanup temp rcfile when shell exits\n"
                f"trap 'rm -f \"{_rc_path}\"' EXIT\n"
            )
            with open(_rc_path, "a", encoding="utf-8") as _f:
                _f.write(_cleanup_trap)

            def _find_terminal(term: str) -> Optional[str]:
                """Find terminal executable, checking system PATH even inside AppImage."""
                # First try normal which
                found = shutil.which(term)
                if found:
                    return found
                # Search system dirs manually (AppImage may hide them)
                for d in system_dirs:
                    candidate = os.path.join(d, term)
                    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                        return candidate
                return None

            def _launch_linux_terminal(term: str) -> bool:
                """Try to launch a specific terminal. Returns True on success."""
                term_exe = _find_terminal(term)
                if not term_exe:
                    return False

                # Clean environment for the child process:
                # Remove AppImage-specific env vars so the terminal behaves normally
                clean_env = os.environ.copy()
                clean_env["PATH"] = host_path
                for appimage_var in ("APPIMAGE", "APPDIR", "OWD",
                                     "ARGV0", "APPIMAGE_EXTRACT_AND_RUN"):
                    clean_env.pop(appimage_var, None)
                # Remove LD_LIBRARY_PATH/LD_PRELOAD that AppImage may set
                # (these can break host terminal apps)
                for ld_var in ("LD_LIBRARY_PATH", "LD_PRELOAD"):
                    clean_env.pop(ld_var, None)

                try:
                    _snew = {"start_new_session": True}
                    if term == "xdg-terminal":
                        # openSUSE: xdg-terminal [command] — pass shell with rcfile
                        subprocess.Popen(
                            [term_exe, f"{system_bash} --rcfile '{_rc_path}' -i"],
                            env=clean_env, **_snew
                        )
                    elif term == "gnome-terminal":
                        subprocess.Popen(
                            [term_exe, "--", system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    elif term in ("konsole", "yakuake"):
                        subprocess.Popen(
                            [term_exe, "--noclose", "-e", system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    elif term in ("xfce4-terminal", "mate-terminal", "cinnamon-terminal", "lxterminal", "tilix"):
                        # These expect a single -e argument with shell+args as string
                        subprocess.Popen(
                            [term_exe, "-e", f"{system_bash} --rcfile '{_rc_path}' -i"],
                            env=clean_env, **_snew
                        )
                    elif term == "kgx":
                        # GNOME Console (openSUSE and others)
                        subprocess.Popen(
                            [term_exe, "--", system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    elif term == "kitty":
                        subprocess.Popen(
                            [term_exe, system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    elif term == "alacritty":
                        subprocess.Popen(
                            [term_exe, "-e", system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    elif term == "wezterm":
                        subprocess.Popen(
                            [term_exe, "start", "--", system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    elif term == "foot":
                        subprocess.Popen(
                            [term_exe, system_bash, "--rcfile", _rc_path, "-i"],
                            env=clean_env, **_snew
                        )
                    else:
                        # xterm, x-terminal-emulator and others
                        subprocess.Popen(
                            [term_exe, "-e", f"{system_bash} --rcfile '{_rc_path}' -i"],
                            env=clean_env, **_snew
                        )
                    return True
                except Exception:
                    return False

            # Explicit terminal selected (not "default" or empty)
            if terminal_type and terminal_type not in ("", "default"):
                # B91: say so when the chosen terminal is not there. It used
                # to fall through to auto-detection without a word, so the
                # setting looked ignored -- Bayram picked xterm, then
                # gnome-terminal, then konsole, and got mate-terminal every
                # time, because none of the three were installed on that
                # machine and mate-terminal is what auto-detect found. The
                # Settings list now greys out what is missing, but a terminal
                # can be uninstalled after it was chosen, so this stays.
                if not _find_terminal(terminal_type):
                    try:
                        from src.utils.logger import get_logger as _gl
                        _gl("Terminal").warning(
                            f"[Terminal] '{terminal_type}' is set in Settings "
                            f"but is not installed - falling back to "
                            f"auto-detection")
                    except Exception:
                        pass
                if _launch_linux_terminal(terminal_type):
                    # B62: this was a bare `return`, so a function annotated
                    # `-> bool` handed back None -- and only on the branch
                    # where the user's CHOSEN terminal succeeded. Callers
                    # written as `if not open_terminal_at(...)` then showed a
                    # "could not open a terminal" warning over a terminal that
                    # had just opened, punishing exactly the people who set
                    # the preference. env_list.py had already worked around it
                    # locally with `if _ok is False` rather than fixing it
                    # here; projects_page.py uses `if not`, so it still shows
                    # the false warning. Fixed at the source.
                    return True

            # B92 (Bayram, 2026-09-08: "System Default kismi en son kalan
            # terminali gosteriyor. Aslinda Mate Desktop icin mate olmasi
            # gerekmiyor mu? KDE icin konsole... gibi").
            #
            # "System Default" used to mean "the first entry of the fixed list
            # below that happens to be installed" -- which is not the system's
            # default, it is ours. On a MATE desktop with GNOME Terminal also
            # installed it opened GNOME Terminal. It looked right on his
            # machine only because none of the earlier entries existed.
            #
            # The desktop knows its own terminal, so it is asked first.
            # XDG_CURRENT_DESKTOP can hold several colon-separated names
            # ("ubuntu:GNOME"), so each is matched in turn.
            #
            # NOTE: Debian's x-terminal-emulator / xdg-terminal alternatives
            # would be the more portable answer and are tried first, but on
            # Arch -- measured on his CachyOS box -- neither exists, so the
            # desktop variable is the only thing left to ask.
            for _sysdef in ("x-terminal-emulator", "xdg-terminal"):
                if _find_terminal(_sysdef) and _launch_linux_terminal(_sysdef):
                    return True

            _desktop_terminals = {
                "MATE": "mate-terminal",
                "KDE": "konsole",
                "PLASMA": "konsole",
                "GNOME": "gnome-terminal",
                "XFCE": "xfce4-terminal",
                "X-CINNAMON": "cinnamon-terminal",
                "CINNAMON": "cinnamon-terminal",
                "LXQT": "qterminal",
                "LXDE": "lxterminal",
                "DEEPIN": "deepin-terminal",
                "PANTHEON": "io.elementary.terminal",
                "BUDGIE": "gnome-terminal",
                "COSMIC": "gnome-terminal",
            }
            for _d in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":"):
                _pref = _desktop_terminals.get(_d.strip().upper())
                if _pref and _find_terminal(_pref):
                    if _launch_linux_terminal(_pref):
                        return True

            # Last resort: a fixed order of what is common. Reached only when
            # the desktop is unknown or its own terminal is not installed.
            auto_order = [
                # GNOME
                "gnome-terminal",   # Ubuntu, Fedora, Debian GNOME
                "kgx",              # openSUSE GNOME (GNOME Console)
                # KDE
                "konsole",          # KDE Plasma
                "yakuake",          # KDE drop-down
                # XFCE
                "xfce4-terminal",   # XFCE
                # Other DEs
                "mate-terminal",    # MATE
                "lxterminal",       # LXDE
                "tilix",            # GNOME tiling
                "cinnamon-terminal", # Cinnamon (rare, falls through)
                # GPU-accelerated / cross-DE
                "alacritty",
                "kitty",
                "wezterm",
                "foot",             # Wayland-native
                # Fallbacks
                "xterm",
                "x-terminal-emulator",  # Debian alternatives system
                "xdg-terminal",         # openSUSE fallback (requires xdg-terminal-exec)
            ]
            for term in auto_order:
                if _launch_linux_terminal(term):
                    break
            else:
                return False
        return True
    except Exception as e:
        logging.getLogger("venvstudio.gui.terminal").warning(
            f"⚠️ [Terminal] Could not open terminal: {e}"
        )
        # Report it. Swallowing this is why a broken terminal launch looked
        # like a successful one for three rounds of debugging.
        return False


def get_venv_size(venv_path: Path) -> str:
    """Calculate and return human-readable size of a venv directory.

    B205. The same bytes, counted with os.scandir instead of os.walk.
    os.walk stats every entry to decide whether it is a directory, and
    then the body stats it twice more -- islink, then getsize. scandir
    hands back a cached stat from the directory read, so one syscall does
    all three jobs. MEASURED over a 2.6 GB tree of 48k files:

        os.walk     247 ms
        os.scandir  121 ms      identical byte total

    That is per environment, on top of the pip subprocess count_packages_
    fast now avoids, and it is the larger of the two on a big machine
    learning environment where the file count runs into six figures.

    Symlinks are still skipped rather than followed, so a pipx home whose
    site-packages are symlinks into shared/ reports the same as before.
    An unreadable subdirectory is skipped instead of abandoning the whole
    total, which os.walk's error handling did silently anyway.
    """
    total = 0
    _stack = [str(venv_path)]
    try:
        while _stack:
            _dir = _stack.pop()
            try:
                _it = os.scandir(_dir)
            except OSError:
                continue
            with _it:
                for _entry in _it:
                    try:
                        if _entry.is_dir(follow_symlinks=False):
                            _stack.append(_entry.path)
                        elif _entry.is_file(follow_symlinks=False):
                            total += _entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
    except OSError:
        return "N/A"

    for unit in ["B", "KB", "MB", "GB"]:
        if total < 1024:
            return f"{total:.1f} {unit}"
        total /= 1024
    return f"{total:.1f} TB"


def open_url(url: str) -> tuple[bool, str]:
    """Open a URL in the default web browser — AppImage-safe.

    Inside an AppImage, webbrowser.open() spawns xdg-open/the browser with
    the AppImage-injected environment (LD_LIBRARY_PATH, APPDIR, ...), which
    makes the host browser fail to start silently. Same root cause that
    open_folder() below already handles for file managers.

    Linux + AppImage → spawn an opener with appimage_clean_env().
    Everything else  → plain webbrowser.open() (works fine).

    Returns (success, message).
    """
    if get_platform() not in ("windows", "macos") and os.environ.get("APPIMAGE"):
        clean_env = appimage_clean_env() or os.environ.copy()
        candidates = ("xdg-open", "x-www-browser", "sensible-browser",
                      "firefox", "chromium", "chromium-browser", "google-chrome")
        for tool in candidates:
            exe = shutil.which(tool, path=clean_env.get("PATH"))
            if not exe:
                continue
            try:
                subprocess.Popen(
                    [exe, url], env=clean_env,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return True, f"Opened {url}"
            except Exception:
                continue
        return False, "No usable browser opener found (AppImage)"
    try:
        import webbrowser
        webbrowser.open(url)
        return True, f"Opened {url}"
    except Exception as e:
        return False, f"Could not open URL: {e}"


def open_folder(path) -> tuple[bool, str]:
    """Open a folder in the system file manager.

    Cross-platform:
      - Windows  → explorer.exe "<path>"
      - macOS    → open "<path>"
      - Linux    → xdg-open "<path>"  (falls back to common file managers)
      - FreeBSD  → xdg-open (if available) / falls back like Linux

    If the given path is a file, opens the containing directory (and on Windows
    additionally selects the file).

    Returns (success, message).
    """
    try:
        p = Path(path)
    except Exception as e:
        return False, f"Invalid path: {e}"

    if not p.exists():
        return False, f"Path does not exist: {p}"

    system = get_platform()
    target = p if p.is_dir() else p.parent

    try:
        if system == "windows":
            if p.is_dir():
                # Open the directory itself
                subprocess.Popen(["explorer.exe", str(p)])
            else:
                # Open containing folder with the file selected
                subprocess.Popen(["explorer.exe", "/select,", str(p)])
            return True, f"Opened {target}"

        elif system == "macos":
            if p.is_dir():
                subprocess.Popen(["open", str(p)])
            else:
                subprocess.Popen(["open", "-R", str(p)])
            return True, f"Opened {target}"

        else:  # linux / bsd
            # Clean AppImage-injected env so the file manager uses the host
            clean_env = os.environ.copy()
            for var in ("APPIMAGE", "APPDIR", "OWD", "ARGV0",
                        "APPIMAGE_EXTRACT_AND_RUN",
                        "LD_LIBRARY_PATH", "LD_PRELOAD"):
                clean_env.pop(var, None)

            # Prefer xdg-open (DE-neutral), then fall back to specific FMs
            candidates = [
                "xdg-open",
                "gio",          # GNOME (used as: gio open <path>)
                "nautilus",     # GNOME
                "dolphin",      # KDE
                "thunar",       # XFCE
                "pcmanfm",      # LXDE
                "nemo",         # Cinnamon
                "caja",         # MATE
                "Thunar",       # openSUSE capitalised variant
                "xdg-open",     # retry (some distros have it in /usr/local/bin)
            ]
            _seen = set()
            for tool in candidates:
                if tool in _seen:
                    continue
                _seen.add(tool)
                exe = shutil.which(tool)
                if not exe:
                    # Also search /usr/bin and /usr/local/bin directly (openSUSE PATH issues)
                    for _d in ("/usr/bin", "/usr/local/bin", "/usr/bin/X11"):
                        _c = os.path.join(_d, tool)
                        if os.path.isfile(_c) and os.access(_c, os.X_OK):
                            exe = _c
                            break
                if not exe:
                    continue
                try:
                    if tool == "gio":
                        subprocess.Popen([exe, "open", str(target)], env=clean_env,
                                         start_new_session=True)
                    else:
                        subprocess.Popen([exe, str(target)], env=clean_env,
                                         start_new_session=True)
                    return True, f"Opened {target} with {tool}"
                except Exception:
                    continue

            return False, ("No file manager found. Install 'xdg-utils' or "
                           "a desktop file manager (nautilus, dolphin, thunar, ...).")

    except Exception as e:
        return False, f"Could not open folder: {e}"
