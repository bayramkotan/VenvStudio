"""VenvStudio - Package Panel: Package Operations Mixin
Catalog population, install/uninstall, apply-changes logic
(moved from package_panel.py).
"""
from src.core.venv_manager_common import _fmt_path
from src.gui.styles import themed
import os
import sys
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QMessageBox, QPushButton, QTableWidgetItem, QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

from src.utils.i18n import catalog_text, get_language, tr, trd, ui_text
from src.utils.platform_utils import bold_font_from as _bold_font_from
from src.utils.platform_utils import get_platform, get_python_executable, subprocess_args
from src.utils.constants import PACKAGE_CATALOG, COMMAND_HINTS
from src.gui.package_panel_common import WorkerThread
from src.utils.platform_utils import host_python
from src.gui.off_ui import off_ui

# Docs URLs for popular packages
_PACKAGE_DOCS = {
    "numpy": "https://numpy.org/doc/",
    "pandas": "https://pandas.pydata.org/docs/",
    "matplotlib": "https://matplotlib.org/stable/",
    "scipy": "https://docs.scipy.org/doc/scipy/",
    "scikit-learn": "https://scikit-learn.org/stable/documentation.html",
    "tensorflow": "https://www.tensorflow.org/api_docs",
    "torch": "https://pytorch.org/docs/stable/",
    "keras": "https://keras.io/api/",
    "xgboost": "https://xgboost.readthedocs.io/",
    "lightgbm": "https://lightgbm.readthedocs.io/",
    "seaborn": "https://seaborn.pydata.org/",
    "plotly": "https://plotly.com/python/",
    "bokeh": "https://docs.bokeh.org/",
    "altair": "https://altair-viz.github.io/",
    "dash": "https://dash.plotly.com/",
    "streamlit": "https://docs.streamlit.io/",
    "gradio": "https://www.gradio.app/docs/",
    "panel": "https://panel.holoviz.org/",
    "voila": "https://voila.readthedocs.io/",
    "mlflow": "https://mlflow.org/docs/latest/index.html",
    "tensorboard": "https://www.tensorflow.org/tensorboard",
    "datasette": "https://docs.datasette.io/",
    "fastapi": "https://fastapi.tiangolo.com/",
    "flask": "https://flask.palletsprojects.com/",
    "django": "https://docs.djangoproject.com/",
    "sqlalchemy": "https://docs.sqlalchemy.org/",
    "requests": "https://requests.readthedocs.io/",
    "httpx": "https://www.python-httpx.org/",
    "aiohttp": "https://docs.aiohttp.org/",
    "pydantic": "https://docs.pydantic.dev/",
    "celery": "https://docs.celeryq.dev/",
    "redis": "https://redis-py.readthedocs.io/",
    "pillow": "https://pillow.readthedocs.io/",
    "opencv-python": "https://docs.opencv.org/",
    "nltk": "https://www.nltk.org/",
    "spacy": "https://spacy.io/api",
    "transformers": "https://huggingface.co/docs/transformers/",
    "pytest": "https://docs.pytest.org/",
    "black": "https://black.readthedocs.io/",
    "mypy": "https://mypy.readthedocs.io/",
    "jupyter": "https://jupyter.org/documentation",
    "jupyterlab": "https://jupyterlab.readthedocs.io/",
    "ipython": "https://ipython.readthedocs.io/",
    "rich": "https://rich.readthedocs.io/",
    "click": "https://click.palletsprojects.com/",
    "typer": "https://typer.tiangolo.com/",
    "pyside6": "https://doc.qt.io/qtforpython/",
    "pyqt6": "https://www.riverbankcomputing.com/static/Docs/PyQt6/",
    "sqlmodel": "https://sqlmodel.tiangolo.com/",
    "alembic": "https://alembic.sqlalchemy.org/",
    "paramiko": "https://www.paramiko.org/",
    "cryptography": "https://cryptography.io/en/latest/",
    "arrow": "https://arrow.readthedocs.io/",
    "pendulum": "https://pendulum.eustace.io/docs/",
    "dask": "https://docs.dask.org/",
    "polars": "https://docs.pola.rs/",
    "pyarrow": "https://arrow.apache.org/docs/python/",
    "numba": "https://numba.readthedocs.io/",
    "sympy": "https://docs.sympy.org/",
    "statsmodels": "https://www.statsmodels.org/stable/",
    "networkx": "https://networkx.org/documentation/",
    "scrapy": "https://docs.scrapy.org/",
    "beautifulsoup4": "https://www.crummy.com/software/BeautifulSoup/bs4/doc/",
    "selenium": "https://selenium-python.readthedocs.io/",
    "playwright": "https://playwright.dev/python/docs/intro",
    "pymongo": "https://pymongo.readthedocs.io/",
    "motor": "https://motor.readthedocs.io/",
    "psycopg2": "https://www.psycopg.org/docs/",
    "aiomysql": "https://aiomysql.readthedocs.io/",
    "boto3": "https://boto3.amazonaws.com/v1/documentation/api/latest/index.html",
    "google-cloud-storage": "https://cloud.google.com/python/docs/reference/storage/latest",
    "azure-storage-blob": "https://learn.microsoft.com/en-us/python/api/azure-storage-blob/",
    "docker": "https://docker-py.readthedocs.io/",
    "fabric": "https://docs.fabfile.org/",
    "ansible": "https://docs.ansible.com/",
    # CLI/TUI
    "rich": "https://rich.readthedocs.io/",
    "textual": "https://textual.textualize.io/",
    "prompt_toolkit": "https://python-prompt-toolkit.readthedocs.io/",
    "questionary": "https://questionary.readthedocs.io/",
    "blessed": "https://blessed.readthedocs.io/",
    "urwid": "http://urwid.org/",
    "asciimatics": "https://asciimatics.readthedocs.io/",
    "tqdm": "https://tqdm.github.io/",
    "alive-progress": "https://github.com/rsalmei/alive-progress",
    "colorama": "https://github.com/tartley/colorama",
    "click": "https://click.palletsprojects.com/",
    "typer": "https://typer.tiangolo.com/",
    "tabulate": "https://github.com/astanin/python-tabulate",
    "prettytable": "https://prettytable.readthedocs.io/",
    "shiny": "https://shiny.posit.co/py/",
    "reflex": "https://reflex.dev/docs/",
    "nicegui": "https://nicegui.io/documentation",
    "chainlit": "https://docs.chainlit.io/",
}


def _check_pypi_wheel_availability(pkg_name, py_major, py_minor, platform_tag, timeout=5):
    """N9 live compatibility check -- now a thin call into package_check.

    B195. The body that used to be here read the literal string cp3NN out
    of each wheel filename, which gets the two commonest cases wrong:
    PyQt6 ships cp310-abi3 and astropy cp311-abi3, one file that serves
    that version and every later one, and this read them as "3.10 only".
    Measured against live PyPI on 2026-11-01: both were reported
    INCOMPATIBLE with Python 3.14 and the install was blocked with a
    dialog. Both install fine.

    The shared version in package_check parses the python/abi/platform
    tags properly, honours Requires-Python, and derives available_pyvers
    by running the same per-file test over each version -- so the list and
    the verdict cannot disagree, which they could when they were computed
    separately.

    The question HERE is whether a prebuilt wheel exists, not whether
    anything at all installs: an sdist means a compiler runs, which is a
    warning, and this result feeds a blocking dialog. So compatible maps
    to wheel_compatible and available_pyvers to wheel_pyvers.

    The return shape is unchanged, because the caller below reads these
    exact keys.
    """
    try:
        from src.core.package_check import wheel_availability
    except Exception as _e:
        return {"checked": False, "compatible": None, "available_pyvers": [],
                "has_sdist_only": False, "error": str(_e)}

    _a = wheel_availability(pkg_name, py_major, py_minor, platform_tag,
                            timeout=timeout)
    return {
        "checked": bool(_a["checked"] and _a["exists"]),
        "compatible": _a["wheel_compatible"] if _a["exists"] else None,
        "available_pyvers": _a["wheel_pyvers"],
        "has_sdist_only": bool(_a["has_sdist"] and not _a["has_wheel"]),
        "error": _a["error"],
    }


