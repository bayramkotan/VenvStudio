"""VenvStudio - MainWindow: Theme Mixin
Theme/font application, sidebar restyling, screen-change handling
(moved from main_window.py).
"""
from PySide6.QtWidgets import (
    QComboBox, QHeaderView, QTableWidget, QAbstractItemView, QPushButton,
)
from PySide6.QtCore import Qt, QTimer

from src.core.config_manager import ConfigManager
from src.gui.styles import (
    SYSTEM_DARK_THEME, SYSTEM_LIGHT_THEME, SYSTEM_THEME_IDS,
    get_theme, invalidate_style_cache, system_color_scheme,
)


class WindowThemeMixin:
    """Mixin for MainWindow: theme/font application and screen-change handling."""

    # B81: False until the first _apply_theme has been through its deferred
    # env sweep. A class attribute so it is always readable, whether or not
    # the composed class remembered to set it in __init__ -- this codebase
    # has been bitten before by a mixin reaching for state the class never
    # created.
    _theme_env_refresh_done = False

    def _set_theme(self, theme_name):
        # B184 fix: ConfigManager.set() already auto-saves to disk, but
        # call save() explicitly anyway as a belt-and-suspenders move.
        # The real bug for this issue was in AppearanceMixin's
        # _on_theme_cb_toggled, which silently reset the theme to "dark"
        # whenever the Settings page loaded with the theme checkbox off.
        #
        # B184 v2: View menu sends "light"/"dark", but the styles module
        # only registers specific names like "light-latte", "light-github",
        # "dark" (= Catppuccin Mocha). A bare "light" silently fell back
        # to dark on the next app start. Map the menu shortcut to a real
        # theme id here so what's saved is what's loaded.
        _menu_alias = {
            "light": "light-latte",  # default light variant
        }
        theme_name = _menu_alias.get(theme_name, theme_name)
        # B196: "system" is a choice to stop choosing. It is recorded
        # through set_system_theme, which keeps follow mode on; every other
        # value goes through set(), which turns it off.
        if str(theme_name or "").strip().lower() in SYSTEM_THEME_IDS:
            invalidate_style_cache()
            self.config.set_system_theme(
                SYSTEM_DARK_THEME
                if system_color_scheme(refresh=True) == "dark"
                else SYSTEM_LIGHT_THEME)
            self._apply_theme()
            return
        self.config.set("theme", theme_name)
        for _save_attr in ("save", "_save", "save_config", "flush", "write"):
            _fn = getattr(self.config, _save_attr, None)
            if callable(_fn):
                try:
                    _fn()
                    break
                except Exception:
                    continue
        self._apply_theme()

    def _apply_theme(self):
        """Apply current theme. Guarded against re-entrant calls and
        RuntimeError during screen transitions (dual-monitor DPI changes).
        """
        if self._applying_theme:
            return  # prevent re-entrant calls during screen change
        self._applying_theme = True
        try:
            theme = self._theme_for_this_run()
            font_family = self.config.get("font_secondary_family", "") or self.config.get("font_family", "")
            font_size = self.config.get("font_secondary_size", 13) or self.config.get("font_size", 13)
            primary_family = self.config.get("font_primary_family", "")
            primary_size = self.config.get("font_primary_size", 22)
            tertiary_family = self.config.get("font_tertiary_family", "")
            tertiary_size = self.config.get("font_tertiary_size", 11)
            density = self.config.get("ui_density", "normal") or "normal"
            self.setStyleSheet(get_theme(
                theme, font_family=font_family, font_size=font_size,
                primary_family=primary_family, primary_size=primary_size,
                tertiary_family=tertiary_family, tertiary_size=tertiary_size,
                density=density
            ))
            if hasattr(self, "package_panel"):
                if self.package_panel is not None: self.package_panel.apply_theme(theme)
            if hasattr(self, "settings_page"):
                if self.settings_page is not None:
                    try:
                        self.settings_page._refresh_styles()
                    except Exception:
                        pass
            # N16 fix: defer learn_page + env_table refresh so the theme
            # dropdown/checkbox responds instantly. Both sweeps run on the
            # next event-loop tick — imperceptible to the user but eliminates
            # the multi-second freeze that was blocking the UI thread.
            _theme_snap = theme  # capture for closures below

            def _deferred_learn_refresh(_t=_theme_snap):
                # B183 fix: learn_page was previously skipped during theme
                # switch, so it stayed in dark colours when the user picked
                # light theme. Try multiple known refresh entry points to
                # stay compatible if the LearnPage API changes.
                if hasattr(self, "learn_page") and self.learn_page is not None:
                    try:
                        if hasattr(self.learn_page, "apply_theme"):
                            self.learn_page.apply_theme(_t)
                        elif hasattr(self.learn_page, "_refresh_styles"):
                            self.learn_page._refresh_styles()
                        else:
                            self.learn_page.setStyleSheet(self.learn_page.styleSheet())
                    except Exception:
                        pass

            def _deferred_env_refresh():
                # B183 fix: env_table item colours (uv yellow, poetry purple,
                # etc.) are baked into items at refresh time. Without
                # re-running _refresh_env_list after a theme switch, items
                # keep the old palette's pastel colours and look unreadable
                # on light themes.
                if hasattr(self, "env_table") and self.env_table is not None:
                    try:
                        self.env_table.setStyleSheet(
                            f"QTableWidget {{ font-size: 16px; "
                            f"color: {self._c()['fg']}; }}"
                            f"QTableWidget::item {{ padding: 8px 12px; font-weight: bold; font-size: 16px; }}"
                            f"QHeaderView::section {{ font-size: 15px; "
                            f"font-weight: bold; padding: 10px; }}"
                        )
                        # B81 (2026-09-07). Rebuilding the list is right when
                        # the user CHANGES the theme -- the row colours are
                        # baked into the items, as the note above says. It is
                        # pure waste on the FIRST call, which is startup:
                        # _apply_theme runs before _refresh_env_list, but this
                        # closure is deferred to the next event-loop tick, so
                        # by the time it fires the list has already been built
                        # -- with this very theme. Measured on Bayram's
                        # machine: 3.4 to 4.5 seconds, spent twice, the second
                        # time immediately after the window appeared.
                        #
                        # The stylesheet above still runs every time; it is
                        # cheap and the table needs it.
                        if self._theme_env_refresh_done:
                            self._refresh_env_list(force=False)
                        else:
                            self._theme_env_refresh_done = True
                    except Exception:
                        pass

            QTimer.singleShot(0, _deferred_learn_refresh)
            QTimer.singleShot(0, _deferred_env_refresh)
            self._refresh_sidebar_styles()

            # B115 (Bayram, light themes): two places burned the theme's
            # colours into a stylesheet at BUILD time and never revisited
            # them, so switching to a light theme left dark-theme greys on a
            # white background -- unreadable, while everything around them
            # changed correctly.
            #
            # The Projects table sets its own font-size and colour in
            # _create_projects_page; the bookmark buttons set theirs as each
            # button is built. Both are rebuilt here rather than made
            # theme-aware in place, because a rebuild is what already exists
            # and a second colour path is what caused this.
            try:
                if getattr(self, "projects_page", None) is not None:
                    self._restyle_projects_table()
            except Exception:
                pass
            try:
                # B115: this was called with no arguments and _refresh_bookmarks
                # takes the list, so it raised TypeError into the except below
                # and the bookmarks kept their old theme's colours. The list
                # lives on the Learn page, which may not be built yet.
                _lp = getattr(self, "learn_page", None)
                if _lp is not None and hasattr(_lp, "_bookmarks"):
                    self._refresh_bookmarks(list(_lp._bookmarks))
            except Exception:
                pass
            try:
                self._restyle_cmd_panel()      # B120: Environments panel
            except Exception:
                pass
        except RuntimeError:
            # Widget may be in an unstable state during screen transition
            pass
        finally:
            self._applying_theme = False

    def _theme_for_this_run(self) -> str:
        """The theme to use now, following the desktop while allowed to.

        B196. This returns a CONCRETE palette id, never the word "system",
        and writes that id back to the config. That matters more than it
        looks: the theme is read directly out of the config in more than
        twenty places, and some of those compare the string ("light" in
        name) rather than look up a palette. Handing them a sentinel would
        have meant auditing every one of them.

        Following stops the moment the user picks a theme anywhere --
        ConfigManager.set() clears the flag for every caller at once, so
        the Appearance page, the Advanced page's reset and the View menu
        did not each have to remember to.
        """
        _saved = str(self.config.get("theme", "") or "").strip()
        _follow = bool(self.config.get("theme_follows_system", False))
        if _saved.lower() in SYSTEM_THEME_IDS:
            _follow = True            # nothing chosen yet, or chosen as system
        if not _follow:
            return _saved or SYSTEM_LIGHT_THEME
        _want = (SYSTEM_DARK_THEME if system_color_scheme() == "dark"
                 else SYSTEM_LIGHT_THEME)
        if _want != _saved:
            try:
                self.config.set_system_theme(_want)
            except AttributeError:
                # An older ConfigManager without the method: use the theme,
                # just do not record it. Better than failing to start.
                pass
        return _want

    def _on_system_color_scheme_changed(self, *_args):
        """The desktop switched between light and dark while we were open.

        B196. Only acts while the theme is still following the desktop; a
        theme the user picked is theirs and is left alone.
        """
        try:
            if not self.config.get("theme_follows_system", False):
                return
            invalidate_style_cache()   # also drops the cached scheme
            QTimer.singleShot(0, self._apply_theme)
        except Exception:
            pass

    def _refresh_sidebar_styles(self):
        """Re-apply inline styles on sidebar widgets that don't inherit QSS."""
        try:
            c = self._c()
            if hasattr(self, "ql_sep"):
                self.ql_sep.setStyleSheet(f"background-color: {c['border']}; max-height: 1px;")
            if hasattr(self, "ql_title"):
                self.ql_title.setStyleSheet(f"color: {c['fg_muted']}; font-size: {self._c()['fs_tiny']}px; padding: 2px 0;")
            if hasattr(self, "ql_env_selector"):
                self.ql_env_selector.setStyleSheet(
                    f"background-color: {c['input_bg']}; color: {c['fg']}; "
                    f"border: 1px solid {c['border']}; border-radius: 6px; padding: 4px 8px; "
                    f"QComboBox QAbstractItemView {{ background-color: {c['card']}; color: {c['fg']}; "
                    f"selection-background-color: {c['accent']}; selection-color: {c['accent_fg']}; }}"
                )
            if hasattr(self, "ql_buttons_widget"):
                for btn in self.ql_buttons_widget.findChildren(__import__("PySide6.QtWidgets", fromlist=["QPushButton"]).QPushButton):
                    btn.setStyleSheet(
                        f"QPushButton {{ text-align: left; padding: 6px 10px; border-radius: 6px; "
                        f"background-color: {c['sidebar']}; color: {c['fg']}; "
                        f"border: 1px solid {c['border']}; }}"
                        f"QPushButton:hover {{ background-color: {c['hover']}; border-color: {c['accent']}; }}"
                    )
            if hasattr(self, "version_label"):
                self.version_label.setStyleSheet(f"color: {c['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
            if hasattr(self, "footer_label"):
                self.footer_label.setStyleSheet(f"color: {c['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        except Exception:
            pass

    def _connect_screen_changed(self):
        """Re-apply the theme when the window's surroundings change.

        Two signals, one reason. screenChanged is the original: moving
        between monitors with different DPI needs the stylesheet rebuilt.

        colorSchemeChanged is B196 -- the desktop switching between light
        and dark while VenvStudio is open. Nothing was listening for it,
        because nothing read the desktop setting at all. Qt 6.5 and later
        only, hence the getattr.
        """
        try:
            handle = self.windowHandle()
            if handle:
                handle.screenChanged.connect(self._on_screen_changed)
        except Exception:
            pass  # windowHandle() can return None before show()
        try:
            from PySide6.QtGui import QGuiApplication
            _app = QGuiApplication.instance()
            if _app is not None:
                _sig = getattr(_app.styleHints(), "colorSchemeChanged", None)
                if _sig is not None:
                    _sig.connect(self._on_system_color_scheme_changed)
        except Exception:
            pass

    def _on_screen_changed(self, new_screen):
        """Re-apply theme after a short delay so Qt finishes its internal
        DPI recalculation before we touch stylesheets.
        """
        from PySide6.QtCore import QTimer
        QTimer.singleShot(150, self._apply_theme)

    def _on_theme_changed(self, theme_name):
        """Handle theme change from settings page."""
        self._apply_theme()

    def _on_font_changed(self, family, size):
        """Handle font change from settings page — rebuild stylesheet with new font."""
        self._apply_theme()

    def _on_language_changed(self, lang):
        """Handle a language change from the settings page (phase 6).

        tr() reads a module-level current language, so set_language has to be
        told as well as the config -- a page built after this point would
        otherwise still render in the old one.

        Only Learn is rebuilt here. Every other page's strings come from tr()
        at build time, and rebuilding all of them mid-session is a much
        larger change than this release is making; those still follow on
        restart, as they did before. Learn is the page where staying in the
        old language is impossible to miss.
        """
        try:
            from src.utils.i18n import set_language
            set_language(lang)
        except Exception:
            pass

        # B268 / B264: Qt's own buttons and the layout direction follow the
        # language too, and unlike the pages they do not need a restart --
        # the translator is swapped and Qt re-reads them.
        try:
            from src.gui.qt_locale import apply_qt_locale
            apply_qt_locale(None, lang)
        except Exception:
            self._log.warning("[i18n] Qt locale not applied", exc_info=True)

        _learn = getattr(self, "learn_page", None)
        if _learn is not None and hasattr(_learn, "reload_language"):
            try:
                _learn.reload_language()
            except Exception:
                self._log.warning("[Learn] language reload failed", exc_info=True)

