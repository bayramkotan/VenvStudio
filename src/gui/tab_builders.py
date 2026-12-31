"""VenvStudio - Package Panel: Tab Builders Mixin
Installed/Catalog/Presets/Manual tab construction (moved from package_panel.py).
"""
import os
from src.gui.styles import themed
import sys
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QGridLayout, QComboBox, QLineEdit,
    QTableWidget, QHeaderView, QTextEdit, QMenu,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from src.utils.i18n import tr, trd
from src.utils.platform_utils import get_platform, get_python_executable, subprocess_args
from src.utils.constants import (
    PACKAGE_CATALOG, PRESETS, PRESET_DESCRIPTIONS, UI_TOOLTIPS,
)
from src.gui.icon_font import plain


class TabBuildersMixin:
    """Mixin for PackagePanel: Installed/Catalog/Presets/Manual tab construction."""

    def _create_installed_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(f"🔍 {tr('filter_installed')}")
        self.search_input.textChanged.connect(self._filter_installed)
        toolbar.addWidget(self.search_input, 1)

        refresh_btn = QPushButton(f"🔄 {tr('refresh')}")
        refresh_btn.setObjectName("secondary")
        refresh_btn.clicked.connect(self.refresh_packages)
        toolbar.addWidget(refresh_btn)

        self.update_btn = QPushButton(f"⬆️ {tr('check_outdated')}")
        self.update_btn.setObjectName("secondary")
        self.update_btn.clicked.connect(self._check_outdated)
        toolbar.addWidget(self.update_btn)

        self.uninstall_btn = QPushButton(f"🗑️ {tr('uninstall_selected')}")
        self.uninstall_btn.setObjectName("danger")
        self.uninstall_btn.clicked.connect(self._uninstall_selected)
        toolbar.addWidget(self.uninstall_btn)

        # Export dropdown button (in toolbar for visibility)
        export_btn = QPushButton(f"📤 {tr('export_menu')}")
        export_btn.setObjectName("secondary")
        export_menu = QMenu(export_btn)
        export_menu.addAction("📄 requirements.txt", self._export_requirements)
        export_menu.addAction("🐳 Dockerfile", self._export_dockerfile)
        export_menu.addAction("🐳 docker-compose.yml", self._export_docker_compose)
        export_menu.addAction("📦 pyproject.toml", self._export_pyproject)
        export_menu.addAction("🐍 environment.yml (Conda)", self._export_conda_yml)
        export_menu.addSeparator()
        export_menu.addAction(f"📋 {tr('copy_to_clipboard')}", self._export_clipboard)
        export_btn.setMenu(export_menu)
        toolbar.addWidget(export_btn)

        import_btn = QPushButton(f"📥 {tr('import_')}")
        import_btn.setObjectName("secondary")
        import_btn.setToolTip(tr("import_requirements_tip"))
        import_btn.clicked.connect(self._import_requirements)
        toolbar.addWidget(import_btn)

        layout.addLayout(toolbar)

        from src.gui.widgets import RowTable
        self.packages_table = RowTable()
        self.packages_table.setColumnCount(3)
        self.packages_table.setHorizontalHeaderLabels([tr("package"), tr("version"), ""])
        # B180: PySide6 6.10.2 + Python 3.13.x has a C-level enum→int
        # conversion bug that crashes ANY Qt enum call with the short
        # deprecated form (e.g. Qt.ScrollBarAsNeeded, QHeaderView.Stretch)
        # with `SystemError: longobject.c:1481`. The fix is to use the
        # explicit nested enum path (Qt.ScrollBarPolicy.ScrollBarAsNeeded,
        # QHeaderView.ResizeMode.Stretch) AND wrap in try/except for safety.
        try:
            _hdr = self.packages_table.horizontalHeader()
            _hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            _hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
            _hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
            self.packages_table.setColumnWidth(2, 40)
            _hdr.setStretchLastSection(False)
            self.packages_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.packages_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            self.packages_table.verticalHeader().setVisible(False)
            self.packages_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        except (SystemError, TypeError, AttributeError) as _e:
            try:
                from src.utils.logger import get_logger
                get_logger("venvstudio.qt").warning(
                    f"[B180] Installed table enum setup failed (PySide6/Python 3.13 compat): {_e} "
                    f"— table will use default Qt behaviour"
                )
            except Exception:
                pass
        self.packages_table.customContextMenuRequested.connect(self._pkg_table_context_menu)
        layout.addWidget(self.packages_table)

        bottom = QHBoxLayout()
        self.pkg_count_label = QLabel(tr("n_packages_zero"))
        self.pkg_count_label.setStyleSheet(themed("color: #a6adc8;"))
        bottom.addWidget(self.pkg_count_label)
        bottom.addStretch()

        layout.addLayout(bottom)
        return widget

    def _create_catalog_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)

        cat_layout = QHBoxLayout()
        cat_label = QLabel(tr("category"))
        cat_layout.addWidget(cat_label)

        self.category_combo = QComboBox()
        self.category_combo.addItem(tr("all_categories"), "all")
        for cat_name in PACKAGE_CATALOG:
            # The label is translated, the data stays the catalog's own key
            # -- B273 is exactly what happens when those two are confused.
            self.category_combo.addItem(trd({}, "cat", cat_name, cat_name),
                                        cat_name)
        # Add custom categories from config
        from src.core.config_manager import ConfigManager
        try:
            _cfg = self.config if self.config else __import__("src.core.config_manager", fromlist=["ConfigManager"]).ConfigManager()
            custom_cats = _cfg.get("custom_categories", [])
            for c in custom_cats:
                name = c.get("name", "")
                icon = c.get("icon", "⭐")
                full = f"{icon} {name}"
                if full not in [self.category_combo.itemData(i) for i in range(self.category_combo.count())]:
                    self.category_combo.addItem(full, full)
        except Exception:
            pass
        if self.category_combo.findData("⭐ Custom") < 0:
            # The label is translated, the data is not: _populate_catalog
            # groups custom packages under the literal "⭐ Custom" and
            # findData() above looks for that same literal.
            self.category_combo.addItem(f"⭐ {tr('custom')}", "⭐ Custom")
        self.category_combo.currentIndexChanged.connect(self._populate_catalog)
        cat_layout.addWidget(self.category_combo, 1)

        self.catalog_search = QLineEdit()
        self.catalog_search.setPlaceholderText(f"🔍 {tr('search_catalog')}")
        self.catalog_search.setFixedWidth(200)
        self.catalog_search.textChanged.connect(self._filter_catalog)
        cat_layout.addWidget(self.catalog_search)

        layout.addLayout(cat_layout)

        legend = QLabel(f"☑️ {tr('catalog_legend')}")
        legend.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px;")
        self._legend_label = legend
        layout.addWidget(legend)

        from src.gui.widgets import RowTable
        self.catalog_table = RowTable()
        self.catalog_table.setColumnCount(5)
        self.catalog_table.setHorizontalHeaderLabels(["☑", tr("package"), tr("description"), tr("category_2"), tr("links_2")])
        self.catalog_table.horizontalHeaderItem(0).setToolTip(tr("catalog_legend"))
        # B180: see Installed tab — same PySide6 6.10.2/Python 3.13 enum bug
        try:
            _hdr = self.catalog_table.horizontalHeader()
            _hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
            self.catalog_table.setColumnWidth(0, 44)
            _hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
            _hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
            _hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
            _hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
            # PyPI + the word for "docs", which is 34 px in English and three
            # times that in Turkish, plus room for the heading.
            _fm = self.catalog_table.fontMetrics()
            self.catalog_table.setColumnWidth(4, max(
                _fm.horizontalAdvance("PyPI") + _fm.horizontalAdvance(tr("docs"))
                + 50, _fm.horizontalAdvance(tr("links_2")) + 40))
            _hdr.setStretchLastSection(False)
            self.catalog_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        except (SystemError, TypeError, AttributeError) as _e:
            try:
                from src.utils.logger import get_logger
                get_logger("venvstudio.qt").warning(
                    f"[B180] catalog table enum setup failed: {_e}"
                )
            except Exception:
                pass
        self.catalog_table.verticalHeader().setVisible(False)
        try:
            self.catalog_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        except (SystemError, TypeError, AttributeError):
            pass
        self.catalog_table.customContextMenuRequested.connect(self._catalog_table_context_menu)
        layout.addWidget(self.catalog_table)

        # Bottom: changes summary + Apply button
        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()

        self.changes_label = QLabel("")
        self.changes_label.setStyleSheet(themed(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_small']}px;"))
        bottom_layout.addWidget(self.changes_label)

        self.apply_btn = QPushButton(plain(f"    ✅ {tr('apply_changes')}  "))
        self.apply_btn.setObjectName("success")
        self.apply_btn.setFixedHeight(38)
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._apply_catalog_changes)
        bottom_layout.addWidget(self.apply_btn)

        layout.addLayout(bottom_layout)

        self._populate_catalog()
        return widget

    def reload_presets_tab(self):
        """Reload presets tab — called after settings saved to show new custom presets."""
        new_widget = self._create_presets_tab()
        new_label = f"⚡ {tr('presets')}"
        new_tooltip = trd(UI_TOOLTIPS, "tip", "tab_presets", "")

        # Update _tab_defs
        if hasattr(self, "_tab_defs"):
            for idx, (key, label, widget, tooltip) in enumerate(self._tab_defs):
                if key == "presets":
                    old_widget = widget
                    self._tab_defs[idx] = ("presets", new_label, new_widget, new_tooltip)
                    if old_widget:
                        old_widget.deleteLater()
                    break

        # Re-apply tab visibility (will rebuild tabs with new presets widget)
        self._update_tabs_for_env_type()
        self._update_preset_badges()

    # ── N38: preset-card package name → Learn topic links ─────────────

    def _find_learn_topic_for_pkg(self, pkg_name):
        """Best-effort match against LEARN_CATEGORIES' existing "Library —
        Description" title convention -- same approach as Conflict
        Manager's _find_learn_topic (conflict_manager.py). Duplicated here
        rather than shared because it's a small, stable ~15-line matcher;
        not worth a cross-module import for this size (Bayram, 2026-08-14:
        keep it practical)."""
        try:
            from src.gui.learn_content import LEARN_CATEGORIES
        except Exception:
            return None
        aliases = {
            "torch": "pytorch", "sklearn": "scikit-learn",
            "transformers": "hugging face transformers",
            "langchain": "langchain", "beautifulsoup4": "beautifulsoup",
            "psycopg2-binary": "psycopg2", "opencv-python": "opencv",
            "python-dotenv": "dotenv", "django-rest-framework": "django",
            "pyside6": "pyside6",
        }
        pkg_norm = pkg_name.lower().replace("-", "").replace("_", "")
        alt_norm = aliases.get(pkg_name.lower(), "").replace("-", "").replace(" ", "")
        for cat in LEARN_CATEGORIES:
            for topic in cat.get("topics", []):
                title = topic.get("title", "")
                subject = title.split("—")[0].strip()
                subject_norm = subject.lower().replace("-", "").replace("_", "").replace(" ", "")
                if pkg_norm and pkg_norm in subject_norm:
                    return title
                if alt_norm and alt_norm in subject_norm:
                    return title

        # F226. A curriculum topic is the better answer when there is one --
        # "NumPy — Fast N-Dimensional Arrays" teaches, the reference merely
        # describes -- so this runs only after the search above fails.
        #
        # MEASURED before it existed: 434 of the 525 package names
        # VenvStudio offers had no match here, 99 of them on preset cards.
        # Those rendered as plain grey text beside the linked ones, which
        # reads as "this one has nothing" when the truth was that nothing
        # had been written yet.
        try:
            from src.gui.package_reference import section_for_package
            _section = section_for_package(pkg_name)
            if _section:
                return _section
        except Exception:
            pass
        return None

    def _build_preset_pkg_html(self, packages):
        """Render a preset card's package list as rich text: packages with
        a Learn match become a clickable link (accent color + book icon),
        packages without one stay plain muted text. href carries the
        MATCHED TOPIC TITLE directly (not the package name) so the click
        handler doesn't need to re-run the match."""
        accent = self._c()["accent"]
        muted = self._c()["fg_muted"]
        parts = []
        for pkg in packages:
            topic = self._find_learn_topic_for_pkg(pkg)
            if topic:
                # href value IS the topic title -- QLabel.linkActivated
                # hands it back to us verbatim, no re-lookup needed.
                safe_topic = topic.replace('"', "&quot;")
                parts.append(
                    f'<a href="{safe_topic}" style="color:{accent}; '
                    f'text-decoration:none;">📚 {pkg}</a>'
                )
            else:
                parts.append(f'<span style="color:{muted};">{pkg}</span>')
        return ", ".join(parts)

    def _on_preset_pkg_link_clicked(self, topic_title):
        # PackagePanel has no reference back to MainWindow (see
        # new_environment_requested above for the same reasoning) --
        # a Signal, connected in main_window.py, does the actual page
        # switch + _jump_to_topic call.
        self.learn_topic_requested.emit(topic_title)

    def _create_presets_tab(self) -> QWidget:
        outer = QWidget()
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # ── Search bar (N20) ──────────────────────────────────────────────
        from PySide6.QtWidgets import QLineEdit
        search_bar = QLineEdit()
        search_bar.setPlaceholderText(f"🔍  {tr('search_presets')}")
        search_bar.setClearButtonEnabled(True)
        search_bar.setStyleSheet(
            f"QLineEdit {{ background: {self._c()['input_bg']}; color: {self._c()['fg']}; "
            f"border: 1px solid {self._c()['border']}; border-radius: 6px; "
            f"padding: 6px 10px; font-size: {self._c()['fs_small']}px; margin: 8px; }}"
        )
        outer_layout.addWidget(search_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer_layout.addWidget(scroll)

        container = QWidget()
        self._presets_grid = QGridLayout(container)
        self._presets_grid.setSpacing(12)
        self._presets_grid.setContentsMargins(12, 12, 12, 12)

        # Merge built-in + custom presets
        from src.core.config_manager import ConfigManager
        _custom_presets = self._get_config("custom_presets", {})
        _all_presets = {**PRESETS, **_custom_presets}

        self._preset_cards = {}
        row = 0
        for preset_name, packages in _all_presets.items():
            card = QFrame()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)

            # Header with name + installed badge
            header = QHBoxLayout()
            name_label = QLabel(preset_name)
            name_label.setStyleSheet("font-size: 15px; font-weight: bold;")
            header.addWidget(name_label, 1)

            badge = QLabel("")
            badge.setStyleSheet(f"color: {self._c()['success']}; font-size: {self._c()['fs_tiny']}px; font-weight: bold;")
            header.addWidget(badge)
            card_layout.addLayout(header)

            # Educational: Preset description — explains what this preset is for
            preset_desc = trd(PRESET_DESCRIPTIONS, "preset", preset_name, "")
            if preset_desc:
                desc_label = QLabel(preset_desc)
                desc_label.setWordWrap(True)
                desc_label.setStyleSheet(
                    f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; "
                    "padding: 2px 0px;"
                )
                card_layout.addWidget(desc_label)

            # N38 (Bayram, 2026-08-14): "guzel olsun" -- packages with a
            # matching Learn topic render as clickable links (accent
            # color + book icon), packages without one stay plain muted
            # text. Real coverage measured at ~53% across all presets --
            # far from all-or-nothing, so per-package links (not one
            # blanket "Learn More" button) is the only design that makes
            # sense here. Graceful degradation: no match, no link, no
            # error -- matches Conflict Manager's same pattern.
            pkg_label = QLabel(self._build_preset_pkg_html(packages))
            pkg_label.setTextFormat(Qt.RichText)
            pkg_label.setWordWrap(True)
            pkg_label.setOpenExternalLinks(False)
            pkg_label.setStyleSheet(f"font-size: {self._c()['fs_small']}px;")
            pkg_label.linkActivated.connect(self._on_preset_pkg_link_clicked)
            card_layout.addWidget(pkg_label)

            install_btn = QPushButton(
                f"{tr('install')} "
                + tr("n_packages_paren").format(n=len(packages)))
            # Quiet: thirty filled buttons on one page point nowhere.
            install_btn.setObjectName("secondary")
            install_btn.setToolTip(
                tr("install_preset_tip").format(n=len(packages)))
            install_btn.clicked.connect(
                lambda checked, pkgs=packages, name=preset_name: self._install_packages(pkgs, hint_name=name)
            )
            card_layout.addStretch()
            buttons = QHBoxLayout()
            buttons.addWidget(install_btn, 1)

            uninstall_btn = QPushButton(f"🗑️ {tr('uninstall')}")
            uninstall_btn.setObjectName("danger")
            uninstall_btn.setVisible(False)
            uninstall_btn.setToolTip(tr("remove_preset_tip"))
            uninstall_btn.clicked.connect(
                lambda checked, pkgs=packages, name=preset_name: self._uninstall_preset(pkgs, name)
            )
            buttons.addWidget(uninstall_btn)

            copy_btn = QPushButton("📋")
            copy_btn.setFixedWidth(38)
            copy_btn.setStyleSheet("padding-left: 0px; padding-right: 0px;")
            copy_btn.setToolTip(tr("copy_command"))
            copy_btn.setAccessibleName(tr("copy_command"))
            copy_btn.setObjectName("secondary")
            copy_btn._preset_packages = packages  # store for dynamic tooltip update
            copy_btn.clicked.connect(
                lambda checked, pkgs=packages: self._copy_preset_command(pkgs)
            )
            buttons.addWidget(copy_btn)
            card_layout.addLayout(buttons)

            self._preset_cards[preset_name] = {
                "badge": badge,
                "install_btn": install_btn,
                "uninstall_btn": uninstall_btn,
                "copy_btn": copy_btn,
                "packages": packages,
            }

            self._presets_grid.addWidget(card, row // 2, row % 2)
            row += 1

        self._presets_grid.setRowStretch(row // 2 + 1, 1)
        scroll.setWidget(container)

        # ── Wire search filter ────────────────────────────────────────────
        # Store card frames keyed by preset name for show/hide
        self._preset_card_frames = {
            name: info["install_btn"].parentWidget()
            for name, info in self._preset_cards.items()
            if info["install_btn"].parentWidget() is not None
        }

        def _filter_presets(text):
            query = text.strip().lower()
            for name, card_widget in self._preset_card_frames.items():
                if not query:
                    card_widget.setVisible(True)
                    continue
                pkgs = self._preset_cards[name]["packages"]
                desc = trd(PRESET_DESCRIPTIONS, "preset", name, "")
                haystack = (name + " " + " ".join(pkgs) + " " + desc).lower()
                card_widget.setVisible(query in haystack)

        search_bar.textChanged.connect(_filter_presets)

        return outer

    def _update_preset_badges(self):
        """Update 'Installed' badge on presets."""
        if not hasattr(self, '_preset_cards'):
            return

        # Normalize installed names once
        if self.installed_package_names:
            normalized_installed = set()
            for p in self.installed_package_names:
                normalized_installed.add(p.lower().replace("-", "_").replace(".", "_"))
        else:
            normalized_installed = set()

        for preset_name, info in self._preset_cards.items():
            packages = info["packages"]
            badge = info["badge"]
            install_btn = info["install_btn"]
            uninstall_btn = info.get("uninstall_btn")

            if not normalized_installed:
                badge.setText("")
                install_btn.setText(
                    f"{tr('install')} "
                    + tr("n_packages_paren").format(n=len(packages)))
                install_btn.setEnabled(True)
                install_btn.setObjectName("secondary")
                install_btn.setStyleSheet("")
                if uninstall_btn:
                    uninstall_btn.setVisible(False)
                continue

            installed_count = sum(
                1 for p in packages
                if p.lower().replace("-", "_").replace(".", "_") in normalized_installed
            )

            if installed_count == len(packages):
                badge.setText(f"✅ {tr('installed')}")
                badge.setStyleSheet(f"color: {self._c()['success']}; font-size: {self._c()['fs_small']}px; font-weight: bold;")
                install_btn.setText(f"✅ {tr('installed') if tr('installed') != 'installed' else 'Installed'}")
                install_btn.setEnabled(False)
                # B183: was hardcoded "background:#313244; color:#a6e3a1"
                # (Catppuccin Mocha surface + pastel green) which stayed
                # dark on light themes. Use palette `secondary` (slightly
                # darker than card) + `success` (theme's "good" colour).
                _fg = self._c().get("success", "#a6e3a1")
                install_btn.setStyleSheet(
                    f"background-color: transparent; color: {_fg}; border-color: transparent;"
                )
                if uninstall_btn:
                    uninstall_btn.setVisible(True)
            elif installed_count > 0:
                badge.setText(f"⚡ {installed_count}/{len(packages)}")
                badge.setStyleSheet(themed(f"color: {self._c().get('warning', '#f9e2af')}; font-size: {self._c()['fs_small']}px; font-weight: bold;"))
                remaining = len(packages) - installed_count
                install_btn.setText(
                    f"{tr('install')} "
                    + tr("n_remaining_paren").format(n=remaining))
                install_btn.setEnabled(True)
                install_btn.setObjectName("secondary")
                install_btn.setStyleSheet("")
                if uninstall_btn:
                    uninstall_btn.setVisible(True)
            else:
                badge.setText("")
                install_btn.setText(
                    f"{tr('install')} "
                    + tr("n_packages_paren").format(n=len(packages)))
                install_btn.setEnabled(True)
                install_btn.setObjectName("secondary")
                install_btn.setStyleSheet("")
                if uninstall_btn:
                    uninstall_btn.setVisible(False)

    def _create_manual_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12)

        self.manual_info_label = QLabel(
            tr("enter_package_names_separated_by_spaces")
        )
        self.manual_info_label.setObjectName("subheader")
        self.manual_info_label.setWordWrap(True)
        layout.addWidget(self.manual_info_label)

        self.manual_input = QTextEdit()
        self.manual_input.setPlaceholderText(
            tr("numpy_pandas_matplotlib_scikit_learn_1")
        )
        layout.addWidget(self.manual_input)

        btn_layout = QHBoxLayout()

        copy_cmd_btn = QPushButton(f"📋 {tr('copy_command')}")
        copy_cmd_btn.setObjectName("secondary")
        copy_cmd_btn.setToolTip(tr("copy_install_command_tip"))
        copy_cmd_btn.clicked.connect(self._copy_install_command)
        btn_layout.addWidget(copy_cmd_btn)

        clear_btn = QPushButton(tr("clear"))
        clear_btn.setObjectName("secondary")
        clear_btn.clicked.connect(self.manual_input.clear)
        btn_layout.addWidget(clear_btn)

        btn_layout.addStretch()

        install_btn = QPushButton(plain(f"⚡ {tr('install_packages')}"))
        install_btn.setObjectName("success")
        install_btn.clicked.connect(self._install_manual)
        btn_layout.addWidget(install_btn)

        layout.addLayout(btn_layout)

        self.output_log = QTextEdit()
        self.output_log.setReadOnly(True)
        self.output_log.setMaximumHeight(200)
        self.output_log.setPlaceholderText(
            tr("install_output_placeholder"))
        self.output_log.setStyleSheet(
            f"QTextEdit {{ background-color: {self._c()['card']}; color: {self._c()['fg']}; "
            f"font-family: 'Consolas', 'Courier New', monospace; font-size: {self._c()['fs_small']}px; "
            f"border: 1px solid {self._c()['border']}; border-radius: 4px; padding: 4px; }}"
        )
        layout.addWidget(self.output_log)

        # Copy log button
        copy_log_row = QHBoxLayout()
        self._copy_log_btn = QPushButton(f"📋 {tr('copy_log')}")
        self._copy_log_btn.setObjectName("secondary")
        self._copy_log_btn.clicked.connect(self._copy_output_log)
        copy_log_row.addWidget(self._copy_log_btn)

        # B31: the output is kept per environment and survives restarts,
        # so there has to be a way to be rid of it.
        self._clear_log_btn = QPushButton(f"🗑️ {tr('clear_history')}")
        self._clear_log_btn.setObjectName("secondary")
        self._clear_log_btn.setToolTip(
            tr("clear_history_tip"))
        self._clear_log_btn.clicked.connect(self._clear_install_history)
        copy_log_row.addWidget(self._clear_log_btn)

        copy_log_row.addStretch()
        layout.addLayout(copy_log_row)

        return widget

