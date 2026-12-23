#!/usr/bin/env python3
"""
VenvStudio entry point for PyPI installation.

Usage:
    pip install venvstudio
    vs                  # Launch GUI (or: venvstudio)
    vs --help           # CLI help
"""

import sys
import os

# Ensure parent directory is in path
_here = os.path.dirname(os.path.abspath(__file__))
_root = os.path.dirname(_here)
if _root not in sys.path:
    sys.path.insert(0, _root)


def main():
    """Main entry point — CLI if a subcommand is given, otherwise the GUI."""
    # Import and delegate to the real main
    sys.path.insert(0, _root)

    # ── CLI dispatch: `vs list|create|delete|packages|install|uninstall|version`
    # (also aliased as `venvstudio ...`). Also handles -h/--help/-V/--version
    # and any other dash-prefixed argument, so an unrecognized flag gets
    # argparse's own error + usage message instead of silently falling
    # through to the GUI below. Runs Qt-free; also works for frozen builds
    # launched with arguments.
    from src.cli import is_cli_invocation, run_cli
    if is_cli_invocation(sys.argv):
        sys.exit(run_cli(sys.argv))

    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QFont

        from src.gui.main_window import MainWindow
        from src.utils.constants import APP_NAME, APP_VERSION
        from src.core.config_manager import ConfigManager
        from src.utils.logger import setup_logging, get_logger

        # ── Logging must be set up before anything else ──
        # Captures crashes during startup, tab switches, env changes, right-clicks, etc.
        log = setup_logging()
        log.info(f"Starting {APP_NAME}")

        # N93: install Qt's message filter HERE too.
        #
        # main.py has installed one for a long time; this entry point never
        # did, so every pip-installed copy ran with Qt's messages unfiltered.
        # That is the entire reason `QFont::setPointSize: Point size <= 0 (-1)`
        # appeared for installed users and not from a source checkout -- Qt
        # emits it on both, this application styles its tables in pixels, and
        # only one of the two entry points was suppressing it.
        try:
            from src.utils.platform_utils import install_qt_message_filter
        except Exception as _qe:
            log.warning(f"Could not load the Qt message filter: {_qe}")
            install_qt_message_filter = lambda: None
        try:
            install_qt_message_filter()
        except Exception as _qe:
            log.warning(f"Could not install the Qt message filter: {_qe}")

        # ── Environment cache policy (B213, wired here by B240) ──
        #
        # This is the entry point `vs` and `venvstudio` actually run --
        # pyproject.toml points both at src.main:main. B213 taught the
        # repository's own main.py to keep the cache across a plain version
        # change and to compare ENV_CACHE_SCHEMA instead; this file was not
        # touched, so every pip-installed copy went on deleting the cache
        # after every release and paying for a full rescan on the next
        # launch. It also printed the marker raw, because the old code reads
        # it as plain text and since B213 it is JSON:
        #
        #     Version change detected ({"version": "1.6.117",
        #     "cache_schema": 2} -> 1.6.118) - removed stale cache
        #
        # One function decides now, in venv_manager_cache, and all three
        # launchers call it.
        try:
            from src.core.venv_manager_cache import apply_env_cache_policy
            apply_env_cache_policy(log)
        except Exception as _e:
            try:
                log.warning(f"Version-based cache invalidation skipped: {_e}")
            except Exception:
                pass

        app = QApplication(sys.argv)

        # N93: install it AGAIN after QApplication. Constructing QApplication
        # resets Qt's message handler, so the one installed above stops being
        # called -- and the startup warnings are exactly the ones worth
        # filtering. main.py has always done this twice for the same reason.
        try:
            install_qt_message_filter()
        except Exception:
            pass

        app.setApplicationName(APP_NAME)
        app.setApplicationVersion(APP_VERSION)

        # B132 (Bayram: "bir de icon olsa guzel olur"). There was no
        # window icon at all -- setWindowIcon appeared nowhere in the
        # codebase, so the title bar, the taskbar and the alt-tab switcher
        # all showed whatever generic shape the desktop uses for a program
        # with nothing to show.
        #
        # It was also never possible before now: the icon did not ship.
        # Measured with `pip wheel .` -- the wheel contained no image,
        # because package-data paths resolve inside packages and assets/ is
        # at the repository root. pyproject.toml installs it under
        # sys.prefix/share now, and find_app_icon looks there.
        #
        # On Windows the taskbar groups by AppUserModelID rather than by
        # executable, and without setting one explicitly a pythonw-launched
        # application inherits Python's own identity -- which means Python's
        # icon on the taskbar no matter what is set here.
        try:
            from src.utils.platform_utils import find_app_icon
            _icon = find_app_icon()
            if _icon:
                from PySide6.QtGui import QIcon
                app.setWindowIcon(QIcon(_icon))
                log.info(f"App icon: {_icon}")
            else:
                log.warning("No application icon found for this install")
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                    f"BayramKotan.VenvStudio.{APP_VERSION}")
        except Exception as _ie:
            log.warning(f"Could not set the application icon: {_ie}")

        # N91 (Bayram, 2026-09-02): set the application font, as the root
        # main.py has always done and this entry point never did.
        #
        # Without it Qt keeps a default font whose pointSize() is -1 -- its
        # "unset" marker -- and every table that copies `table.font()` inherits
        # that, so Qt printed
        #
        #     QFont::setPointSize: Point size <= 0 (-1), must be greater than 0
        #
        # on every start of the INSTALLED copy while a source checkout was
        # silent. Three attempts went into blaming the font-copying code, which
        # was innocent; the two logs side by side settled it, one carrying a
        # "UI font: ..." line and the other carrying none.
        #
        # The detection lives in main.py rather than being copied here, because
        # this file being a partial copy of that one is what caused the bug.

        # ── Load config and language ──
        #
        # B261. The language has to be set BEFORE MainWindow is built, not
        # after: every page reads tr() while it is being constructed, and
        # MainWindow pre-builds Settings and Learn during startup. Applying
        # it one line later would leave both of them in English until
        # something rebuilt them.
        #
        # This entry point had no language line at all, which is why
        # choosing Turkish changed nothing in any installed copy. The
        # function lives in i18n so that main.py and this file cannot drift
        # apart again.
        config = ConfigManager()
        from src.utils.i18n import apply_saved_language
        apply_saved_language(config, log)

        # B268 / B264: Qt's own standard buttons and the layout direction.
        # Same reasoning as apply_saved_language -- one function, called by
        # both launchers, so this file cannot drift from main.py again.
        try:
            from src.gui.qt_locale import apply_qt_locale
            apply_qt_locale(app)
        except Exception:
            try:
                log.warning("[i18n] Qt locale not applied", exc_info=True)
            except Exception:
                pass

        window = MainWindow()
        window.show()

        from src.gui import selftest
        if selftest.requested():
            selftest.run(app, window)

        sys.exit(app.exec())
    except ImportError as e:
        # B40: an installed copy can run and show nothing, and the old
        # answer here -- "Make sure PySide6 is installed: pip install
        # PySide6" -- is a command an externally-managed Linux refuses.
        # Being handed an instruction that cannot be followed reads as the
        # application being broken.
        #
        # platform_utils is Qt-free, so it still imports on the machine
        # where importing Qt is what just failed.
        _name = getattr(e, "name", "") or str(e)
        if "PySide6" in _name or "PySide6" in str(e):
            try:
                from src.utils.platform_utils import qt_missing_help
                print(qt_missing_help(e))
            except Exception:
                print(f"Error: {e}")
                print("PySide6 is missing. Try: pipx install venvstudio")
        else:
            print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