class PackageOpsMixin:
    """Mixin for PackagePanel: catalog population, install/uninstall, apply changes."""

    def _get_catalog_lookup(self) -> dict:
        """Build {pkg_name_lower: (desc, category)} from PACKAGE_CATALOG.
        Uses EXACTLY the same iteration as _populate_catalog.
        """
        lookup = {}
        for cat_name, cat_data in PACKAGE_CATALOG.items():
            if not cat_data:
                continue
            for pkg in cat_data.get("packages", []):
                name = pkg["name"]
                desc = pkg["desc"]
                lookup[name.lower()] = (desc, cat_name)
                lookup[name.lower().replace("-", "_")] = (desc, cat_name)
                lookup[name.lower().replace("_", "-")] = (desc, cat_name)
        return lookup

    def _fill_packages_table(self, packages):
        """Render `packages` into the Installed table.

        B204. This loop used to live inside _on_packages_loaded, which made
        a package load the only thing in the program that could put rows on
        screen. That was fine while every tab was built before the load
        finished. It stopped being fine when the Installed tab started being
        built on first click: the load wrote its rows into the stub table,
        the build then threw that stub away, and the tab opened empty on an
        environment whose package count was correct everywhere else.

        Pulling it out gives _ensure_tab_built something to call.
        """
        self.packages_table.setRowCount(len(packages))
        for i, pkg in enumerate(packages):
            name_item = QTableWidgetItem(pkg.name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.packages_table.setItem(i, 0, name_item)

            ver_item = QTableWidgetItem(pkg.version)
            ver_item.setFlags(ver_item.flags() & ~Qt.ItemIsEditable)
            self.packages_table.setItem(i, 1, ver_item)

            cb = QCheckBox()
            cb_widget = QWidget()
            cb_layout = QHBoxLayout(cb_widget)
            cb_layout.addWidget(cb)
            cb_layout.setAlignment(Qt.AlignCenter)
            cb_layout.setContentsMargins(0, 0, 0, 0)
            self.packages_table.setCellWidget(i, 2, cb_widget)

    def _fill_packages_table_from_cache(self) -> bool:
        """Fill the Installed table from the package cache. True if it did.

        B204: what _ensure_tab_built calls when the Installed tab is built
        after the packages were already loaded. The cache is the same one
        _on_packages_loaded writes, so the rows are the rows that load
        produced -- no second pip list, and nothing on screen that the rest
        of the window does not already believe.

        A miss is not an error: it means no environment has been loaded
        yet, and the load that follows will fill the table itself.
        """
        try:
            _cached = self._load_pkg_cache()
        except Exception:
            _cached = None
        if not _cached:
            return False

        class _Pkg:
            def __init__(self, name, version):
                self.name = name
                self.version = version

        self._fill_packages_table(
            [_Pkg(p.get("name", ""), p.get("version", "")) for p in _cached])
        try:
            self.pkg_count_label.setText(tr("packages_3").format(len=len(_cached)))
        except Exception:
            pass
        return True

    def _on_packages_loaded(self, packages, loaded_for_path: str = ""):
        """Called when async package loading finishes.

        ``loaded_for_path`` is the venv path the background worker was
        scanning when it emitted. If the user has switched envs since the
        scan started, that snapshot won't match the currently-selected
        pip_manager.venv_path — in that case we **must** discard the result
        instead of caching it. Otherwise env A's packages get written under
        env B's cache key, which silently breaks the preset badges, the
        package count header, and any other code that trusts the cache.
        """
        try:
            from src.utils.logger import get_logger
            _current_path = ""
            if self.pip_manager and getattr(self.pip_manager, "venv_path", None):
                _current_path = str(self.pip_manager.venv_path)
            get_logger("venvstudio.pkg_cache").debug(
                f"📥 [PkgCache] _on_packages_loaded called count={len(packages) if packages else 0} "
                f"loaded_for={_fmt_path(loaded_for_path)} current={_fmt_path(_current_path)}"
            )
        except Exception:
            pass
        if not self.pip_manager:
            self._set_busy(False)
            return

        # Stale-result check (B187 race fix): if the worker emitted for a
        # different env than the one currently selected, drop the result.
        # Comparing string forms because the worker captures a snapshot.
        try:
            _current = str(self.pip_manager.venv_path) if self.pip_manager.venv_path else ""
            if loaded_for_path and _current and loaded_for_path != _current:
                from src.utils.logger import get_logger
                get_logger("venvstudio.pkg_cache").info(
                    f"🗑️ [PkgCache] discarding stale result: was for {_fmt_path(loaded_for_path)}, "
                    f"now on {_fmt_path(_current)}"
                )
                self._set_busy(False)
                return
        except Exception:
            pass

        # Save to cache
        self._save_pkg_cache(packages)

        # Store both dash and underscore variants for robust matching (e.g. quarto-cli ↔ quarto_cli)
        self.installed_package_names = set()
        for pkg in packages:
            n = pkg.name.lower()
            self.installed_package_names.add(n)
            self.installed_package_names.add(n.replace("-", "_"))
            self.installed_package_names.add(n.replace("_", "-"))

        self._fill_packages_table(packages)

        count = len(packages)
        self.pkg_count_label.setText(tr("packages_2").format(count=count))
        self.env_pkg_count.setText(tr("packages_installed").format(count=count))
        env_name = self.env_selector.currentText()
        self.status_label.setText(tr("environment_2").format(env_name=env_name))

        self._populate_catalog()
        self._update_launcher_status()
        self._update_preset_badges()
        # Notify main window to update quick launch buttons
        if hasattr(self, "_ql_update_callback") and callable(self._ql_update_callback):
            _current_env = self.pip_manager.venv_path.name if self.pip_manager else ""
            self._ql_update_callback(env_name=_current_env)

        # B182 race fix: if an install/uninstall just finished and asked us
        # to notify MainWindow when the new pkg count is known, emit now.
        # The cache was just written above by _save_pkg_cache(packages), so
        # MainWindow's _refresh_current_env_row will see the fresh value
        # instead of racing with the async load.
        if getattr(self, "_emit_env_refresh_after_load", False):
            self._emit_env_refresh_after_load = False
            try:
                self.env_refresh_requested.emit(len(packages))
            except Exception:
                pass

        # This is the real end of the post-install "loading" the user
        # sees -- the packages table above is now actually populated, so
        # only now is it safe to hide the progress bar / re-enable tabs.
        # Harmless no-op if busy was never on (e.g. a plain env-switch
        # load, not an install).
        self._set_busy(False)

    def refresh_packages(self):
        """Refresh installed packages list - invalidates cache and async reloads."""
        self._invalidate_pkg_cache()
        self._async_refresh_packages(force=True)
        return

    def _refresh_packages_sync_legacy(self):
        """Legacy sync refresh - kept for internal use only."""
        if not self.pip_manager:
            return

        packages = self.pip_manager.list_packages()
        # Store both dash and underscore variants for robust matching (e.g. quarto-cli ↔ quarto_cli)
        self.installed_package_names = set()
        for pkg in packages:
            n = pkg.name.lower()
            self.installed_package_names.add(n)
            self.installed_package_names.add(n.replace("-", "_"))
            self.installed_package_names.add(n.replace("_", "-"))

        self.packages_table.setRowCount(len(packages))
        for i, pkg in enumerate(packages):
            name_item = QTableWidgetItem(pkg.name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
            self.packages_table.setItem(i, 0, name_item)

            ver_item = QTableWidgetItem(pkg.version)
            ver_item.setFlags(ver_item.flags() & ~Qt.ItemIsEditable)
            self.packages_table.setItem(i, 1, ver_item)

            cb = QCheckBox()
            cb_widget = QWidget()
            cb_layout = QHBoxLayout(cb_widget)
            cb_layout.addWidget(cb)
            cb_layout.setAlignment(Qt.AlignCenter)
            cb_layout.setContentsMargins(0, 0, 0, 0)
            self.packages_table.setCellWidget(i, 2, cb_widget)

        count = len(packages)
        self.pkg_count_label.setText(tr("packages_2").format(count=count))
        self.env_pkg_count.setText(tr("packages_installed").format(count=count))

        # Update catalog checkboxes
        self._populate_catalog()
        # Update launcher app status
        self._update_launcher_status()
        # Update preset badges
        self._update_preset_badges()

    # ── Catalog ──

    def _populate_catalog(self):
        # B204. MEASURED on Bayram's machine, v1.6.113 + the first B204
        # patch, before the window had finished opening:
        #
        #     UNHANDLED: AttributeError: 'PackagePanel' object has no
        #     attribute 'apply_btn'
        #       package_ops.py _on_packages_loaded
        #       package_ops.py _populate_catalog
        #       package_ops.py _update_apply_button
        #
        # _create_catalog_tab is what creates apply_btn and changes_label,
        # and unlike catalog_table and category_combo they have no stub in
        # PackagePanel.__init__. That never mattered while the Catalog tab
        # was built eagerly on the first environment load -- the widgets
        # always existed by the time anything looked for them. Once the tab
        # waits for its first click, _on_packages_loaded gets here first.
        #
        # Returning is the right answer, not adding two more stubs: filling
        # a table that is about to be thrown away was never useful work --
        # 535 catalog rows, each with checkboxes and link widgets -- and
        # _create_catalog_tab ends with its own _populate_catalog(), so the
        # tab fills itself the moment it exists. apply_btn is the test
        # because it is created by that creator and by nothing else.
        if not hasattr(self, "apply_btn"):
            if not hasattr(self, "_catalog_initial_state"):
                self._catalog_initial_state = {}
            return
        selected = self.category_combo.currentData()
        # B320: the rows depend on the category, the language and the user's
        # own packages; the environment only decides which of them are ticked.
        # Every click on another environment used to build all of them again,
        # with four widgets each, and the window stood still for two seconds.
        _cfg = self.config
        rows_of = (selected, get_language(),
                   repr(_cfg.get("custom_catalog", []) if _cfg else None))
        if (rows_of == getattr(self, "_catalog_rows_of", None)
                and self.catalog_table.rowCount()):
            self._tick_catalog()
            return
        self._catalog_rows_of = rows_of
        self.catalog_table.setUpdatesEnabled(False)
        try:
            self._build_catalog_rows(selected)
        finally:
            self.catalog_table.setUpdatesEnabled(True)
        self._update_apply_button()

    def _tick_catalog(self):
        """Mark what this environment has, on the rows that are there."""
        self._catalog_initial_state = {}
        ink = QColor(themed("#a6e3a1"))
        for row in range(self.catalog_table.rowCount()):
            item = self.catalog_table.item(row, 1)
            box = self.catalog_table.cellWidget(row, 0)
            box = box.findChild(QCheckBox) if box else None
            if item is None or box is None:
                continue
            there = item.text().lower() in self.installed_package_names
            box.blockSignals(True)
            box.setChecked(there)
            box.blockSignals(False)
            item.setData(Qt.ForegroundRole, ink if there else None)
            self._catalog_initial_state[row] = there
        self._update_apply_button()

    def _build_catalog_rows(self, selected):
        self.catalog_table.setRowCount(0)
        self._catalog_initial_state = {}

        # B286: copies. The custom packages are merged into this below, and
        # "all" used to BE the catalog: every refresh appended the user's own
        # packages to the shared table again, so they were listed twice after
        # one install, three times after two, and leaked into every other
        # reader of PACKAGE_CATALOG until the application was closed.
        _names = PACKAGE_CATALOG if selected == "all" else (selected,)
        categories = {
            n: {**PACKAGE_CATALOG[n],
                "packages": list(PACKAGE_CATALOG[n]["packages"])}
            for n in _names if n in PACKAGE_CATALOG}

        # Include custom catalog packages from config
        from src.core.config_manager import ConfigManager
        try:
            config = self.config if self.config else __import__("src.core.config_manager", fromlist=["ConfigManager"]).ConfigManager()
            custom_pkgs = config.get("custom_catalog", [])
        except Exception:
            custom_pkgs = []

        if custom_pkgs:
            # Group custom packages by category
            custom_groups = {}
            for p in custom_pkgs:
                cat = p.get("category", "⭐ Custom")
                if cat not in custom_groups:
                    custom_groups[cat] = {"icon": "⭐", "packages": []}
                custom_groups[cat]["packages"].append({"name": p["name"], "desc": p.get("desc", "")})

            for cat_name, cat_data in custom_groups.items():
                if selected == "all" or selected == cat_name:
                    if cat_name not in categories:
                        categories[cat_name] = cat_data
                    else:
                        # Merge into existing category
                        categories[cat_name]["packages"].extend(cat_data["packages"])

        row = 0
        for cat_name, cat_data in categories.items():
            if not cat_data:
                continue
            for pkg in cat_data.get("packages", []):
                self.catalog_table.insertRow(row)
                self.catalog_table.setRowHeight(row, 36)

                is_installed = pkg["name"].lower() in self.installed_package_names

                cb = QCheckBox()
                cb.setChecked(is_installed)
                cb.stateChanged.connect(self._on_catalog_checkbox_changed)
                cb_widget = QWidget()
                cb_widget.setObjectName("cell")
                cb_layout = QHBoxLayout(cb_widget)
                cb_layout.addWidget(cb)
                cb_layout.setAlignment(Qt.AlignCenter)
                cb_layout.setContentsMargins(0, 0, 0, 0)
                self.catalog_table.setCellWidget(row, 0, cb_widget)

                name_item = QTableWidgetItem(pkg["name"])
                name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable)
                # N88: copying the table's font is NOT enough on its own.
                # When the table takes its size from a stylesheet in
                # PIXELS, pointSize() is -1 -- Qt's "unset" marker -- and
                # the copy carries it. Qt then warns when it draws the
                # cell, which is why the stack pointed at setCurrentIndex
                # rather than at any font code.
                name_font = _bold_font_from(self.catalog_table)
                name_item.setFont(name_font)
                if is_installed:
                    name_item.setForeground(QColor(themed("#a6e3a1")))
                self.catalog_table.setItem(row, 1, name_item)

                desc_item = QTableWidgetItem(catalog_text(pkg["desc"]))
                # The search box matches the English as well.
                desc_item.setData(Qt.UserRole, pkg["desc"])
                desc_item.setFlags(desc_item.flags() & ~Qt.ItemIsEditable)
                self.catalog_table.setItem(row, 2, desc_item)

                cat_item = QTableWidgetItem(trd({}, "cat", cat_name, cat_name))
                cat_item.setFlags(cat_item.flags() & ~Qt.ItemIsEditable)
                self.catalog_table.setItem(row, 3, cat_item)

                self._catalog_initial_state[row] = is_installed

                # Links column: PyPI + optional Docs
                links_widget = QWidget()
                links_widget.setObjectName("cell")
                links_layout = QHBoxLayout(links_widget)
                links_layout.setContentsMargins(2, 1, 2, 1)
                links_layout.setSpacing(3)
                pkg_name_for_link = pkg["name"]
                docs_url = _PACKAGE_DOCS.get(pkg_name_for_link.lower())

                pypi_btn = QPushButton("PyPI")
                pypi_btn.setObjectName("pypiLink")
                pypi_btn.setFixedSize(pypi_btn.fontMetrics().horizontalAdvance("PyPI") + 16, 22)
                pypi_btn.clicked.connect(lambda _, n=pkg_name_for_link: self._open_pypi(n))
                links_layout.addWidget(pypi_btn)

                if docs_url:
                    docs_btn = QPushButton(tr("docs"))
                    docs_btn.setObjectName("docsLink")
                    docs_btn.setFixedSize(
                        docs_btn.fontMetrics().horizontalAdvance(docs_btn.text()) + 16, 22)
                    docs_btn.clicked.connect(lambda _, u=docs_url: __import__("src.utils.platform_utils", fromlist=["open_url"]).open_url(u))
                    links_layout.addWidget(docs_btn)

                links_layout.addStretch()
                self.catalog_table.setCellWidget(row, 4, links_widget)

                row += 1

    def _on_catalog_checkbox_changed(self):
        self._update_apply_button()

    def _update_apply_button(self):
        """Enable Apply button only if there are actual changes."""
        to_install, to_uninstall = self._get_catalog_changes()
        has_changes = bool(to_install or to_uninstall)
        self.apply_btn.setEnabled(has_changes)

        if has_changes:
            parts = []
            if to_install:
                parts.append(f"+{len(to_install)} {tr('install').lower()}")
            if to_uninstall:
                parts.append(f"-{len(to_uninstall)} {tr('uninstall').lower()}")
            self.changes_label.setText(" | ".join(parts))
        else:
            self.changes_label.setText("")

    def _get_catalog_changes(self):
        to_install = []
        to_uninstall = []

        for row in range(self.catalog_table.rowCount()):
            cb_widget = self.catalog_table.cellWidget(row, 0)
            if not cb_widget:
                continue
            cb = cb_widget.findChild(QCheckBox)
            if not cb:
                continue
            name_item = self.catalog_table.item(row, 1)
            if not name_item:
                continue

            pkg_name = name_item.text()
            is_checked = cb.isChecked()
            was_installed = self._catalog_initial_state.get(row, False)

            if is_checked and not was_installed:
                to_install.append(pkg_name)
            elif not is_checked and was_installed:
                to_uninstall.append(pkg_name)

        return to_install, to_uninstall

    def _apply_catalog_changes(self):
        if not self.pip_manager:
            QMessageBox.warning(self, tr("warning"), tr("no_environment_selected"))
            return

        to_install, to_uninstall = self._get_catalog_changes()

        if not to_install and not to_uninstall:
            QMessageBox.information(self, tr("no_changes"), tr("no_changes_detected"))
            return

        # Build detailed confirm message
        msg_parts = []
        if to_uninstall:
            msg_parts.append("🗑️ " + ui_text("Remove ({n}):", n=len(to_uninstall)) + "\n  • " + "\n  • ".join(to_uninstall))
        if to_install:
            msg_parts.append("📦 " + ui_text("Install ({n}):", n=len(to_install)) + "\n  • " + "\n  • ".join(to_install))

        reply = QMessageBox.question(
            self, tr("apply_changes"),
            ui_text("Apply the following changes?") + "\n\n" + "\n\n".join(msg_parts),
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        # Show command hint (env-type aware)
        _env_type = getattr(self, "_current_env_type", "venv")
        _install_cmds = {
            "venv": "pip install {packages}", "uv": "uv pip install {packages}",
            "poetry": "poetry add {packages}",
            "conda": "conda install {packages}", "pipx": "pipx install {packages}",
            "hatch": "hatch run pip install {packages}",
            "pdm": "pdm add {packages}",
            "pixi": "pixi add --pypi {packages}",
        }
        _uninstall_cmds = {
            "venv": "pip uninstall -y {packages}", "uv": "uv pip uninstall {packages}",
            "poetry": "poetry remove {packages}",
            "conda": "conda remove {packages}", "pipx": "pipx uninstall {packages}",
            "hatch": "hatch run pip uninstall -y {packages}",
            "pdm": "pdm remove {packages}",
            "pixi": "pixi remove --pypi {packages}",
        }
        cmds = []
        if to_uninstall:
            cmds.append(_uninstall_cmds.get(_env_type, COMMAND_HINTS["uninstall"]).format(packages=" ".join(to_uninstall)))
        if to_install:
            cmds.append(_install_cmds.get(_env_type, COMMAND_HINTS["install"]).format(packages=" ".join(to_install)))
        self._show_command_hint("Apply Changes", " && ".join(cmds))

        self._set_busy(True)
        # B31: keep what came before; mark the new run instead.
        self._log_run_begin("Apply Changes")

        if to_uninstall:
            self.current_worker = self._make_uninstall_worker(to_uninstall)
            self.current_worker.progress.connect(self._on_progress)
            if to_install:
                self.current_worker.finished.connect(
                    lambda ok, msg: self._chain_install(ok, msg, to_install)
                )
            else:
                self.current_worker.finished.connect(self._on_install_finished)
            self.current_worker.start()
        elif to_install:
            # Büyük Girişim (Bayram, 2026-08-12/14): Catalog was the one
            # install path that bypassed the CONFLICT_RULES/dry-run
            # pre-flight -- Presets and Manual Install already went
            # through _install_packages, Catalog alone called the bare
            # _do_install with zero compatibility checking. Routed
            # through the shared method now, same as everywhere else.
            self._install_packages(to_install, hint_name="Catalog")

    def _chain_install(self, uninstall_ok, uninstall_msg, to_install):
        if not uninstall_ok:
            self._append_log(f"❌ Uninstall failed: {uninstall_msg[:300]}")
        self._append_log("✅ Uninstall done. Starting install...")
        self._install_packages(to_install, hint_name="Catalog")

    # ── Install / Uninstall ──

    def _install_packages(self, packages: list, hint_name: str = "",
                          _swap_round: int = 0):
        """Install packages, after the pre-flight checks below.

        _swap_round counts how many times the user has accepted the "install
        this instead" offer in one chain. F151 phase 3 re-enters this method
        with the replacements rather than writing a shorter second path for
        them, so the replacement faces the same checks the original failed.

        MEASURED over the 16 rules that name an alternative: no chain loops
        back on itself and none is longer than one hop -- six targets carry
        a rule of their own (torch, waitress, pillow,
        opencv-python-headless) but none of those names a further
        alternative. The limit is for the table growing one that does, not
        for anything in it today.
        """
        self._pkg_op_hint = hint_name  # preset/app adı — _do_install loglar
        if not self.pip_manager:
            QMessageBox.warning(self, tr("warning"), tr("no_environment_selected_please_select_an"))
            return

        # Show busy state IMMEDIATELY, before any of the pre-flight checks
        # below (installed-filter, Python version probe, CONFLICT_RULES,
        # pip --dry-run) run. Those are synchronous subprocess calls on the
        # main thread -- without this, the UI looked frozen for however long
        # they took (up to several seconds, worse with dry-run’s 25s cap)
        # with zero visual feedback until the confirm dialog suddenly
        # appeared. _set_busy(False) is called at every early-return path
        # below; _do_install() re-asserts True on the success path (harmless
        # -- it’s already True), and its own worker-finished handler is what
        # turns it back off for real.
        self._set_busy(True)
        if hasattr(self, "status_label"):
            self.status_label.setText("🔍 " + tr("checking_compatibility"))

        # Pipx envs have no central <env>/bin/python, so the pre-flight checks
        # below (list_packages and `python --version`) raise FileNotFoundError
        # and surface as "Install FAILED: [Errno 2] No such file or directory:
        # '<pipx>/bin/python'" before _do_install / _do_pipx_install can run.
        # Skip them for pipx; the install path itself (_do_pipx_install) is
        # already pipx-aware and handles per-app isolation correctly.
        _env_type = getattr(self, "_current_env_type", "venv")

        # N76: the list the conflict check looks at. It starts as everything
        # the user asked for and stays that way even after the filter below
        # narrows `packages` down to what pip still has to fetch.
        _conflict_check_list = list(packages)

        # Kurulu paketleri filtrele — sadece kurulu olmayanları kur
        if _env_type != "pipx":
            try:
                installed = {p.name.lower() for p in self.pip_manager.list_packages()}
                import re
                not_installed = []
                already_installed = []
                for pkg in packages:
                    pkg_name = re.split(r'[><=!~;]', pkg)[0].lower().replace("-", "_")
                    pkg_name2 = pkg_name.replace("_", "-")
                    if pkg_name in installed or pkg_name2 in installed:
                        already_installed.append(pkg)
                    else:
                        not_installed.append(pkg)
                if not not_installed:
                    self._set_busy(False)
                    QMessageBox.information(self, tr("info"), tr("all_packages_are_already_installed"))
                    return
                packages = not_installed
                # N76 (Bayram, 2026-08-28): keep the FULL list for the conflict
                # check below.
                #
                # He installed one NLP preset into a fresh env and got a
                # warning; installing a second preset into the same env gave
                # none, and everything went in silently. The two presets share
                # transformers, spacy and nltk -- already installed by then, so
                # they were dropped here, and their rule violations left with
                # them.
                #
                # Being installed is not the same as being compatible. It only
                # means pip will not download it again: a package that needs
                # Python >= 3.11 in a 3.10 env is still wrong, and the user
                # asking for it a second time is exactly when to say so.
            except Exception:
                pass  # Filtreleme başarısız olursa tüm paketlerle devam et

        # Check Python version — warn if old (some packages may not have pre-built wheels)
        py_warning = ""
        if _env_type != "pipx" and self.pip_manager:
            try:
                venv_key = str(self.pip_manager.venv_path)
                env_py_version = self._launcher_py_version_cache.get(venv_key)
                if not env_py_version:
                    python_exe = get_python_executable(self.pip_manager.venv_path)
                    from src.utils.platform_utils import subprocess_args
                    result = off_ui(subprocess.run,
                        [str(python_exe), "--version"],
                        **subprocess_args(capture_output=True, text=True, timeout=5)
                    )
                    ver_str = (result.stdout.strip() or result.stderr.strip()).replace("Python ", "")
                    env_py_version = tuple(int(x) for x in ver_str.split(".")[:2])
                    self._launcher_py_version_cache[venv_key] = env_py_version
                if env_py_version and env_py_version < (3, 10):
                    py_warning = (
                        f"\n\n⚠️ Warning: This environment uses Python {env_py_version[0]}.{env_py_version[1]}.\n"
                        f"Some packages (e.g. spacy, torch) may fail to install because\n"
                        f"pre-built wheels are not available for older Python versions.\n"
                        f"Consider creating a new environment with Python 3.11+."
                    )
            except Exception:
                pass

        # ── Pre-flight: the table, applied by the module that owns it ────────
        #
        # F151 phase 3. This used to be a second implementation of
        # conflict_resolver.check_static, written out here by hand: it used
        # normalise() and rule_for() but then read max_python, min_python,
        # blocked_envs and severity itself, in its own loop.
        #
        # MEASURED before replacing it, over all 218 rules across 8 Python
        # versions and 9 environment types -- 72 combinations: the two
        # agreed on every single finding. So this is not a bug fix, and
        # saying it was would be false. Two things make it worth doing
        # anyway.
        #
        # The first is measured and user-visible: 16 rules name a package to
        # use INSTEAD -- PyQt5 to PySide6, psycopg2 to psycopg2-binary,
        # pygame to pygame-ce, tensorflow to torch -- and the hand-written
        # pass never read the `alternative` key at all. Someone blocked on
        # PyQt5 was told the install would fail and left to find the
        # replacement themselves, with the answer sitting in the table.
        #
        # The second is the shape of the thing. check_static has 82 tests
        # and this did not; every rule the table grows has to be understood
        # by both; and the whole loop sat inside `except Exception: pass`,
        # so one rule missing a `note` key would have silently abandoned the
        # check for every remaining package in the list. The table is clean
        # today -- measured, all 218 rules carry note and severity -- which
        # is luck, not a guarantee.
        _conflict_errors   = []   # kept: the live-PyPI pass below adds to it
        _conflict_warnings = []
        _alt_for = {}             # package -> replacement, for the swap offer
        try:
            from src.core import conflict_resolver as _cr

            # Resolve current Python version (already fetched above if available)
            _py_ver = None
            if _env_type != "pipx" and self.pip_manager:
                try:
                    venv_key = str(self.pip_manager.venv_path)
                    _py_ver = self._launcher_py_version_cache.get(venv_key)
                    if not _py_ver:
                        python_exe = get_python_executable(self.pip_manager.venv_path)
                        from src.utils.platform_utils import subprocess_args as _sa_cf
                        _rv = off_ui(subprocess.run,
                            [str(python_exe), "--version"],
                            **_sa_cf(capture_output=True, text=True, timeout=5)
                        )
                        _vs = (_rv.stdout + _rv.stderr).strip().replace("Python ", "")
                        _py_ver = tuple(int(x) for x in _vs.split(".")[:2])
                        self._launcher_py_version_cache[venv_key] = _py_ver
                except Exception:
                    pass

            # The full requested set, not just what pip will fetch (N76).
            _py_str = f"{_py_ver[0]}.{_py_ver[1]}" if _py_ver else ""
            _static = _cr.check_static(_conflict_check_list,
                                       python_version=_py_str,
                                       env_type=_env_type)
            if _static.blocks:
                _conflict_errors.append(_cr.render_findings(_static.blocks))
            if _static.warnings:
                _conflict_warnings.append(_cr.render_findings(_static.warnings))
            _alt_for = _static.blocking_alternatives()

            # ── N9 Aşama 5+: manual list first, then live PyPI check ──
            # Only for packages the manual list has NOTHING on (manual
            # always wins -- a maintained note beats a live guess), and
            # only for env types where PyPI wheels are actually what
            # gets installed (conda/pixi pull from conda-forge by
            # default, and pipx never resolves _py_ver at all).
            if _py_ver and _env_type in ("venv", "uv", "hatch", "pdm", "poetry"):
                import sys as _sys_cf
                _plat = {"win32": "win", "linux": "linux",
                         "darwin": "macos"}.get(_sys_cf.platform, "")
                _live_found = []
                for _pkg_spec in _conflict_check_list:
                    if not _plat or _cr.rule_for(_pkg_spec):
                        continue
                    _pkg_key = _cr.normalise(_pkg_spec)
                    _live = _check_pypi_wheel_availability(
                        _pkg_key, _py_ver[0], _py_ver[1], _plat)
                    if not (_live["checked"] and _live["compatible"] is False):
                        continue
                    _avail = _live["available_pyvers"]
                    _avail_str = (
                        f"Python {_avail[0]}–{_avail[-1]}" if len(_avail) > 1
                        else (f"Python {_avail[0]}" if _avail
                              else "an older Python"))
                    # Shaped like a check_static finding so it goes through
                    # the same formatter -- one description of a package,
                    # whether the table knew about it or PyPI was asked.
                    _live_found.append({
                        "name": _pkg_key,
                        "severity": "error",
                        "reasons": ["no compatible wheel on PyPI for this "
                                    "Python and platform"],
                        "note": (
                            f"Available for {_avail_str}. Create a new "
                            f"environment with a compatible Python version, "
                            f"or install anyway if you know it builds from "
                            f"source on your system."),
                        "alternative": "",
                    })
                if _live_found:
                    _conflict_errors.append(_cr.render_findings(_live_found))
                    # A live finding has no alternative, so the swap offer
                    # can no longer cover everything that blocks.
                    _alt_for = {}
        except Exception:
            pass  # Never block install if conflict check itself fails

        # Show errors — these will definitely fail, ask if user wants to proceed
        if _conflict_errors:
            _err_text = (
                "⛔ The following packages are known to be incompatible with this environment:\n\n"
                + "\n\n".join(_conflict_errors)
                + "\n\nThese packages will likely fail to install."
            )
            # Third option beyond proceed/cancel: offer to open the Create
            # New Environment dialog directly, since the note text above
            # (static or live-PyPI-derived) already names a compatible
            # Python range -- the user can pick one right there instead of
            # having to go find that information themselves.
            _err_box = QMessageBox(self)
            _err_box.setWindowTitle(tr("compatibility_issues_detected"))
            _err_box.setIcon(QMessageBox.Warning)
            _err_box.setText(_err_text)
            # F151 phase 3: offer the swap when the table names a
            # replacement for EVERY blocking package and all of them are in
            # the list pip is about to fetch. Partial swaps are not offered
            # -- an install that still has one blocker in it is still going
            # to fail, and a button that does not fix the problem is worse
            # than no button.
            _swap_btn = None
            _swapped = []
            if _alt_for and _swap_round < 2:
                try:
                    from src.core import conflict_resolver as _cr3
                    _hit = {}
                    for _p in packages:
                        _alt = _alt_for.get(_cr3.normalise(_p))
                        if _alt:
                            _hit[_p] = _alt
                    if _hit and len(_hit) == len(_alt_for):
                        _swapped = [_hit.get(_p, _p) for _p in packages]
                        _names = ", ".join(sorted(set(_hit.values())))
                        _swap_btn = _err_box.addButton(
                            tr("btn.install_instead").format(names=_names),
                            QMessageBox.ActionRole)
                except Exception:
                    _swap_btn = None
            _install_anyway_btn = _err_box.addButton(tr("btn.install_anyway"),
                                                     QMessageBox.AcceptRole)
            _create_env_btn = _err_box.addButton(tr("btn.create_new_env"),
                                                QMessageBox.ActionRole)
            _cancel_btn = _err_box.addButton(tr("cancel"), QMessageBox.RejectRole)
            _err_box.setDefaultButton(_cancel_btn)
            _err_box.exec()
            _clicked = _err_box.clickedButton()

            if _swap_btn is not None and _clicked is _swap_btn:
                # Start again with the replacements. Going round rather than
                # carrying on: the replacement has to face the same checks
                # the original just failed, and writing a second, shorter
                # path for it is how the two would drift apart.
                self._set_busy(False)
                self._install_packages(_swapped, hint_name=hint_name,
                                       _swap_round=_swap_round + 1)
                return
            if _clicked is _create_env_btn:
                self._set_busy(False)
                # self here is PackagePanel, not MainWindow -- it has no
                # direct reference back (constructed with only config=,
                # no parent=), so _new_env() (a MainWindow method) can't
                # be called directly. hasattr(self, "_new_env") silently
                # returned False here and did nothing (found 2026-08-12).
                # Route through the same signal pattern already used for
                # env_refresh_requested -- MainWindow connects it to
                # self._new_env in main_window.py.
                self.new_environment_requested.emit()
                return
            if _clicked is not _install_anyway_btn:
                self._set_busy(False)
                return

        # Append warnings to the existing py_warning string
        if _conflict_warnings:
            py_warning += (
                "\n\n⚠️ Compatibility Notes:\n"
                + "\n\n".join(_conflict_warnings)
            )

        # ── N9 Aşama 4 / F151: ask pip what it would actually DO ─────
        #
        # The table above can only judge the names it was GIVEN. This asks
        # pip to resolve the whole tree without installing anything.
        #
        # It used to run a bare `pip install --dry-run` and read only the
        # exit code, so it could say "these cannot be installed together"
        # and nothing else. MEASURED, 2026-09-25: `pip install pandas_ta
        # yfinance` failed on Python 3.14 and this check passed it through,
        # because pip resolved fine -- what broke was numba, a package
        # Bayram never typed, with no 3.14 wheel, compiled on his behalf.
        # Exit code 0 cannot see that.
        #
        # conflict_resolver.check_dynamic runs it with --report instead and
        # reads the resolution: every package that would be COMPILED rather
        # than downloaded, and whether the user asked for it. That is what
        # will_build_from_source was written for in B153 and what nothing
        # called until now.
        #
        # Which env types: unchanged, and now named once in
        # conflict_resolver.PIP_DRIVEN rather than written inline here.
        # uv, poetry, conda, pdm, pixi and pipx resolve their own way.
        _cr_report = None
        if self.pip_manager:
            try:
                from src.core import conflict_resolver as _cr2
                if _cr2.dynamic_applies(_env_type):
                    if hasattr(self, "status_label"):
                        self.status_label.setText(
                            "🐍 " + tr("verifying_with_pip_s_dependency_resolver"))
                    # pip answers this over the network, in seconds; the
                    # window has to go on drawing meanwhile.
                    _cr_report = off_ui(
                        _cr2.check_dynamic,
                        get_python_executable(self.pip_manager.venv_path),
                        packages, env_type=_env_type, timeout=90.0)
            except Exception:
                # Never block an install because the check itself broke.
                _cr_report = None

        if _cr_report is not None and _cr_report.resolve_error:
            # pip gave up before choosing anything. Its own words are the
            # message; nothing here improves on them.
            _dr_reply = QMessageBox.warning(
                self, tr("pip_dependency_check_failed"),
                ui_text("pip could not work out how to install these packages "
                        "together:") + "\n\n"
                + _cr_report.resolve_error +
                "\n\n" + ui_text("Proceed anyway?"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if _dr_reply != QMessageBox.Yes:
                self._set_busy(False)
                return
        elif _cr_report is not None and _cr_report.builds:
            # Resolution succeeded, but something in the tree has no wheel.
            # A warning, not a refusal: plenty of sdists build fine. The
            # point is that the reader finds out BEFORE the download, with
            # the reason attached.
            _sb_reply = QMessageBox.warning(
                self, tr("some_packages_must_be_compiled"),
                _cr_report.summary() + "\n\n" + ui_text("Proceed anyway?"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if _sb_reply != QMessageBox.Yes:
                self._set_busy(False)
                return

        # Show ALL package names in confirm dialog
        reply = QMessageBox.question(
            self, tr("confirm_installation"),
            ui_text("Install the following {n} package(s)?", n=len(packages)) + "\n\n• " + "\n• ".join(packages) + py_warning,
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            self._set_busy(False)
            return

        # Show command hint based on env type
        _env_type = getattr(self, "_current_env_type", "venv")
        _install_cmds = {
            "venv":   "pip install {packages}",
            "uv":     "uv pip install {packages}",
            "poetry": "poetry add {packages}",
            "conda":  "conda install {packages}",
            "pipx":   "pipx install {packages}",
            "hatch":  "hatch run pip install {packages}",
            "pdm":    "pdm add {packages}",
            "pixi":   "pixi add --pypi {packages}",
        }
        _cmd_template = _install_cmds.get(_env_type, COMMAND_HINTS["install"])
        cmd = _cmd_template.format(packages=" ".join(packages))
        self._show_command_hint(hint_name or "Install Packages", cmd)

        self._do_install(packages)

    def _do_install(self, packages):
        """Actually start install worker (no confirm dialog)."""
        self._set_busy(True)
        self._log_run_begin(
            "Install " + ", ".join(str(x) for x in packages[:4])
            + ("…" if len(packages) > 4 else ""))

        # ── Merkezi kurulum logu: env + kaynak (preset/uygulama) + paketler ──
        _env_name = ""
        if self.pip_manager and getattr(self.pip_manager, "venv_path", None):
            _env_name = self.pip_manager.venv_path.name
        _hint = getattr(self, "_pkg_op_hint", "") or "Manual/Direct"
        self._pkg_op_hint = ""
        self._pkg_op_kind = "Install"
        _pk = list(packages)
        _shown = ", ".join(_pk[:8]) + (f" (+{len(_pk) - 8} more)" if len(_pk) > 8 else "")
        _env_type = getattr(self, "_current_env_type", "venv")
        from src.utils.logger import get_logger
        get_logger("venvstudio.install").info(
            f"📦 [Install] env='{_env_name}' type={_env_type} "
            f"source='{_hint}' packages({len(_pk)}): {_shown}"
        )
        if _env_type == "conda" and self.pip_manager and self.pip_manager.venv_path:
            # Use conda install instead of pip for conda environments
            _env_path = self.pip_manager.venv_path
            _pkgs = list(packages)

            def _do_conda_install(callback=None, _src=_hint, _n=len(_pkgs)):
                from src.core.micromamba_installer import (
                    install_conda_packages, get_micromamba_exe, download_micromamba,
                )
                # Explicit start line: conda installs can run for minutes with
                # little output, which looked like nothing was happening.
                if callback:
                    callback(f"\u26a1 Installing {_n} package(s) from "
                             f"{_src or 'Manual'} via conda-forge — this can "
                             f"take a few minutes...")
                if not get_micromamba_exe():
                    if callback:
                        callback("Downloading micromamba...")
                    download_micromamba(progress_cb=callback)
                ok = install_conda_packages(
                    _env_path, _pkgs,
                    channels=["conda-forge"],
                    progress_cb=callback,
                )
                return (ok,
                        f"Installed: {', '.join(_pkgs)}" if ok
                        else f"conda install failed for: {', '.join(_pkgs)}")

            self.current_worker = WorkerThread(_do_conda_install)
        elif _env_type == "pipx":
            # Use pipx install for each package — with selected Python from marker
            _pkgs = list(packages)
            _pipx_python = None
            if self.pip_manager and self.pip_manager.venv_path:
                _marker = self.pip_manager.venv_path / ".venvstudio_env"
                if _marker.exists():
                    try:
                        import json as _json
                        with open(_marker, encoding="utf-8") as _mf:
                            _mdata = _json.load(_mf)
                        _pipx_python = _mdata.get("python_path", "")
                    except Exception:
                        pass

            def _do_pipx_install(callback=None):
                import subprocess, sys, shutil
                from src.utils.platform_utils import subprocess_args
                # Find pipx executable — prefer direct binary over python -m pipx
                _pipx_bin = shutil.which("pipx")
                installed = []
                failed = []
                for pkg in _pkgs:
                    if callback:
                        callback(f"pipx install {pkg}...")
                    if _pipx_bin:
                        cmd = [_pipx_bin, "install", pkg]
                    else:
                        _pipx_exe2 = shutil.which("pipx")
                        cmd = [_pipx_exe2, "install", pkg] if _pipx_exe2 else [host_python(), "-m", "pipx", "install", pkg]
                    # --include-deps lets library packages (numpy, pandas,
                    # flask, sqlalchemy, ...) install successfully. Without
                    # it pipx refuses with "No apps associated with package
                    # X" because pipx is built for CLI tools only. Pipx
                    # itself documents this flag as the workaround. Apps of
                    # dependent packages (e.g. numpy's f2py) are still
                    # exposed which is harmless.
                    cmd.append("--include-deps")
                    if _pipx_python:
                        cmd += ["--python", _pipx_python]
                    r = subprocess.run(
                        cmd, capture_output=True, timeout=300,
                        **subprocess_args(text=True)
                    )
                    if r.returncode == 0:
                        installed.append(pkg)
                    else:
                        failed.append(pkg)
                        # Surface pipx's own error so we can diagnose future
                        # failures without re-running by hand. Truncated to
                        # keep log readable.
                        try:
                            from src.utils.logger import get_logger as _gl
                            _err = (r.stderr or r.stdout or "").strip()
                            if _err:
                                _gl("venvstudio.install").warning(
                                    f"pipx install {pkg} failed (rc={r.returncode}): {_err[:400]}"
                                )
                        except Exception:
                            pass
                if failed:
                    return (False, f"pipx install failed for: {', '.join(failed)}")
                return (True, f"pipx installed: {', '.join(installed)}")

            self.current_worker = WorkerThread(_do_pipx_install)
        elif _env_type == "poetry":
            # Poetry must install through `poetry add`, run in the project
            # directory (where pyproject.toml lives), so the dependency is
            # recorded in pyproject.toml + poetry.lock. Plain `pip install`
            # would land packages in the venv but leave the project files
            # untouched -- the env-type asymmetry this file keeps hitting.
            _pkgs_add = list(packages)
            _proj_dir_add = self._poetry_project_dir()

            def _do_poetry_install(callback=None, _proj=_proj_dir_add,
                                   _pkgs=_pkgs_add):
                import subprocess, shutil
                from src.utils.platform_utils import subprocess_args
                if not _proj:
                    # No project dir known (legacy marker) -> fall back to
                    # pip so the operation still does something visible.
                    if callback:
                        callback("\u26a0 Poetry project dir unknown; "
                                 "falling back to pip install")
                    return self.pip_manager.install_packages(_pkgs, callback)
                # B231: the shared lookup. shutil.which only answers for
                # what is on PATH, and on Windows poetry's own installer puts
                # it where PATH will not mention it until the next login -- so
                # this failed on a machine where poetry worked perfectly well.
                from src.core.tool_registry import find_tool as _find_tool
                _poetry = _find_tool("poetry")
                if not _poetry:
                    return (False, "poetry executable not found")
                if callback:
                    callback(f"poetry add {' '.join(_pkgs)}...")
                r = subprocess.run(
                    [_poetry, "add"] + _pkgs,
                    capture_output=True, timeout=600,
                    cwd=str(_proj), **subprocess_args(text=True)
                )
                if r.returncode != 0:
                    _err = (r.stderr or r.stdout or "").strip()
                    return (False, f"poetry add failed: {_err[:400]}")
                return (True, f"Installed: {', '.join(_pkgs)}")

            self.current_worker = WorkerThread(_do_poetry_install)
        elif _env_type == "hatch":
            _pkgs_hatch = list(packages)
            # self.pip_manager.venv_path is the real hatch virtualenv (see
            # env_state.py PkgLoader comment) -- it has its own bin/pip, so
            # install directly there instead of `hatch run pip install`,
            # which needs a project-dir cwd this path no longer is.
            _hatch_path = self.pip_manager.venv_path if self.pip_manager else None

            def _do_hatch_install(callback=None, _pkgs=_pkgs_hatch, _path=_hatch_path):
                import subprocess
                from pathlib import Path as _Path
                if not _path:
                    return (False, "hatch environment path not found")
                _pip = None
                for _p in (
                    str(_Path(_path) / "Scripts" / "pip.exe"),
                    str(_Path(_path) / "bin" / "pip"),
                ):
                    if _Path(_p).exists():
                        _pip = _p; break
                if not _pip:
                    return (False, f"pip not found in hatch environment: {_path}")
                if callback:
                    callback(f"pip install {' '.join(_pkgs)}...")
                r = subprocess.run(
                    [_pip, "install"] + _pkgs,
                    capture_output=True, timeout=300,
                **subprocess_args(text=True))
                if r.returncode != 0:
                    return (False, f"hatch install failed: {(r.stderr or r.stdout or '').strip()[:400]}")
                return (True, f"Installed: {', '.join(_pkgs)}")

            self.current_worker = WorkerThread(_do_hatch_install)
        elif _env_type == "pdm":
            _pkgs_pdm = list(packages)
            _pdm_path = self.pip_manager.venv_path if self.pip_manager else None

            def _do_pdm_install(callback=None, _pkgs=_pkgs_pdm, _path=_pdm_path):
                import subprocess, shutil
                from src.utils.platform_utils import subprocess_args
                from src.core.tool_registry import find_tool as _find_pdm
                _pdm = _find_pdm("pdm")            # B231
                if not _pdm:
                    return (False, "pdm executable not found")
                if callback:
                    callback(f"pdm add {' '.join(_pkgs)}...")
                r = subprocess.run(
                    [_pdm, "add"] + _pkgs,
                    capture_output=True, timeout=300,
                    cwd=str(_path) if _path else None, **subprocess_args(text=True)
                )
                if r.returncode != 0:
                    return (False, f"pdm add failed: {(r.stderr or r.stdout or '').strip()[:400]}")
                return (True, f"Installed: {', '.join(_pkgs)}")

            self.current_worker = WorkerThread(_do_pdm_install)
        elif _env_type == "pixi":
            _pkgs_pixi = list(packages)
            _pixi_path = self.pip_manager.venv_path if self.pip_manager else None

            def _do_pixi_install(callback=None, _pkgs=_pkgs_pixi, _path=_pixi_path):
                import subprocess, shutil, os
                from src.utils.platform_utils import subprocess_args
                # Prefer user-installed pixi over system pixi (which may be fake)
                _pixi_cands = [
                    os.path.expanduser("~/.pixi/bin/pixi"),
                    os.path.join(os.environ.get("USERPROFILE", ""), ".pixi", "bin", "pixi.exe"),
                    os.path.join(os.environ.get("LOCALAPPDATA", ""), ".pixi", "bin", "pixi.exe"),
                ]
                _pixi = next((c for c in _pixi_cands if os.path.isfile(c)), None) \
                        or shutil.which("pixi") or "pixi"
                # Pixi needs python in the environment before --pypi packages
                if callback:
                    callback("Ensuring python is in pixi environment...")
                subprocess.run(
                    [_pixi, "add", "python"],
                    capture_output=True, timeout=120,
                    cwd=str(_path) if _path else None, **subprocess_args(text=True)
                )
                if callback:
                    callback(f"pixi add --pypi {' '.join(_pkgs)}...")
                r = subprocess.run(
                    [_pixi, "add", "--pypi"] + _pkgs,
                    capture_output=True, timeout=300,
                    cwd=str(_path) if _path else None, **subprocess_args(text=True)
                )
                if r.returncode != 0:
                    return (False, f"pixi add failed: {(r.stderr or r.stdout or '').strip()[:400]}")
                return (True, f"Installed: {', '.join(_pkgs)}")

            self.current_worker = WorkerThread(_do_pixi_install)
        else:
            self.current_worker = WorkerThread(self.pip_manager.install_packages, packages)

        self.current_worker.progress.connect(self._on_progress)
        self.current_worker.finished.connect(self._on_install_finished)
        self.current_worker.start()

    def _copy_install_command(self):
        """Copy the install command for entered packages (env-type aware)."""
        text = self.manual_input.toPlainText().strip()
        if not text:
            self.status_label.setText("⚠️ " + tr("no_packages_entered"))
            return

        # Clean the input (same logic as _install_manual)
        import re
        noise = {"pip", "pip3", "python", "python3", "-m", "install", "uninstall",
                 "--upgrade", "--user", "-U", "-r", "--force-reinstall", "--no-cache-dir",
                 "--break-system-packages", "sudo", "&&", "||", "|", ";"}
        cleaned = []
        seen = set()
        for line in text.splitlines():
            line = line.strip().replace(",", " ")
            if not line or line.startswith("#"):
                continue
            for token in line.split():
                t = token.strip()
                if not t or t.lower() in noise or t.startswith("-") or t.isdigit():
                    continue
                if not re.search(r'[a-zA-Z]', t):
                    continue
                key = t.lower()
                if key not in seen:
                    seen.add(key)
                    cleaned.append(t)

        if cleaned:
            _env_type = getattr(self, "_current_env_type", "venv")
            _cmd_prefixes = {
                "venv":   "pip install",
                "uv":     "uv pip install",
                "poetry": "poetry add",
                "conda":  "conda install",
                "pipx":   "pipx install",
            }
            _prefix = _cmd_prefixes.get(_env_type, "pip install")
            cmd = f"{_prefix} {' '.join(cleaned)}"
            from PySide6.QtWidgets import QApplication
            QApplication.clipboard().setText(cmd)
            self.status_label.setText("📋 " + tr("copied_3").format(cmd=cmd))
        else:
            self.status_label.setText("⚠️ " + tr("no_valid_package_names_found"))

    def _install_manual(self):
        text = self.manual_input.toPlainText().strip()
        if not text:
            return

        # Normalize non-ASCII characters → ASCII equivalents
        # Türkçe ve diğer dillerdeki harfler → İngilizce karşılıkları
        import unicodedata
        _char_map = str.maketrans({
            'ı': 'i', 'İ': 'I', 'ğ': 'g', 'Ğ': 'G',
            'ş': 's', 'Ş': 'S', 'ç': 'c', 'Ç': 'C',
            'ö': 'o', 'Ö': 'O', 'ü': 'u', 'Ü': 'U',
            'â': 'a', 'ê': 'e', 'î': 'i', 'ô': 'o', 'û': 'u',
            'à': 'a', 'è': 'e', 'ì': 'i', 'ò': 'o', 'ù': 'u',
            'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u',
            'ä': 'a', 'ë': 'e', 'ï': 'i', 'õ': 'o',
        })
        text = text.translate(_char_map)

        # Normalize version separators: == = => >=, kurulum => install
        # "numpy=1.0" veya "numpy =1.0" → "numpy==1.0"
        import re
        # Boşluklu versiyon: "numpy == 1.0" → "numpy==1.0"
        text = re.sub(r'\s*([><=!~]+)\s*', r'\1', text)
        # Tek = (atama değil paket versiyonu): "numpy=1.0" → "numpy==1.0"
        text = re.sub(r'(?<![=<>!~])=(?!=)', '==', text)

        # Noise words to filter out
        noise = {"pip", "pip3", "python", "python3", "-m", "install", "uninstall",
                 "--upgrade", "--user", "-u", "-r", "--force-reinstall", "--no-cache-dir",
                 "--break-system-packages", "sudo", "&&", "||", "|", ";",
                 "list", "freeze", "show", "search", "check", "download",
                 "wheel", "hash", "config", "cache", "debug", "index",
                 "requirements.txt", "setup.py", "pyproject.toml"}

        cleaned = []
        seen = set()
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Replace commas, semicolons, pipes with spaces
            line = line.replace(",", " ").replace(";", " ").replace("|", " ")
            for token in line.split():
                t = token.strip()
                if not t:
                    continue
                # Küçük harfe çevir (paket adı kısmını)
                pkg_and_ver = re.split(r'([><=!~;])', t, maxsplit=1)
                pkg_name_raw = pkg_and_ver[0].lower()
                rest = "".join(pkg_and_ver[1:]) if len(pkg_and_ver) > 1 else ""
                t_normalized = pkg_name_raw + rest

                # Skip noise words
                if pkg_name_raw in noise:
                    continue
                # Skip pure numbers
                if t_normalized.isdigit():
                    continue
                # Skip flags
                if t_normalized.startswith("-"):
                    continue
                # Skip tokens with no letters
                if not re.search(r'[a-zA-Z]', t_normalized):
                    continue
                # Valid package name check
                pkg_name = re.split(r'[><=!~;]', t_normalized)[0]
                if not pkg_name or not re.match(r'^[a-z0-9]', pkg_name):
                    continue
                # Deduplicate
                key = pkg_name_raw
                if key not in seen:
                    seen.add(key)
                    cleaned.append(t_normalized)

        if not cleaned:
            QMessageBox.information(
                self, tr("info"),
                tr("no_valid_package_names_found_just")
            )
            return

        # B55 (Bayram, 2026-09-04): check the names before installing.
        #
        # The Projects page gained this first, and his reply was "tamamda
        # diger env tipleri icin yapmamissin" -- so it belongs here too, in
        # the same words, from the same module. Typing a typo into Manual
        # Install used to mean waiting for pip to fail and reading its
        # resolver output.
        #
        # conda environments are exempt: those packages come from conda-forge,
        # where PyPI is not the authority.
        try:
            from src.core.package_check import verify_many
            _env_type = getattr(self, "_current_env_type", "venv")
            _checked = verify_many(cleaned, self._ask_about_package,
                                   tool=_env_type)
            if _checked is None:
                return          # the user cancelled at a prompt
            cleaned = _checked
        except Exception as _ve:
            # A checker that fails must not stop an install.
            from src.utils.logger import get_logger as _gl
            _gl("venvstudio.packages").warning(
                f"package name check skipped: {_ve!r}")

        self._install_packages(cleaned)

    def _ask_about_package(self, name, suggestions):
        """A name PyPI does not know. Returns what to use, or None to abort.

        B55: the same question the Projects page asks, worded the same way.
        The checking lives in src/core/package_check.py; only the dialog is
        here, because that module has no Qt.
        """
        from PySide6.QtWidgets import QInputDialog, QMessageBox

        if suggestions:
            _choices = list(suggestions) + [f"Use \u201c{name}\u201d anyway"]
            _pick, _ok = QInputDialog.getItem(
                self, "No such package",
                f"\u201c{name}\u201d is not on PyPI.\n\nDid you mean:",
                _choices, 0, False)
            if not _ok:
                return None
            return name if _pick.startswith("Use ") else _pick

        if QMessageBox.question(
                self, tr("no_such_package"),
                "“" + tr("is_not_on_pypi_and_nothing").format(name=name),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No) != QMessageBox.Yes:
            return None
        return name

    def _poetry_project_dir(self):
        """Return the poetry project directory (where pyproject.toml lives).

        For poetry envs the real venv (pip_manager.venv_path) lives under
        the pypoetry cache, NOT next to pyproject.toml. `poetry add/remove`
        must run in the project dir, so we read it from the marker written
        at create time (poetry_project_dir). Older markers predate that
        field; for them we try `poetry env info` in reverse is not possible,
        so we fall back to the marker's own folder if it holds a
        pyproject.toml, else None (caller falls back to pip).
        """
        from pathlib import Path as _P
        _vp = getattr(self.pip_manager, "venv_path", None)
        if not _vp:
            return None
        _marker = _P(_vp) / ".venvstudio_env"
        if _marker.exists():
            try:
                import json as _json
                with open(_marker, encoding="utf-8") as _mf:
                    _md = _json.load(_mf)
                _pd = _md.get("poetry_project_dir", "")
                if _pd and (_P(_pd) / "pyproject.toml").exists():
                    return _pd
            except Exception:
                pass
        # Legacy fallback: marker dir itself might be the project dir
        if (_P(_vp) / "pyproject.toml").exists():
            return str(_vp)

        # B44: the docstring above says "`poetry env info` in reverse is not
        # possible". It is, and PipManager does it: poetry names an
        # environment after its project, so `ptr-project-fm2xxDZ4-py3.14`
        # yields `ptr-project`, which is matched against the projects
        # VenvStudio has recorded. Bayram's poetry envs have no marker at all
        # -- they were not created here -- so this file gave up, printed
        # "Poetry project dir unknown; falling back to pip install", and
        # handed the job to PipManager, which quietly did it properly. The
        # message was wrong and the fallback was doing the real work.
        #
        # Asking PipManager keeps ONE answer to "where is this project".
        try:
            _pd = self.pip_manager._project_dir()
            if _pd and (_P(_pd) / "pyproject.toml").exists():
                return _pd
        except Exception:
            pass
        return None

    def _make_uninstall_worker(self, packages):
        """Build the uninstall worker that matches the environment type.

        conda and pipx do not install through pip, so they cannot uninstall
        through it either. Running pip uninstall against them removed nothing
        and still reported success -- while the command hint shown to the user
        moments earlier correctly said "conda remove" or "pipx uninstall".
        Both uninstall paths in this file go through here so the two cannot
        drift apart again.
        """
        _env_type = getattr(self, "_current_env_type", "venv")
        _pkgs_rm = list(packages)

        if _env_type == "conda" and getattr(self.pip_manager, "venv_path", None):
            _env_path_rm = self.pip_manager.venv_path

            def _do_conda_uninstall(callback=None, _n=len(_pkgs_rm)):
                from src.core.micromamba_installer import remove_conda_packages
                if callback:
                    callback(f"\u26a1 Removing {_n} package(s) via micromamba...")
                ok = remove_conda_packages(_env_path_rm, _pkgs_rm,
                                           progress_cb=callback)
                return (ok,
                        f"Removed: {', '.join(_pkgs_rm)}" if ok
                        else f"conda remove failed for: {', '.join(_pkgs_rm)}")

            return WorkerThread(_do_conda_uninstall)

        if _env_type == "pipx":

            def _do_pipx_uninstall(callback=None):
                import subprocess as _sp_rm
                from src.utils.platform_utils import (
                    get_pipx_cmd as _gpc_rm, subprocess_args as _sa_rm,
                )
                _base = _gpc_rm()
                if not _base:
                    return (False, "pipx executable not found")
                _failed_rm = []
                for _pkg_rm in _pkgs_rm:
                    if callback:
                        callback(f"pipx uninstall {_pkg_rm}...")
                    _r_rm = _sp_rm.run(
                        list(_base) + ["uninstall", _pkg_rm],
                        **_sa_rm(capture_output=True, text=True, timeout=120)
                    )
                    _out_rm = (_r_rm.stdout or "") + (_r_rm.stderr or "")
                    # pipx exits 1 with "Nothing to uninstall for X" when the
                    # app is not there. That is the desired end state, not a
                    # failure -- and the exact wording matters: an earlier
                    # guess of "not installed" never matched, so removing an
                    # already-removed package was reported as an error.
                    _gone_rm = ("nothing to uninstall" in _out_rm.lower()
                                or "not installed" in _out_rm.lower())
                    if _r_rm.returncode != 0 and not _gone_rm:
                        _failed_rm.append(_pkg_rm)
                        if callback:
                            callback(f"pipx uninstall failed: "
                                     f"{_out_rm.strip()[:200]}")
                if _failed_rm:
                    return (False,
                            f"pipx uninstall failed for: "
                            f"{', '.join(_failed_rm)}")
                return (True, f"Removed: {', '.join(_pkgs_rm)}")

            return WorkerThread(_do_pipx_uninstall)

        if _env_type == "poetry":
            _proj_dir_rm = self._poetry_project_dir()

            def _do_poetry_uninstall(callback=None, _proj=_proj_dir_rm,
                                     _pkgs=_pkgs_rm):
                import subprocess, shutil
                from src.utils.platform_utils import subprocess_args
                if not _proj:
                    if callback:
                        callback("\u26a0 Poetry project dir unknown; "
                                 "falling back to pip uninstall")
                    return self.pip_manager.uninstall_packages(_pkgs, callback)
                # B231: the shared lookup. shutil.which only answers for
                # what is on PATH, and on Windows poetry's own installer puts
                # it where PATH will not mention it until the next login -- so
                # this failed on a machine where poetry worked perfectly well.
                from src.core.tool_registry import find_tool as _find_tool
                _poetry = _find_tool("poetry")
                if not _poetry:
                    return (False, "poetry executable not found")
                if callback:
                    callback(f"poetry remove {' '.join(_pkgs)}...")
                # `poetry remove` updates pyproject.toml + poetry.lock, which
                # `pip uninstall` never did -- the project files drifted out
                # of sync with the venv. Run in the project directory.
                r = subprocess.run(
                    [_poetry, "remove"] + _pkgs,
                    capture_output=True, timeout=300,
                    cwd=str(_proj), **subprocess_args(text=True)
                )
                _out = ((r.stdout or "") + (r.stderr or "")).lower()
                # Treat 'not found in pyproject' as already-gone, not error
                # (mirrors the pipx 'nothing to uninstall' handling above).
                _gone = ("does not contain" in _out
                         or "not found" in _out)
                if r.returncode != 0 and not _gone:
                    _err = (r.stderr or r.stdout or "").strip()
                    return (False, f"poetry remove failed: {_err[:400]}")
                return (True, f"Removed: {', '.join(_pkgs)}")

            return WorkerThread(_do_poetry_uninstall)

        return WorkerThread(self.pip_manager.uninstall_packages, _pkgs_rm)

    def _uninstall_selected(self):
        if not self.pip_manager:
            return

        packages = []
        for row in range(self.packages_table.rowCount()):
            cb_widget = self.packages_table.cellWidget(row, 2)
            if cb_widget:
                cb = cb_widget.findChild(QCheckBox)
                if cb and cb.isChecked():
                    item = self.packages_table.item(row, 0)
                    if item:
                        packages.append(item.text())

        if not packages:
            QMessageBox.information(self, tr("info"), tr("no_packages_selected"))
            return

        reply = QMessageBox.warning(
            self, tr("confirm_uninstall"),
            f"Uninstall {len(packages)} package(s)?\n\n• " + "\n• ".join(packages),
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        # B32: the removal half of the Conflict Manager. Asked AFTER the
        # count is confirmed and before anything is run, so the dialog only
        # appears when the environment really would be left broken.
        try:
            from src.gui.conflict_manager import confirm_removal
            if not confirm_removal(
                    self, packages,
                    getattr(self.pip_manager, "python_exe", ""),
                    getattr(self, "_current_env_type", "venv")):
                return
        except Exception:
            pass

        _env_name = ""
        if self.pip_manager and getattr(self.pip_manager, "venv_path", None):
            _env_name = self.pip_manager.venv_path.name
        self._pkg_op_kind = "Uninstall"
        _shown = ", ".join(packages[:8]) + (f" (+{len(packages) - 8} more)" if len(packages) > 8 else "")
        _env_type = getattr(self, "_current_env_type", "venv")
        from src.utils.logger import get_logger
        get_logger("venvstudio.install").info(
            f"🗑️ [Uninstall] env='{_env_name}' type={_env_type} "
            f"packages({len(packages)}): {_shown}"
        )

        _uninstall_cmds = {
            "venv":   "pip uninstall -y {packages}",
            "uv":     "uv pip uninstall {packages}",
            "poetry": "poetry remove {packages}",
            "conda":  "conda remove {packages}",
            "pipx":   "pipx uninstall {packages}",
            "hatch":  "hatch run pip uninstall -y {packages}",
            "pdm":    "pdm remove {packages}",
            "pixi":   "pixi remove --pypi {packages}",
        }
        cmd = _uninstall_cmds.get(_env_type, COMMAND_HINTS["uninstall"]).format(packages=" ".join(packages))
        self._show_command_hint("Uninstall Packages", cmd)

        self._set_busy(True)

        self.current_worker = self._make_uninstall_worker(packages)
        self.current_worker.progress.connect(self._on_progress)
        self.current_worker.finished.connect(self._on_install_finished)
        self.current_worker.start()

