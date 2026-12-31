"""VenvStudio - Projects page (B43, stage 1).

Environments have had a page of their own since the beginning: a table, a
refresh, a create button, and everything you might do to one on a right-click.
Projects had none of that. File -> New Project made them and File -> Recent
Projects remembered them, and that was all -- created, then out of sight.

Bayram's framing: "Environment gibi, nasil ki orada env lari yonetip
kopyaliyabiliyoruz, Project sekmesinde de benzer seyler yapacagiz." So this is
the counterpart page, not a second menu.

Stage 1 is what this file does now: list projects, find ones VenvStudio did not
create, and open them. Stages 2-4 (per-project commands, clone/rename/delete,
and the project-to-environment link) are in the TODO.

WHAT COUNTS AS A PROJECT: a directory with a pyproject.toml. That is the file
uv, poetry, hatch and pdm all agree on; pixi may use pixi.toml instead, so both
are accepted. The tool is read from the file's contents rather than guessed
from the directory, because a directory tells you nothing and guessing wrongly
here would send a `poetry install` at a pdm project.
"""
import os
from src.gui.flow_layout import FlowLayout
from src.utils.i18n import tr, ui_text
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QMenu, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from src.utils.logger import get_logger
from src.utils.platform_utils import terminal_icon as _terminal_icon
from src.utils.platform_utils import fit_table_columns as _fit_cols

_log = get_logger("venvstudio.projects")

# B19: what a project IS lives in src/core/projects.py, without Qt, so that
# `vs project` and this page read the same answers.
from src.core import projects  # noqa: E402
from src.core.projects import (  # noqa: E402,F401
    _SCAN_DEPTH, detect_tool, env_location_of, env_roots,
    find_project_env, ask_tool_for_env, read_project_meta_name,
    dir_size, fmt_size, count_installed, _proj_cache_file,
    load_project_cache, save_project_cache, _dir_mtime,
    read_project_meta, apply_cached_env, scan_for_projects,
    UPDATE_NOTES, BUILD_NOTES)
from src.gui.off_ui import off_ui
from src.gui.icon_font import plain


class ProjectsPageMixin:
    """Mixin for MainWindow: the Projects page."""

    _TOOL_ICONS = {"uv": "\u26a1", "poetry": "\U0001f4dc", "hatch": "\U0001f423",
                   "pdm": "\U0001f4e6", "pixi": "\U0001f9ea", "": "\U0001f4c1"}

    def _create_projects_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        header = QHBoxLayout()
        title = QLabel(tr("projects"))
        title.setObjectName("header")
        header.addWidget(title)
        header.addStretch()

        _scan = QPushButton("🔍 " + tr("scan_for_projects"))
        _scan.setObjectName("secondary")
        _scan.setFixedHeight(36)
        _scan.setToolTip(
            tr("look_for_projects_on_disk_in"))
        _scan.clicked.connect(self._scan_projects)
        header.addWidget(_scan)

        # A scan that reaches too far is easy to make and tedious to undo one
        # row at a time -- Bayram's first scan pulled in four git checkouts.
        _clear = QPushButton("✖️ " + tr("clear_list"))
        _clear.setObjectName("secondary")
        _clear.setFixedHeight(36)
        _clear.setToolTip(
            tr("empty_the_list_no_folders_are"))
        _clear.clicked.connect(self._clear_project_list)
        header.addWidget(_clear)

        _refresh = QPushButton("🔄 " + tr("refresh"))
        _refresh.setObjectName("secondary")
        _refresh.setFixedHeight(36)
        # B150 (Bayram, 2026-09-17): he made a project by hand, pressed
        # Refresh, and it was not there. The behaviour is right -- Refresh
        # re-reads the projects already on the list and cannot know about one
        # it has never seen -- but the button said nothing, and "Refresh"
        # reads as "go and look".
        _refresh.setToolTip(
            tr("re_read_the_projects_already_listed"))
        _refresh.clicked.connect(self._refresh_projects)
        header.addWidget(_refresh)

        _new = QPushButton(plain("➕ " + tr("new_project_2")))
        _new.setObjectName("primary")
        _new.setFixedHeight(36)
        # WindowMenuMixin._new_project opens the dialog; reuse it rather than
        # writing a second path to the same place.
        _new.clicked.connect(self._on_new_project_clicked)
        header.addWidget(_new)
        layout.addLayout(header)


        self.projects_info = QLabel("")
        self.projects_info.setObjectName("subheader")
        self.projects_info.setWordWrap(True)
        layout.addWidget(self.projects_info)

        from src.gui.widgets import RowTable
        self.projects_table = RowTable(0, 8)
        # "Required" and "Installed" rather than "Deps" and "Env": Bayram read
        # the old pair twice and could not tell what either meant, which is a
        # fair verdict on a column called "Deps" showing a number and one
        # called "Env" showing a tick.
        self.projects_table.setHorizontalHeaderLabels(
            [tr("project"), tr("tool"), "Python", tr("required"), tr("installed"),
             tr("source"), tr("env_size"), tr("location_2")])
        _h = self.projects_table.horizontalHeader()
        # 300, and resizable: "test_pdm_project-copy" was cut to
        # "test_pdm_project-..." at 240, and a name you cannot read is the one
        # column that has to be legible.
        # Widths after the two size columns arrived: eight of them no longer
        # fit at the old sizes and Location was cut down to "C:...", which is
        # the one column that has to stay readable -- it is how two projects
        # with the same declared name are told apart.
        #
        # The numeric columns are narrowed to what their contents need (a
        # count, a size, a dash) and every one stays Interactive, so a wide
        # window can be redistributed by hand rather than by a guess made
        # here on one screen.
        _h.setSectionResizeMode(0, QHeaderView.Interactive)
        self.projects_table.setColumnWidth(0, 220)
        # Source and Env Size hold things like "1.2 MB" and "352.0 B"
        # with a header above them that is wider still -- 85 and 90 cut
        # them to "588...." and "352....". 120 fits the longest value
        # these produce ("1023.9 GB") with room for the header.
        for _i, _w in ((1, 90), (2, 95), (3, 80), (4, 85), (5, 120), (6, 120)):
            _h.setSectionResizeMode(_i, QHeaderView.Interactive)
            self.projects_table.setColumnWidth(_i, _w)
        _h.setSectionResizeMode(7, QHeaderView.Stretch)
        self.projects_table.horizontalHeader().setMinimumSectionSize(60)
        # B269: the numbers above were measured against the English headers.
        # "Env Size" is 8 characters, "Ortam Boyutu" is 12, and at 120 the
        # Turkish one was cut in half. Raise any column whose own header
        # needs more room; nothing is ever narrowed.
        _fit_cols(self.projects_table)
        self.projects_table.verticalHeader().setVisible(False)
        from src.gui.widgets import PathElideMiddleDelegate
        self._proj_path_delegate = PathElideMiddleDelegate(self.projects_table)
        self.projects_table.setItemDelegateForColumn(7, self._proj_path_delegate)
        self.projects_table.setWordWrap(False)
        self.projects_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.projects_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.projects_table.setSelectionMode(QAbstractItemView.SingleSelection)
        # Same treatment as the environments table (B183 there): 16px, bold,
        # roomy rows. Two tables of the same kind should not read differently.
        self.projects_table.verticalHeader().setDefaultSectionSize(48)
        self.projects_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.projects_table.customContextMenuRequested.connect(
            self._show_project_context_menu)
        # B46: double-click opens Packages, not a terminal. Looking at what
        # is installed is the commoner intent, and the terminal is one
        # right-click away.
        self.projects_table.itemDoubleClicked.connect(
            lambda _i: self._proj_open_packages())
        self.projects_table.itemSelectionChanged.connect(
            self._update_project_buttons)
        # B193: the command panel outlived the selection it described.
        # Environments had a hide-on-selection-change path (dead on one of
        # its two routes, fixed in main_window); this page had none at all,
        # so the panel sat there describing whatever was last acted on.
        #
        # `clicked` and a key filter, NOT itemSelectionChanged: B148 was
        # exactly the lesson that a refresh moving the selection is not the
        # user doing it, and hiding the panel underneath a refresh would be
        # the same bug wearing the opposite coat.
        self.projects_table.clicked.connect(self._on_proj_user_interaction)
        self.projects_table.installEventFilter(self)
        layout.addWidget(self.projects_table, 1)

        # ── Command Reference panel (B49) ────────────────────────────────
        # The Environments page has had this since the beginning and Projects
        # had nothing like it: the command a button is about to run, shown in
        # full before it runs. That is the first pillar of this product, and
        # leaving it off the page where the commands are least familiar --
        # `pdm add`, `hatch env create`, `uv sync` -- was the wrong way round.
        #
        # Hidden until an action populates it, exactly as the other page does.
        from PySide6.QtWidgets import QTextEdit as _QTE, QWidget as _QW
        self._proj_cmd_panel = _QW()
        _pcl = QVBoxLayout(self._proj_cmd_panel)
        _pcl.setContentsMargins(0, 0, 0, 0)
        _pcl.setSpacing(6)

        # B115: these three carried hard-coded Catppuccin Mocha hex values --
        # #89b4fa, #f9e2af, #181825, #cdd6f4 -- so the panel stayed dark
        # whatever theme was chosen. They read the palette now, and
        # _restyle_projects_table re-applies them on every theme change.
        self._proj_cmd_title = QLabel("💡 " + tr("command_reference"))
        _pcl.addWidget(self._proj_cmd_title)

        self._proj_cmd_live = QLabel("\u25b6")
        self._proj_cmd_live.setWordWrap(True)
        self._proj_cmd_live.setTextInteractionFlags(Qt.TextSelectableByMouse)
        _pcl.addWidget(self._proj_cmd_live)

        self._proj_cmd_hints = _QTE()
        self._proj_cmd_hints.setReadOnly(True)
        self._proj_cmd_hints.setFixedHeight(160)
        _pcl.addWidget(self._proj_cmd_hints)

        self._proj_cmd_panel.setVisible(False)
        layout.addWidget(self._proj_cmd_panel)

        # B120: styled HERE, not at line 779 where the table is built. The
        # call used to sit up there and the panel widgets do not exist yet at
        # that point, so hasattr() was False and the panel got no styles at
        # all -- which is why it looked nothing like the Environments one.
        self._restyle_projects_table()

        # B46: an action bar, as the Environments page has had all along.
        #
        # Everything here was reachable only by right-clicking, which is fine
        # for the occasional action and wrong for the ones you use constantly.
        # Four to begin with -- the ones a project needs day to day. Sync is
        # first because it is the command you run most: it makes the
        # environment match what the project declares.
        #
        # NOT copied from Environments, and why: "Make Default" means nothing
        # for a project, and "Rename (Full)" would have to change the folder,
        # [project] name, the src/ package directory and every
        # [project.scripts] entry together -- doing half of that breaks the
        # project.
        _actions = FlowLayout()

        self._pbtn_sync = QPushButton("↻️  " + tr("sync"))
        self._pbtn_sync.setFixedHeight(38)
        self._pbtn_sync.setToolTip(
            tr("install_what_this_project_declares_using"))
        self._pbtn_sync.clicked.connect(self._proj_sync)
        _actions.addWidget(self._pbtn_sync)

        # B46: Update and Build, next to Sync because they are the same kind
        # of act -- run the project's own tool in the project's directory.
        self._pbtn_run = QPushButton("▶️  " + tr("run"))
        self._pbtn_run.setObjectName("secondary")
        self._pbtn_run.setFixedHeight(38)
        self._pbtn_run.setToolTip(
            tr("run_a_command_inside_this_project"))
        self._pbtn_run.clicked.connect(self._proj_run)
        _actions.addWidget(self._pbtn_run)

        self._pbtn_update = QPushButton("⬆️  " + tr("update"))
        self._pbtn_update.setObjectName("secondary")
        self._pbtn_update.setFixedHeight(38)
        self._pbtn_update.setToolTip(
            tr("upgrade_dependencies_within_the_ranges_the"))
        self._pbtn_update.clicked.connect(self._proj_update)
        _actions.addWidget(self._pbtn_update)

        self._pbtn_build = QPushButton("📦  " + tr("build"))
        self._pbtn_build.setObjectName("secondary")
        self._pbtn_build.setFixedHeight(38)
        self._pbtn_build.setToolTip(tr("build_a_wheel_and_a_source"))
        self._pbtn_build.clicked.connect(self._proj_build)
        _actions.addWidget(self._pbtn_build)

        self._pbtn_add = QPushButton("➕  " + tr("add_package"))
        self._pbtn_add.setObjectName("secondary")
        self._pbtn_add.setFixedHeight(38)
        self._pbtn_add.setToolTip(
            tr("add_a_dependency_writes_pyproject_toml"))
        self._pbtn_add.clicked.connect(self._proj_add_selected)
        _actions.addWidget(self._pbtn_add)

        self._pbtn_pkgs = QPushButton("📦  " + tr("packages"))
        self._pbtn_pkgs.setObjectName("secondary")
        self._pbtn_pkgs.setFixedHeight(38)
        self._pbtn_pkgs.clicked.connect(self._proj_open_packages)
        _actions.addWidget(self._pbtn_pkgs)

        self._pbtn_term = QPushButton(tr("open_terminal_2").format(terminal_icon=_terminal_icon()))
        self._pbtn_term.setObjectName("secondary")
        self._pbtn_term.setFixedHeight(38)
        self._pbtn_term.clicked.connect(self._proj_open_terminal)
        _actions.addWidget(self._pbtn_term)

        # B49: the rest of what Environments offers, minus what a project has
        # no use for. "Make Default" means nothing here -- there is no default
        # project -- and Environments' two Rename buttons collapse into one,
        # because a project's folder name, [project] name, src/ package
        # directory and [project.scripts] entries all refer to each other and
        # renaming half of them leaves it broken.
        self._pbtn_clone = QPushButton("📋 " + tr("clone"))
        self._pbtn_clone.setObjectName("secondary")
        self._pbtn_clone.setFixedHeight(38)
        self._pbtn_clone.clicked.connect(self._clone_project)
        _actions.addWidget(self._pbtn_clone)

        self._pbtn_rename = QPushButton("✏️ " + tr("rename"))
        self._pbtn_rename.setObjectName("secondary")
        self._pbtn_rename.setFixedHeight(38)
        self._pbtn_rename.setToolTip(
            tr("rename_the_folder_and_the_project"))
        self._pbtn_rename.clicked.connect(self._rename_project)
        _actions.addWidget(self._pbtn_rename)

        self._pbtn_export = QPushButton("📤 " + tr("export_menu"))
        self._pbtn_export.setObjectName("secondary")
        self._pbtn_export.setFixedHeight(38)
        _emenu = QMenu(self._pbtn_export)
        _emenu.addAction("📄 " + tr("requirements_txt_from_the_environment"),
                         lambda: self._export_project("requirements"))
        _emenu.addAction("📋 " + tr("copy_pyproject_toml_to_clipboard"),
                         lambda: self._export_project("pyproject"))
        _emenu.addSeparator()
        _emenu.addAction("📋 " + tr("copy_the_project_s_own_commands"),
                         lambda: self._export_project("commands"))
        self._pbtn_export.setMenu(_emenu)
        _actions.addWidget(self._pbtn_export)

        self._pbtn_delete = QPushButton("🗑️ " + tr("delete"))
        self._pbtn_delete.setObjectName("danger")
        self._pbtn_delete.setFixedHeight(38)
        self._pbtn_delete.setToolTip(tr("delete_the_project_folder_from_disk"))
        self._pbtn_delete.clicked.connect(self._delete_project)

        _action_row = QHBoxLayout()
        _action_row.addLayout(_actions, 1)
        _action_row.addWidget(self._pbtn_delete, 0, Qt.AlignTop)
        layout.addLayout(_action_row)

        self._refresh_projects()
        self._update_project_buttons()
        return page

    def _on_new_project_clicked(self):
        """Open the New Project dialog, then show the result here.

        B43: the dialog lives in WindowMenuMixin (File -> New Project). This
        page reuses it and refreshes afterwards, so a project created from
        either place appears in both.
        """
        try:
            self._new_project()
        except Exception as e:
            _log.warning(f"[Projects] new-project dialog failed: {e!r}")
            return
        self._refresh_projects()

    # ── Data ──────────────────────────────────────────────────────────────

    def _known_project_paths(self) -> list:
        """Recorded projects, newest first, dropping any that are gone."""
        try:
            entries = self.config.get("recent_projects", []) or []
        except Exception:
            entries = []
        out = []
        for e in entries:
            if isinstance(e, dict) and os.path.isdir(e.get("path", "")):
                out.append(e["path"])
        return out

    def _refresh_projects(self):
        """Redraw the table from what is already recorded -- no disk walk.

        B103: that sentence is not true and the timing below is here to prove
        it. read_project_meta() walks both the source tree and the
        environment of every project, and it runs twice per refresh: once in
        _fill_projects_table and again in the summary loop underneath. With
        845 MB in pixi_project_1 alone that is not free. Nothing measured it,
        so "the Projects tab feels slow" stayed an opinion for three
        sessions -- exactly what happened with the startup step whose label
        named the two placeholders beside the work instead of the work.
        """
        # NOT _t: line 933 below does `for _t in sorted(_by_tool)` and would
        # shadow the module, leaving _t a string by the time the total is
        # computed. Measured the hard way -- this crashed the Projects page.
        import time as _perf
        _p0 = _perf.perf_counter()
        paths = self._known_project_paths()
        # B58/B103: read each project ONCE and hand the result to both the
        # table and the summary below. Reading twice was half the cost of
        # this function, and the disk cache underneath makes the remaining
        # read nearly free when nothing changed.
        metas = {_pp: read_project_meta(_pp) for _pp in paths}
        save_project_cache()
        _p_paths = _perf.perf_counter()
        self._fill_projects_table(paths, metas)
        _p_table = _perf.perf_counter()
        _n = len(paths)
        if not _n:
            self.projects_info.setText(
                tr("no_projects_create_one_or_press"))
            return

        # B46: a summary line like the Environments page has -- grouped by
        # tool, with sizes, and a total. The sizes are already computed for
        # the table, so this costs nothing extra.
        _by_tool, _by_loc, _src_total, _env_total = {}, {}, 0, 0
        for _p in paths:
            _m = metas[_p]
            if not _m["has_env"]:
                apply_cached_env(_m, self._cached_env_for(_p))
            _t = _m["tool"] or "other"
            _g = _by_tool.setdefault(_t, {"n": 0, "src": 0, "env": 0})
            _g["n"] += 1
            _g["src"] += _m["src_bytes"]
            _g["env"] += _m["env_bytes"]
            _src_total += _m["src_bytes"]
            _env_total += _m["env_bytes"]
            # B64: and where that disk actually is.
            _loc = env_location_of(_p, _m.get("env_path", ""))
            _lg = _by_loc.setdefault(os.path.normcase(_loc),
                                     {"disp": _loc, "n": 0, "bytes": 0})
            _lg["n"] += 1
            _lg["bytes"] += _m["src_bytes"] + _m["env_bytes"]

        _parts = [tr("lbl.n_projects").format(n=_n)]
        for _t in sorted(_by_tool):
            _g = _by_tool[_t]
            _parts.append(
                f"{_t}  \u2022  {_g['n']}  \u2022  "
                f"{fmt_size(_g['src'] + _g['env'])}")

        # B64: one chip per place, busiest first so the order does not follow
        # dict insertion. Beyond three the rest folds into one chip and the
        # tooltip lists every location in full -- the same shape env_list.py
        # settled on in v1.6.53, and _shorten_location is borrowed from it
        # rather than written a second time.
        try:
            from src.gui.env_list import _shorten_location
        except Exception:
            def _shorten_location(p, max_len=34):
                return p
        _locs = sorted(_by_loc.values(),
                       key=lambda g: (-g["bytes"], g["disp"].lower()))
        for _lg in _locs[:3]:
            _parts.append(
                f"{_shorten_location(_lg['disp'])}  \u2022  "
                f"{tr('lbl.n_projects').format(n=_lg['n'])}  \u2022  {fmt_size(_lg['bytes'])}")
        _rest = _locs[3:]
        if _rest:
            _parts.append(
                f"{tr('lbl.n_more_locations').format(n=len(_rest))}  \u2022  "
                f"{tr('lbl.n_projects').format(n=sum(g['n'] for g in _rest))}  \u2022  "
                f"{fmt_size(sum(g['bytes'] for g in _rest))}")

        _parts.append(
            f"{tr('lbl.total')}  \u2022  {fmt_size(_src_total + _env_total)}  "
            + tr("lbl.size_split").format(src=fmt_size(_src_total), env=fmt_size(_env_total)))
        self.projects_info.setText("        ".join(_parts))
        # B64: the row folds after three locations, so the untruncated list --
        # full paths, not the elided form -- goes in the tooltip.
        self.projects_info.setToolTip("\n".join(
            f"{_lg['disp']}  \u2022  {tr('lbl.n_projects').format(n=_lg['n'])}  \u2022  "
            f"{fmt_size(_lg['bytes'])}" for _lg in _locs))

        # B150: say what just happened, and what it did NOT do. Refresh
        # re-reads what is on the list; a project made outside VenvStudio is
        # not on it yet and cannot appear here however many times the button
        # is pressed. Bayram pressed it, saw nothing, and reasonably concluded
        # the application had missed something.
        try:
            self.statusBar().showMessage(
                tr("refreshed_project_s_use_scan_for").format(n=_n), 6000)
        except Exception:
            pass

        _p_end = _perf.perf_counter()
        _log.info(
            f"[Projects] refresh: {(_p_end - _p0) * 1000:.0f} ms total  "
            f"({_n} project(s))  |  paths {(_p_paths - _p0) * 1000:.0f} ms  "
            f"| table {(_p_table - _p_paths) * 1000:.0f} ms  "
            f"| summary {(_p_end - _p_table) * 1000:.0f} ms")

    def _scan_projects(self):
        """Walk the likely places and add whatever is found (B43)."""
        from src.utils.platform_utils import browse_start_dir
        from PySide6.QtWidgets import QApplication

        _roots = []
        try:
            from src.gui.project_dialog import NewProjectDialog
            _roots.append(NewProjectDialog.default_project_dir())
            _last = self.config.get("last_project_dir", "")
            if _last:
                _roots.append(_last)
        except Exception:
            pass
        # B43: the home directory is NOT scanned by default.
        #
        # It was, and it swept in every git checkout on the machine -- VenvStudio
        # itself, its backup copy, LLMcompoz, dictz. All real Python projects
        # with a pyproject.toml, so not wrong exactly, but not what anyone means
        # by "my projects" either; every one of them showed an empty Tool
        # column, because none is managed by uv, poetry, pdm or pixi.
        #
        # The project directory is the right default. Anywhere else, the user
        # can say so.
        # B54: Cancel means cancel.
        #
        # It used to mean "scan the project folder instead", which is a second
        # action hidden behind the button that stops the first -- and it left
        # the summary line reading "scan found 5, 0 new" where the sizes and
        # per-tool groups had been. Bayram pressed Cancel and lost the header.
        #
        # The project folder is already the default the dialog opens at, so
        # accepting it is one keypress and needs no hidden meaning.
        from PySide6.QtWidgets import QFileDialog
        _extra = QFileDialog.getExistingDirectory(
            self, tr("dlg.scan_which_folder"),
            browse_start_dir(_roots[0] if _roots else ""))
        if not _extra:
            return
        _roots = [_extra]

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            found = scan_for_projects(_roots)
        finally:
            QApplication.restoreOverrideCursor()

        _known = {os.path.normcase(p) for p in self._known_project_paths()}
        _new = [p for p in found if os.path.normcase(p) not in _known]

        # Everything found is recorded, so a project only has to be discovered
        # once. Scanning is the slow path; the table should not need it twice.
        for _p in _new:
            self._record_project(_p)

        _log.info(f"[Projects] scan: {len(found)} found, {len(_new)} new")
        self._refresh_projects()

        # B54: report the scan in the STATUS BAR, not over the summary.
        #
        # Overwriting projects_info threw away the sizes and the per-tool
        # groups that _refresh_projects had just computed, and nothing put
        # them back until the next refresh.
        try:
            self.statusBar().showMessage(
                tr("scan_found_new").format(len=len(found), p1=len(_new)), 8000)
        except Exception:
            pass

    def _restyle_projects_table(self):
        """Re-apply the table's own stylesheet for the current theme.

        B115: this used to run once, inside _create_projects_page, with the
        colours of whatever theme was active then. Switching to a light theme
        repainted everything around the table and left the table itself
        holding the dark theme's greys on white -- Bayram could not read his
        own project list.

        Called from _apply_theme as well as at build time, so there is one
        place that decides what this table looks like.
        """
        if not hasattr(self, "projects_table"):
            return
        self.projects_table.setStyleSheet(
            self._env_table_style(indent=10))

        # B120: the same styles as the Environments panel, from the same
        # function. They were written out twice and drifted -- the hints box
        # was 16px here and 18px there, which is what Bayram saw as the two
        # panels not matching.
        if hasattr(self, "_proj_cmd_title"):
            from src.gui.styles import cmd_panel_styles
            _t, _l, _h = cmd_panel_styles(self._c())
            self._proj_cmd_title.setStyleSheet(_t)
            self._proj_cmd_live.setStyleSheet(_l)
            self._proj_cmd_hints.setStyleSheet(_h)

    def _fill_projects_table(self, paths, metas=None):
        """B58: `metas` lets the caller hand over what it already read.

        _refresh_projects used to call this, which reads every project, and
        then read every project AGAIN for the summary line underneath.
        Measured: table 1025 ms, summary 901 ms -- the same disk walk twice,
        which is why the two halves were almost exactly equal.
        """
        t = self.projects_table
        t.setRowCount(0)

        # B43: set the font on every cell, as the environments table does.
        # The stylesheet alone was not enough there either (B183) -- Qt's font
        # cascade lets a default win in places -- and copying the table's own
        # font rather than building a bare QFont() keeps the QSS pixel size and
        # avoids the setPointSize(-1) warning a fresh QFont produces.
        # N88: this table also takes its size from a stylesheet in pixels, so
        # a plain QFont(t.font()) copy would carry pointSize -1 and Qt would
        # warn when it came to draw the cells.
        from src.utils.platform_utils import bold_font_from as _bold_font
        # B46: sorting off while the rows go in. With it on, every
        # insertRow re-sorts what is there so far and the rows visibly
        # shuffle as the table fills.
        from src.gui.table_sort import (
            make_sortable as _sortable, size_item as _size_item,
            version_item as _ver_item, number_item as _num_item)
        t.setSortingEnabled(False)
        _name_font = _bold_font(t)
        _name_font.setBold(True)
        _cell_font = _bold_font(t)
        _cell_font.setBold(False)
        for row, path in enumerate(paths):
            meta = (metas or {}).get(path) or read_project_meta(path)
            # A path the tool told us about earlier counts too, so poetry and
            # hatch projects stop showing a dash once they have been opened.
            if not meta["has_env"]:
                apply_cached_env(meta, self._cached_env_for(path))
            t.insertRow(row)

            _icon = self._TOOL_ICONS.get(meta["tool"], "\U0001f4c1")
            name = QTableWidgetItem(f"{_icon}  {meta['name']}")
            name.setData(Qt.UserRole, path)
            name.setFont(_name_font)
            t.setItem(row, 0, name)

            _tool = QTableWidgetItem(meta["tool"] or "\u2014")
            if not meta["tool"]:
                _tool.setToolTip(
                    tr("a_pyproject_toml_with_no_recognised"))
            _tool.setFont(_cell_font)
            t.setItem(row, 1, _tool)

            _py = _ver_item(meta["python"] or "\u2014")
            _py.setFont(_cell_font)
            t.setItem(row, 2, _py)

            # "0" rather than a dash: an empty dependencies list is a fact
            # about the project, while a dash reads as "not known".
            _dep = _num_item(
                str(meta["deps"]) if meta.get("has_deps_key") else "\u2014")
            _dep.setFont(_cell_font)
            _dep.setToolTip(
                tr("dependencies_this_project_declares_in_pyproject"))
            t.setItem(row, 3, _dep)

            # Installed: how many packages are actually in the project's
            # environment, and a dash when there is no environment yet. The
            # tooltip names the path, because for poetry it is nowhere obvious.
            if meta["has_env"]:
                _inst = _num_item(str(meta["installed"]))
                _inst.setToolTip(
                    tr("packages_installed_in").format(p0=meta['installed'], p1=meta['env_path']))
            else:
                _inst = _num_item("\u2014")
                _inst.setToolTip(
                    tr("no_environment_yet_run_the_project"))
            _inst.setFont(_cell_font)
            t.setItem(row, 4, _inst)

            _src = _size_item(
                fmt_size(meta["src_bytes"]) if meta["src_bytes"] else "\u2014",
                meta["src_bytes"])
            _src.setFont(_cell_font)
            _src.setToolTip(
                tr("the_project_s_own_files_the"))
            t.setItem(row, 5, _src)

            # B147: three states, not two. A hollow directory is not the same
            # as no directory, and showing the same dash for both is how
            # Bayram spent a while wondering why his uv project had vanished
            # from Quick Launch while .venv sat there in the file manager.
            _broken = meta.get("env_broken") or ""
            _envsz = _size_item(
                fmt_size(meta["env_bytes"]) if meta["env_bytes"]
                else ("\u26a0 " + tr("broken") if _broken else "\u2014"),
                meta["env_bytes"])
            _envsz.setFont(_cell_font)
            if meta["env_path"]:
                _envsz.setToolTip(str(meta["env_path"]))
            elif _broken:
                _envsz.setToolTip(
                    tr("the_directory_is_there_but_holds").format(broken=_broken, p1=meta.get('tool') or 'The tool', p2=_broken))
            else:
                _envsz.setToolTip(tr("no_environment_yet"))
            t.setItem(row, 6, _envsz)

            _loc = QTableWidgetItem(path)
            _loc.setFont(_cell_font)
            try:
                _loc.setForeground(QColor(self._c()["fg_muted"]))
            except Exception:
                pass
            t.setItem(row, 7, _loc)

        # B46: the header sorts the table from here on. No column is
        # sorted here -- the rows keep the order the scan produced, so
        # switching this on changes nothing the user did not ask for.
        _sortable(t)

    # ── Actions ───────────────────────────────────────────────────────────

    def _selected_project_path(self) -> str:
        rows = self.projects_table.selectionModel().selectedRows()
        if not rows:
            return ""
        item = self.projects_table.item(rows[0].row(), 0)
        return (item.data(Qt.UserRole) if item else "") or ""

    def _show_project_context_menu(self, pos):
        item = self.projects_table.itemAt(pos)
        if item is None:
            return
        self.projects_table.selectRow(item.row())
        _path = self._selected_project_path()
        if not _path:
            return

        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{ font-size: {self._c()['fs_base']}px; }} "
            f"QMenu::item {{ padding: 6px 20px; }}")
        # B43: the packages question, answered where the rest of the
        # application answers it. A project has an environment; that
        # environment has packages; VenvStudio already has a page for those.
        # Always enabled. Disabling it on `has_env` looked careful and was
        # wrong: has_env only reflects the GUESS, so poetry and hatch projects
        # -- the very ones that need the tool to be asked -- had the action
        # greyed out, and the code that would have asked sits behind the click
        # it could no longer receive. Clicking now either opens the packages,
        # asks the tool, or explains what to run. All three beat a dead entry.
        menu.addAction("📦  " + tr("packages_4"), self._proj_open_packages)

        # Offered on its own too, so "set this project up" does not have to be
        # discovered by clicking something else first.
        _meta_for_menu = read_project_meta(_path)
        if not _meta_for_menu["has_env"] and \
                not self._cached_env_for(_path) and \
                _meta_for_menu["tool"] in self._SYNC_CMD:
            _cmd = " ".join(self._SYNC_CMD[_meta_for_menu["tool"]])
            _act = menu.addAction(
                "⚙️  " + tr("create_environment_2").format(cmd=_cmd),
                lambda: self._create_project_env(_path, _meta_for_menu))
            if not _meta_for_menu.get("deps"):
                # Offering it would produce nothing and say so afterwards.
                _act.setEnabled(False)
                _act.setToolTip(
                    tr("this_project_declares_no_dependencies_so"))
        # B43: adding a dependency is the thing a project is for, and the
        # only command that does it correctly -- writing pyproject.toml AND
        # installing -- is the tool's own `add`. pip would install the package
        # and leave the project declaring nothing.
        if _meta_for_menu["tool"] in self._ADD_CMD:
            menu.addAction(
                "➕  " + tr("add_package_2").format(p0=' '.join(self._ADD_CMD[_meta_for_menu['tool']])),
                lambda: self._proj_add_package(_path, _meta_for_menu))

        menu.addSeparator()
        # N96: the same glyph the toolbar button uses. This one was
        # written out by hand -- U+1F4BB, a laptop -- so it kept the old
        # look after terminal_icon() was settled everywhere else. Four
        # places now go through the one function.
        menu.addAction(tr("open_terminal_3").format(terminal_icon=_terminal_icon()),
                       self._proj_open_terminal)
        menu.addAction("📂  " + tr("open_folder"), self._proj_open_folder)
        menu.addSeparator()
        menu.addAction("📋  " + tr("clone_project"), self._clone_project)
        menu.addSeparator()

        # The two removals are deliberately worded to be told apart at a
        # glance, and separated from each other. One forgets a row; the other
        # destroys someone's work. Putting them side by side with similar
        # labels is how the wrong one gets clicked.
        menu.addAction("✖️  " + tr("remove_from_list_keep_files"),
                       self._forget_project)
        _del = menu.addAction("🗑️  " + tr("delete_from_disk"),
                              self._delete_project)
        try:
            from PySide6.QtGui import QColor as _QC
            _del.setToolTip(tr("permanently_deletes_the_project_folder"))
        except Exception:
            pass
        menu.exec(self.projects_table.viewport().mapToGlobal(pos))

    def _proj_open_packages(self):
        """Open this project's environment on the Packages page.

        B43: Bayram's question -- "bunlarin icinde de paketler yuklenemeyecek
        mi?" -- and he is right that it should be the same screen. A project
        has an environment; that environment has packages; VenvStudio already
        has a page for those, and everything it offers there (install, remove,
        catalog, presets) works on whatever environment the panel is pointed at.

        The first attempt searched the Environments table for a matching row,
        which could never work: project environments are not in that table.
        `Documents/vs_projects/first_project/.venv` is not under the venv base
        directory, and poetry's live in its own cache. So it found nothing and
        showed a warning instead of doing the job.

        set_venv is the actual door -- the same call _on_env_selected makes.
        """
        _path = self._selected_project_path()
        if not _path:
            return
        _meta = read_project_meta(_path)
        _env = _meta.get("env_path", "") or self._cached_env_for(_path)

        # Guessing covers uv, pdm and pixi, which keep the environment inside
        # the project. Poetry and hatch do not, and poetry hashes the absolute
        # path into the directory name -- so for those, ask the tool. Once.
        # An empty dependency list means there is nothing for the tool to do,
        # so asking it costs a subprocess to learn what pyproject.toml already
        # said.
        if not _env and _meta.get("deps") and \
                _meta["tool"] in ("poetry", "hatch", "pdm"):
            from PySide6.QtWidgets import QApplication
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                _env = ask_tool_for_env(_path, _meta["tool"])
            finally:
                QApplication.restoreOverrideCursor()
            if _env:
                self._cache_env_for(_path, _env)

        if not _env:
            # B43: create it here rather than telling the user to go and do it.
            #
            # The first version printed "run `poetry install` in the project
            # folder" and Bayram's reply was the right one: why are we making
            # the user run these? An application whose whole purpose is to keep
            # people out of the terminal should not send them there for the one
            # step that stands between them and the thing they asked for.
            #
            # It still ASKS first -- these commands download packages and can
            # take minutes -- and it shows exactly what it will run, because
            # that is the other half of the bargain.
            _env = self._create_project_env(_path, _meta)
            if not _env:
                return

        _panel = getattr(self, "package_panel", None)
        if _panel is None:
            QMessageBox.warning(
                self, tr("packages"), tr("the_packages_page_is_not_available"))
            return

        try:
            # Tell the panel what it is looking at: the tool comes from
            # pyproject.toml, which is better than anything the panel could
            # infer from a directory called ".venv".
            _panel.set_venv(Path(_env),
                            env_type=_meta["tool"] or "venv",
                            label=_meta["name"])
            self.selected_env = _meta["name"]
            self._switch_page(0)

            # B148b (Bayram): opening a project's packages moved the panel but
            # left the Quick Launch dropdown showing whatever was there before
            # -- his screenshot has the header on "test" and the dropdown on
            # "dl". The buttons act on the PANEL, so they were right; the
            # dropdown was the part that lied, which is worse than being
            # wrong, because it is the thing a user reads to know where they
            # are.
            try:
                self._sync_ql_selector_for_env(Path(_env), _meta["name"])
            except Exception:
                pass
            try:
                self.statusBar().showMessage(
                    tr("packages_for_project").format(p0=_meta['name'], env=_env))
            except Exception:
                pass
            _log.info(f"[Projects] packages for {_meta['name']} -> {_env}")
        except Exception as e:
            _log.warning(f"[Projects] could not open packages: {e!r}")
            QMessageBox.warning(self, tr("packages"), f"{type(e).__name__}: {e}")

    _SYNC_CMD = projects.SYNC_CMD


    _LOCK_FILE = projects.LOCK_FILE

    _RUN_CMD = projects.RUN_CMD

    _UPDATE_CMD = projects.UPDATE_CMD

    _BUILD_CMD = projects.BUILD_CMD

    _ADD_CMD = projects.ADD_CMD

    def _proj_sync(self):
        """Install what the selected project declares, with its own tool.

        B46: the command a project needs most often. `uv sync`, `poetry
        install`, `pdm install` -- each reads the project's lockfile and makes
        the environment match it.

        Shares _create_project_env, which already asks first, shows the
        command, runs it and finds the environment afterwards. A second
        implementation would drift from that one within a release.
        """
        _path = self._selected_project_path()
        if not _path:
            return
        _meta = read_project_meta(_path)
        if _meta.get("tool") not in self._SYNC_CMD:
            QMessageBox.information(
                self, tr("no_tool"),
                tr("has_no_recognised_project_tool_so").format(p0=_meta['name']))
            return
        self._run_project_command(
            _path, _meta, self._SYNC_CMD[_meta["tool"]], "Sync")

    @staticmethod
    def _lock_state(project_dir, tool: str) -> tuple:
        """(state, explanation): see src/core/projects.py."""
        return projects.lock_state(project_dir, tool)

    @staticmethod
    def _project_scripts(project_dir) -> list:
        """Console scripts the project declares, from pyproject.toml.

        B46. "Run" with nothing to run is a button that opens a dialog asking
        what to run -- the project already says, in [project.scripts] and in
        Poetry's older [tool.poetry.scripts]. Reading them turns a prompt
        into a menu.

        Returns names only; the value (module:function) is what the tool
        resolves, not us.
        """
        _f = Path(project_dir) / "pyproject.toml"
        if not _f.is_file():
            return []
        try:
            try:
                import tomllib as _t
            except ModuleNotFoundError:                        # Python < 3.11
                import tomli as _t                             # type: ignore
            _d = _t.loads(_f.read_text(encoding="utf-8"))
        except Exception:
            return []
        _out = []
        for _sec in (_d.get("project", {}).get("scripts", {}),
                     _d.get("tool", {}).get("poetry", {}).get("scripts", {})):
            if isinstance(_sec, dict):
                _out += [k for k in _sec if k not in _out]
        return _out

    def _proj_run(self):
        """Run something inside the project's environment, IN A TERMINAL.

        B46. This cannot go through _run_project_command: that captures
        output and waits up to 900 seconds, so `uv run` on anything that
        serves -- a dev server, a notebook, a REPL -- would freeze the window
        for a quarter of an hour with nothing on screen.

        A terminal is also the honest place for it. The output belongs to the
        program being run, not to VenvStudio, and Ctrl-C has to reach it.
        """
        _path = self._selected_project_path()
        if not _path:
            return
        _meta = read_project_meta(_path)
        _tool = _meta.get("tool") or ""
        _base = self._RUN_CMD.get(_tool)
        if not _base:
            QMessageBox.information(
                self, tr("run_not_available"),
                tr("has_no_run_command").format(p0=_tool or 'This project'))
            return

        from PySide6.QtWidgets import QInputDialog
        _scripts = self._project_scripts(_path)
        _what, _ok = QInputDialog.getItem(
            self, f"{' '.join(_base)} \u2026",
            "What should run inside this project's environment?\n\n"
            + ("Declared in pyproject.toml:" if _scripts
               else "This project declares no scripts \u2014 type a command:"),
            _scripts + ["python", "python -i", "pytest"],
            0, True)
        if not _ok or not str(_what).strip():
            return

        import shlex
        _argv = list(_base) + shlex.split(str(_what).strip())
        try:
            from src.gui.platform_utils import launch_in_terminal
            _env = None
            _envp = _meta.get("env_path")
            if _envp:
                try:
                    from src.gui.launcher_run import env_aware_environ
                    _env = env_aware_environ(Path(_envp))
                except Exception:
                    _env = None
            _ok2 = launch_in_terminal(_argv, cwd=str(_path), env=_env)
        except Exception as _e:
            _ok2 = False
            _log.warning(f"[Projects] run failed: {_e}")
        if not _ok2:
            QMessageBox.warning(
                self, tr("run"),
                tr("the_terminal_could_not_be_opened"))
            return
        self._show_project_command(
            " ".join(_argv),
            f"cd {_path}\n"
            f"# Runs inside this project's environment, in a terminal:\n"
            f"{' '.join(_argv)}\n"
            f"\n"
            f"# The terminal is not decoration -- the program's output is its\n"
            f"# own, and Ctrl-C has to be able to reach it.")

    def _proj_update(self):
        """Upgrade dependencies with the project's own tool (B46).

        Not the same as Sync: sync installs what the lock file already says,
        update goes looking for newer versions inside the ranges the manifest
        declares. Which is why `pixi upgrade` is NOT what this runs -- that
        one rewrites the manifest itself.
        """
        self._proj_run_table(self._UPDATE_CMD, "Update", UPDATE_NOTES)

    def _proj_build(self):
        """Build a distribution with the project's own tool (B46)."""
        self._proj_run_table(self._BUILD_CMD, "Build", BUILD_NOTES)

    def _proj_run_table(self, table, label, notes):
        """Shared body for Update and Build.

        Both do the same three things -- find the selected project, look its
        tool up in a table, run it -- and the only difference is which table
        and what to say when the tool is missing from it. Writing that twice
        is how this file ended up with _SYNC_CMD and _ENV_CREATE holding the
        same five entries (B69).
        """
        _path = self._selected_project_path()
        if not _path:
            return
        _meta = read_project_meta(_path)
        _tool = _meta.get("tool") or ""
        _cmd = table.get(_tool)
        if not _cmd:
            QMessageBox.information(
                self, tr("not_available").format(label=label),
                notes.get(_tool)
                or ui_text("{project} uses {tool}, which has no such command: "
                           "{command}.",
                           project=_meta.get("name") or os.path.basename(_path),
                           tool=_tool or ui_text("no recognised tool"),
                           command=label))
            return
        self._run_project_command(_path, _meta, _cmd, label)

    def _proj_add_selected(self):
        """Add Package for the selected row (the toolbar's version)."""
        _path = self._selected_project_path()
        if not _path:
            return
        self._proj_add_package(_path, read_project_meta(_path))

    def _update_project_buttons(self):
        """Enable the action bar only when a row is selected (B46).

        Buttons that do nothing when pressed teach people not to trust them.
        Sync is disabled further when the project has no recognised tool,
        since there would be no command to run.
        """
        _path = self._selected_project_path()
        _has = bool(_path)
        for _b in (self._pbtn_pkgs, self._pbtn_term,
                   self._pbtn_clone, self._pbtn_rename, self._pbtn_export,
                   self._pbtn_delete):
            _b.setEnabled(_has)

        # B65: Add Package needs a tool that can actually add. Removing hatch
        # from _ADD_CMD alone would have left the button enabled and silently
        # doing nothing, which is worse than the error message it replaced.
        _add_tool = ""
        if _has:
            try:
                _add_tool = detect_tool(Path(_path))
            except Exception:
                _add_tool = ""
        _can_add = bool(self._ADD_CMD.get(_add_tool))
        self._pbtn_add.setEnabled(_has and _can_add)

        # B46: Update and Build follow the same rule -- a button that does
        # nothing when pressed teaches people not to trust the toolbar. Both
        # also show WHICH command they will run, as Sync does, because
        # "Build" alone says nothing and this is a teaching application.
        # B46 (Bayram: "pasif olmasi yerine gizlesen?"). Two different
        # situations, two different answers:
        #
        #   no row selected      -> the button is VISIBLE but disabled. There
        #                           is something to press, just nothing to
        #                           press it on yet.
        #   tool has no such     -> the button is HIDDEN. `pixi build` is not
        #   command                 a thing that exists; showing it greyed
        #                           out implies it might come back.
        #
        # The reason still has to reach the user, or hiding just makes it a
        # mystery -- so when a button is hidden, _show_project_command writes
        # the explanation into the Command Reference panel below.
        _rn = self._RUN_CMD.get(_add_tool)
        self._pbtn_run.setVisible(bool(_rn) or not _has)
        self._pbtn_run.setEnabled(_has and bool(_rn))
        self._pbtn_run.setText(
            f"\u25b6  {' '.join(_rn)} \u2026" if _rn else "\u25b6  " + tr("run"))

        _up = self._UPDATE_CMD.get(_add_tool)
        self._pbtn_update.setVisible(bool(_up) or not _has)
        self._pbtn_update.setEnabled(_has and bool(_up))
        self._pbtn_update.setText(
            f"\u2b06  {' '.join(_up)}" if _up else "\u2b06  " + tr("update"))
        self._pbtn_update.setToolTip(
            tr("upgrade_dependencies_within_the_ranges_the"))

        _bd = self._BUILD_CMD.get(_add_tool)
        self._pbtn_build.setVisible(bool(_bd) or not _has)
        self._pbtn_build.setEnabled(_has and bool(_bd))
        self._pbtn_build.setText(
            f"\U0001f4e6  {' '.join(_bd)}" if _bd else "\U0001f4e6  " + tr("build"))
        self._pbtn_build.setToolTip(
            tr("build_a_wheel_and_a_source"))

        # The reason a button vanished goes on the Sync button's tooltip --
        # NOT into the Command Reference panel. This method also runs right
        # after a command finishes (line ~2037), and writing there would wipe
        # the output the user just asked for.
        _why = []
        if _has and not _up:
            _why.append(UPDATE_NOTES.get(
                _add_tool, f"No update command for {_add_tool}."))
        if _has and not _bd:
            _why.append(BUILD_NOTES.get(
                _add_tool, f"No build command for {_add_tool}."))
        # B46: lock file state. Sync is what fixes it, so it goes on Sync --
        # and when the lock is stale the button says so in its label, because
        # a tooltip nobody hovers over is not a warning.
        _lock_note = ""
        if _has:
            _p = self._selected_project_path()
            if _p:
                _state, _expl = self._lock_state(_p, _add_tool)
                _lock_note = _expl
                if _state == "stale":
                    self._pbtn_sync.setText("↻️  " + tr("sync_2"))
                elif _state == "missing":
                    self._pbtn_sync.setText("↻️  " + tr("sync"))
        if _why or _lock_note:
            self._pbtn_sync.setToolTip(
                tr("hint.sync_installs_declared") + "\n\n"
                + "\n\n".join([x for x in ([_lock_note] + _why) if x]))
        self._pbtn_add.setToolTip(
            tr("hint.add_dep_own_tool")
            if _can_add else
            tr("hint.hatch_no_add")
            if _add_tool == "hatch" else
            tr("hint.no_tool_to_add"))

        if not _has:
            self._pbtn_sync.setEnabled(False)
            self._pbtn_sync.setText("↻️  " + tr("sync"))
            # B53: nothing selected, so the panel would be describing a
            # project the user is no longer looking at.
            try:
                self._proj_cmd_panel.setVisible(False)
            except Exception:
                pass
            return

        try:
            _meta = read_project_meta(_path)
        except Exception:
            self._pbtn_sync.setEnabled(False)
            return
        _tool = _meta.get("tool", "")
        _cmd = self._SYNC_CMD.get(_tool)
        self._pbtn_sync.setEnabled(bool(_cmd))
        # Name the command on the button: this is a tool that means to teach
        # what it runs, and "Sync" alone says nothing about which command.
        self._pbtn_sync.setText(
            f"\u21bb  {' '.join(_cmd)}" if _cmd else "\u21bb  Sync")
        self._pbtn_sync.setToolTip(
            tr("hint.run_cmd_in").format(cmd=" ".join(_cmd), path=_path) if _cmd
            else tr("hint.no_recognised_tool"))

        # B194 (Bayram, 2026-10-18): the panel no longer fills on selection.
        #
        # THIS REVERSES B53, which was Bayram's own request on 2026-09-04:
        # back then the panel stayed hidden until something was pressed and
        # the page read as though it had no command reference at all. The
        # call that used to sit here is what he asked for then.
        #
        # What changed is that it turned out to be indistinguishable, on
        # screen, from a panel reporting something that had just run: "ben
        # birsey calistirmadim ki!". Clicking a row produced a block of
        # commands that looked like a receipt for an action nobody took.
        #
        # The rule now, and it matches the Environments page exactly: the
        # panel appears when a command is RUN, and clears when the selection
        # moves elsewhere. Selection alone neither fills it nor is pretended
        # to be an action.
        #
        # _show_project_commands_for is deliberately left in place and
        # deliberately unreferenced. Restoring B53 is this one call; putting
        # those commands behind a button of their own would be a new one.

    def _show_project_commands_for(self, path, meta):
        """Fill the reference panel with this project's own commands (B53).

        NOT CALLED as of B194 (2026-10-18). It used to run on every
        selection change, which made a click look like it had executed
        something. Kept because the text it builds is correct and the
        decision to stop showing it is a product one, not a defect --
        see the note in _update_project_buttons.
        """
        _tool = meta.get("tool", "")
        if not _tool:
            self._show_project_command(
                f"cd {path}",
                "No recognised project tool.\n\n"
                "This directory has a pyproject.toml that names none of uv, "
                "poetry, pdm, hatch or pixi, so VenvStudio can open it but "
                "cannot drive it.")
            return

        _sync = self._SYNC_CMD.get(_tool)
        _add = self._ADD_CMD.get(_tool)
        _lines = [f"cd {path}", ""]
        if _sync:
            _lines.append(f"# Install what the project declares")
            _lines.append(" ".join(_sync))
            _lines.append("")
        if _add:
            _lines.append("# Add a dependency (writes pyproject.toml too)")
            _lines.append(" ".join(_add) + " <package>")
            _lines.append("")
        elif _tool == "hatch":
            # B65: hatch has no add command. Saying so beats leaving a gap
            # where every other tool shows a line.
            _lines.append("# hatch has no 'add' command \u2014 edit the manifest")
            _lines.append("#   [project]")
            _lines.append("#   dependencies = [\"<package>\"]")
            _lines.append("# the next 'hatch run' installs it")
            _lines.append("")

        _env = meta.get("env_path") or self._cached_env_for(path)
        if _env:
            _lines.append(f"# Environment")
            _lines.append(_env)
        else:
            _lines.append("# No environment yet -- the first install builds it")

        self._show_project_command(
            " ".join(_sync) if _sync else f"cd {path}",
            "\n".join(_lines))

    def _verify_packages(self, names, meta):
        """Check each name through the shared checker (B55).

        The dialogs live here because package_check has no Qt; the deciding
        does not, so the Manual Install tab asks the same questions with the
        same wording.
        """
        from PySide6.QtWidgets import QApplication
        from src.core.package_check import verify_many

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            return verify_many(names, self._ask_about_package,
                               tool=meta.get("tool", ""))
        finally:
            QApplication.restoreOverrideCursor()

    def _ask_about_package(self, name, suggestions):
        """A name PyPI does not know. Returns what to use, or None to abort."""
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

        # No close match: the catalog is small, so this is weak evidence --
        # the question is asked, not the install refused.
        if QMessageBox.question(
                self, tr("no_such_package"),
                "“" + tr("is_not_on_pypi_and_nothing").format(name=name),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No) != QMessageBox.Yes:
            return None
        return name

    def _proj_add_package(self, project_path, meta):
        """Add a dependency with the project's own tool."""
        from PySide6.QtWidgets import QInputDialog, QApplication
        import subprocess

        argv = list(self._ADD_CMD.get(meta.get("tool", ""), []))
        if not argv:
            return

        pkgs, ok = QInputDialog.getText(
            self, "Add Package",
            f"Packages to add to {meta['name']}:\n\n"
            f"    {' '.join(argv)} <packages>\n\n"
            f"Separate several with spaces.")
        if not ok or not pkgs.strip():
            return
        # B55: check the names before running anything.
        #
        # pixi and conda projects are exempt: `pixi add` resolves against
        # conda-forge, where the package set is different and a PyPI answer
        # would be the wrong authority.
        if meta.get("tool") != "pixi":
            _resolved = self._verify_packages(pkgs.split(), meta)
            if _resolved is None:
                return
            argv += _resolved
        else:
            argv += pkgs.split()

        self._show_project_command(
            " ".join(argv),
            f"Runs in: {project_path}\n\n"
            f"This writes the dependency into pyproject.toml AND installs it.\n"
            f"`pip install` would do only the second half, leaving the project "
            f"not declaring something it needs.")

        try:
            from src.core.tool_registry import ToolRegistry
            _exe = ToolRegistry.find(argv[0])
            if _exe:
                argv = [str(_exe)] + argv[1:]
        except Exception:
            pass

        try:
            from src.utils.logger import banner_command
            banner_command(" ".join(argv),
                           context=f"Add packages ({meta['name']})")
        except Exception:
            pass

        try:
            from src.utils.platform_utils import subprocess_args
            _kw = subprocess_args()
        except Exception:
            _kw = {}

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            _log.info(f"[Projects] {' '.join(argv)}")
            # B52 (Bayram, 2026-09-04): decode as UTF-8, not the console's
            # code page.
            #
            # With text=True and no encoding, Windows decodes with cp1252 and
            # pixi's error came back as
            #
            #     Error:   Ã— failed to solve requirements
            #       â”‚ 64'
            #       â”œâ”€â–¶ Request failed after 3 retries
            #
            # instead of ×, │ and ├─▶. Every one of these tools writes UTF-8;
            # the box-drawing characters they use for error trees are exactly
            # what cp1252 cannot represent. errors="replace" so a stray byte
            # never turns a tool's message into an exception of our own.
            r = off_ui(subprocess.run, argv, cwd=str(project_path), capture_output=True,
                               text=True, timeout=900,
                               encoding="utf-8", errors="replace", **_kw)
            _log.info(f"[Projects]   -> exit={r.returncode}")
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, tr("failed"), f"{type(e).__name__}: {e}")
            return
        finally:
            try:
                QApplication.restoreOverrideCursor()
            except Exception:
                pass

        if r.returncode != 0:
            _detail = (r.stderr or r.stdout or "").strip()
            QMessageBox.warning(self, tr("failed_3").format(p0=argv[0]),
                                _detail[:1500] or ui_text(
                                    "{tool} exited with code {code}.",
                                    tool=argv[0], code=r.returncode))
            return

        # The environment usually appears with the first dependency.
        _fresh = find_project_env(project_path, meta.get("tool", ""))
        if _fresh:
            self._cache_env_for(project_path, _fresh)
        self._refresh_projects()
        QMessageBox.information(
            self, tr("added"),
            "✅  " + tr("added_to_and_written_to_its").format(p0=pkgs.strip(), p1=meta['name']))

    def _run_project_command(self, project_path, meta, argv, what: str) -> str:
        """Run one of the project tool's commands, asking first.

        B46: shared by Sync and by Create Environment, which do the same thing
        from different buttons -- ask, show the command, run it, then look for
        the environment the tool has just built or updated. Two copies of this
        would have drifted; there are enough examples of that in this codebase.

        Returns the environment path afterwards, or "" if the user declined or
        the command failed.
        """
        from PySide6.QtWidgets import QApplication
        import subprocess

        argv = list(argv)
        _tool = meta.get("tool", "")

        # B49: show it in the panel too, so it stays readable after the
        # dialog is gone -- and stays there while the command runs.
        self._show_project_command(
            " ".join(argv),
            f"Runs in: {project_path}\n\n"
            f"Tool: {meta.get('tool') or 'unknown'}\n"
            f"Declared dependencies: {meta.get('deps', 0)}")

        if QMessageBox.question(
                self, f"{what}?",
                tr("venvstudio_will_run_in_this_resolves").format(p0=meta['name'], p1=' '.join(argv), project_path=project_path),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes) != QMessageBox.Yes:
            return ""

        # Never by bare name -- three bugs in this codebase came from that.
        try:
            from src.core.tool_registry import ToolRegistry
            _exe = ToolRegistry.find(argv[0])
            if _exe:
                argv = [str(_exe)] + argv[1:]
        except Exception:
            pass

        try:
            from src.utils.logger import banner_command
            banner_command(" ".join(argv),
                           context=f"{what} ({meta['name']})")
        except Exception:
            pass

        try:
            from src.utils.platform_utils import subprocess_args
            _kw = subprocess_args()
        except Exception:
            _kw = {}

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            _log.info(f"[Projects] {' '.join(argv)}")
            r = off_ui(subprocess.run, argv, cwd=str(project_path), capture_output=True,
                               text=True, timeout=900,
                               encoding="utf-8", errors="replace", **_kw)
            _log.info(f"[Projects]   -> exit={r.returncode}")
        except subprocess.TimeoutExpired:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(
                self, tr("timed_out"),
                tr("did_not_finish_within_fifteen_minutes").format(tool=_tool))
            return ""
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, tr("failed"), f"{type(e).__name__}: {e}")
            return ""
        finally:
            try:
                QApplication.restoreOverrideCursor()
            except Exception:
                pass

        if r.returncode != 0:
            _detail = (r.stderr or r.stdout or "").strip()
            _log.warning(f"[Projects] {what} failed: {_detail[:400]}")
            QMessageBox.warning(
                self, tr("could_not_finish").format(tool=_tool),
                _detail[:1500] or ui_text(
                    "{tool} exited with code {code}.", tool=_tool,
                    code=r.returncode))
            return ""

        _fresh = find_project_env(project_path, _tool) or \
            ask_tool_for_env(project_path, _tool)
        if _fresh:
            self._cache_env_for(project_path, _fresh)
        self._refresh_projects()

        # B54 (Bayram, 2026-09-04): do NOT let the refresh overwrite what just
        # happened.
        #
        # _update_project_buttons re-reads the selection and refills the panel
        # with the project's general commands, so the result of the command
        # that had just run vanished the instant it finished -- with no click
        # from the user, which is exactly how he described it.
        #
        # The buttons still need updating (the environment may exist now), so
        # the panel is restored afterwards with the outcome rather than the
        # generic listing.
        self._update_project_buttons()
        _outcome = (r.stdout or "").strip()
        self._show_project_command(
            " ".join(argv),
            f"\u2705 finished in {project_path}\n\n"
            + (_outcome[-1500:] if _outcome else "(the tool printed nothing)"))

        if not _fresh and not meta.get("deps"):
            QMessageBox.information(
                self, tr("nothing_to_install"),
                tr("declares_no_dependencies_so_had_nothing").format(p0=meta['name'], tool=_tool))
        return _fresh

    def _create_project_env(self, project_path, meta) -> str:
        """Build the project's environment with its own tool.

        B46: this is now a thin wrapper. Sync and Create Environment run the
        same shape of command and used to have their own copies of the ask,
        the run and the look-afterwards; both go through
        _run_project_command instead. Two copies of that would have drifted
        within a release, as several pairs in this codebase already have.
        """
        _tool = meta.get("tool", "")
        argv = self._SYNC_CMD.get(_tool)
        if not argv:
            QMessageBox.information(
                self, tr("no_environment_yet"),
                tr("has_no_environment_and_venvstudio_does").format(p0=meta['name']))
            return ""
        return self._run_project_command(
            project_path, meta, argv, "Create environment")

    def _cached_env_for(self, project_path) -> str:
        """An environment path previously answered by the tool itself."""
        try:
            _m = self.config.get("project_envs", {}) or {}
            _p = _m.get(os.path.normcase(str(project_path)), "")
            return _p if _p and os.path.isdir(_p) else ""
        except Exception:
            return ""

    def _cache_env_for(self, project_path, env_path):
        """Remember it, so the tool is asked once and not on every refresh."""
        try:
            _m = self.config.get("project_envs", {}) or {}
            if not isinstance(_m, dict):
                _m = {}
            _m[os.path.normcase(str(project_path))] = str(env_path)
            self.config.set("project_envs", _m)
            self.config.save()
        except Exception as e:
            _log.warning(f"[Projects] could not cache env path: {e!r}")

    def _proj_open_terminal(self):
        _path = self._selected_project_path()
        if not _path:
            return
        try:
            from src.utils.platform_utils import open_terminal_at

            # B51 (Bayram, 2026-09-03): every project terminal opened with
            # "The system cannot find the path specified".
            #
            # open_terminal_at defaults env_type to "venv" and this call passed
            # nothing, so it went looking for <project>/Scripts/activate.bat --
            # a file no project folder has. The environment is somewhere else
            # entirely, and for poetry it is in a cache directory.
            #
            # The function already knows every one of these tools by name
            # (poetry, pdm, hatch, pixi, conda) and builds the right command
            # for each: `poetry run`, `pixi shell`, and so on. It only had to
            # be told which one this is.
            #
            # An earlier attempt passed "system_tools", which cured the error
            # by removing the activation altogether -- Bayram's objection was
            # the right one. An activated shell is the point.
            _meta_t = read_project_meta(_path)
            _tool_t = _meta_t.get("tool", "")

            if _tool_t in ("poetry", "pdm", "hatch", "pixi"):
                _env_arg = _tool_t
            elif (_meta_t.get("env_path") or self._cached_env_for(_path)):
                # uv, or anything else keeping a plain virtualenv: the venv
                # branch is correct, and there is one to activate.
                _env_arg = "venv"
            else:
                # No environment yet -- there is nothing to activate, and
                # asking for one is exactly how the original error happened.
                _env_arg = "system_tools"

            if not open_terminal_at(_path, env_type=_env_arg):
                QMessageBox.warning(
                    self, tr("terminal"),
                    tr("a_terminal_could_not_be_opened").format(path=_path))
                return

            # B142: the Environments page explains this and Projects did not.
            # The line shown is the one that ran -- open_terminal_at records
            # it -- not a second copy written for display.
            from src.utils.platform_utils import last_terminal_command
            _ran = last_terminal_command()
            _name = _meta_t.get("name") or Path(_path).name
            if _ran:
                self._show_project_command(
                    _ran,
                    f"cd {_path}\n"
                    f"# What VenvStudio just ran to enter this project:\n"
                    f"{_ran}\n"
                    f"\n"
                    f"# The shell now sits in the PROJECT while the "
                    f"ENVIRONMENT is active.\n"
                    f"# {_tool_t or 'This tool'} reads pyproject.toml from the "
                    f"working directory,\n"
                    f"# so both have to be true at once -- which is why this "
                    f"is not simply\n"
                    f"# cd into the environment folder.\n"
                    f"\n"
                    f"# Leaving it again:\n"
                    f"deactivate")
        except Exception as e:
            QMessageBox.warning(self, tr("terminal"), f"{type(e).__name__}: {e}")

    def _proj_open_folder(self):
        _path = self._selected_project_path()
        if not _path:
            return
        try:
            from src.utils.platform_utils import open_folder
            ok, msg = open_folder(_path)
            if not ok:
                QMessageBox.warning(self, tr("open_folder"), msg)
                return

            # B142: which folder, and what is in it.
            import sys as _sys
            _opener = ("explorer" if _sys.platform == "win32"
                       else "open" if _sys.platform == "darwin"
                       else "xdg-open")
            _m = read_project_meta(_path)
            _tool = _m.get("tool") or ""
            self._show_project_command(
                f'{_opener} "{_path}"',
                f"{_opener} \"{_path}\"\n"
                f"\n"
                f"# This is the PROJECT, not the environment.\n"
                f"# pyproject.toml declares what the project needs;\n"
                f"# the packages themselves live in the environment, which "
                f"{_tool or 'the tool'}\n"
                f"# keeps somewhere else -- often a cache directory far from "
                f"here.\n"
                f"\n"
                f"# Worth reading:\n"
                f"#   pyproject.toml   the dependencies you asked for\n"
                f"#   *.lock           the exact versions that resolved to")
        except Exception as e:
            QMessageBox.warning(self, tr("open_folder"), f"{type(e).__name__}: {e}")

    def _hide_proj_cmd_panel(self):
        """Hide the Projects Command Reference panel (B193)."""
        try:
            self._proj_cmd_panel.setVisible(False)
        except Exception:
            pass
        self._proj_cmd_path = None

    def _on_proj_user_interaction(self, *args):
        """Clear the command panel when the user picks another project.

        B193. Called from the table's `clicked` signal and from the key
        filter in main_window -- both of which mean a person did this.
        A programmatic re-selection after a refresh reaches neither.
        """
        _p = getattr(self, "_proj_cmd_panel", None)
        if _p is None or not _p.isVisible():
            return
        _cur = self._selected_project_path()
        if not _cur:
            return
        if getattr(self, "_proj_cmd_path", None) != _cur:
            self._hide_proj_cmd_panel()

    def _show_project_command(self, command: str, hints: str = ""):
        """Put a command in the reference panel and reveal it (B49).

        The Environments page has shown its commands this way for a long time.
        Doing the same here matters more, not less: `pdm add`, `hatch env
        create` and `uv sync` are exactly the commands a reader is least
        likely to know already.
        """
        try:
            # B193: which project this panel is about, so a click on
            # another row can clear it.
            self._proj_cmd_path = self._selected_project_path()
            self._proj_cmd_live.setText(f"\u25b6  {command}")
            # B120: setPlainText was why this panel looked "renksiz, hic
            # anlasilmiyor" next to the Environments one. That panel builds
            # coloured HTML -- executable, arguments, comments each their own
            # colour, every command on its own strip -- and this one printed
            # a wall of single-colour text. The hints arrive as plain text
            # from a dozen call sites, so rather than rewrite all of them,
            # they are marked up here from the same builders the Environments
            # panel uses.
            self._proj_cmd_hints.setHtml(self._hints_to_html(hints or ""))
            self._proj_cmd_hints.setVisible(bool(hints))
            self._proj_cmd_panel.setVisible(True)
        except Exception:
            pass

    def _hints_to_html(self, hints: str) -> str:
        """Colour a block of plain-text command hints.

        The convention the callers already follow: a line starting with # is
        a comment, everything else is a command whose first word is the
        executable. That is enough to colour without changing a single call
        site.
        """
        from src.gui.styles import cmd_html
        import html as _h
        _b = cmd_html(self._c())
        _out = []
        for _raw in (hints or "").splitlines():
            _line = _raw.rstrip()
            if not _line.strip():
                continue
            if _line.lstrip().startswith("#"):
                _out.append(_b["note"](_h.escape(_line.lstrip("# ").rstrip())))
                continue
            _parts = _line.split(None, 1)
            _exe = _b["cmd"](_h.escape(_parts[0]))
            _rest = _b["arg"](_h.escape(_parts[1])) if len(_parts) > 1 else ""
            _out.append(_b["line"](_exe + (" " + _rest if _rest else "")))
        return "".join(_out)

    def _rename_project(self):
        """Rename the folder and the declared project name together.

        B49: Environments offers two kinds of rename -- folder only, or a full
        clone-and-delete. Neither shape fits a project, where the folder name,
        the [project] name, the src/ package directory and every
        [project.scripts] entry refer to one another. Renaming some of them
        leaves a project that cannot import itself.

        So this renames the folder and the [project] name, and says plainly
        what it did NOT touch, rather than pretending the job is finished.
        """
        from PySide6.QtWidgets import QInputDialog

        _path = self._selected_project_path()
        if not _path or not os.path.isdir(_path):
            return
        _meta = read_project_meta(_path)
        _old_dir = os.path.basename(_path)
        _parent = os.path.dirname(_path)

        name, ok = QInputDialog.getText(
            self, "Rename Project",
            f"Current folder:  {_old_dir}\n"
            f"Current name:    {_meta['name']}\n\n"
            f"New name:", text=_old_dir)
        if not ok or not name.strip() or name.strip() == _old_dir:
            return
        _new = name.strip()
        _dst = os.path.join(_parent, _new)
        if os.path.exists(_dst):
            QMessageBox.warning(
                self, tr("already_there"), tr("this_path_already_exists").format(dst=_dst))
            return

        self._show_project_command(
            f'mv "{_path}" "{_dst}"' if os.name != "nt"
            else f'move "{_path}" "{_dst}"',
            "The [project] name in pyproject.toml is updated to match.\n\n"
            "NOT changed, because other files import them by name:\n"
            "  \u2022 the src/ package directory\n"
            "  \u2022 [project.scripts] entries\n"
            "  \u2022 the environment, which is rebuilt on the next sync")

        try:
            os.rename(_path, _dst)
        except Exception as e:
            QMessageBox.critical(self, tr("rename_failed"), f"{type(e).__name__}: {e}")
            return

        try:
            _pp = os.path.join(_dst, "pyproject.toml")
            if os.path.isfile(_pp):
                with open(_pp, "r", encoding="utf-8") as fh:
                    _txt = fh.read()
                if _meta["name"]:
                    _txt = _txt.replace(f'name = "{_meta["name"]}"',
                                        f'name = "{_new}"', 1)
                    with open(_pp, "w", encoding="utf-8") as fh:
                        fh.write(_txt)
        except Exception as e:
            _log.warning(f"[Projects] renamed the folder but not the name: {e!r}")

        try:
            from src.utils.logger import banner_command
            banner_command(f'mv "{_path}" "{_dst}"',
                           context=f"Rename project ({_old_dir} \u2192 {_new})")
        except Exception:
            pass

        self._drop_project_record(_path)
        self._record_project(_dst)
        self._refresh_projects()
        _log.info(f"[Projects] renamed {_path} -> {_dst}")

    def _export_project(self, kind: str):
        """Export something useful about the project (B49).

        Not a copy of the Environments export menu: a project already declares
        its dependencies in pyproject.toml, so a requirements.txt of what it
        DECLARES would just be that file in a worse format. What is worth
        exporting is what is actually INSTALLED, which is a different list.
        """
        from PySide6.QtWidgets import QFileDialog, QApplication
        import subprocess

        _path = self._selected_project_path()
        if not _path:
            return
        _meta = read_project_meta(_path)

        if kind == "pyproject":
            _pp = os.path.join(_path, "pyproject.toml")
            if not os.path.isfile(_pp):
                QMessageBox.information(self, tr("export"),
                                        tr("this_project_has_no_pyproject_toml"))
                return
            try:
                QApplication.clipboard().setText(
                    open(_pp, encoding="utf-8").read())
                QMessageBox.information(
                    self, tr("copied_2"), tr("pyproject_toml_is_on_the_clipboard"))
            except Exception as e:
                QMessageBox.warning(self, tr("export"), f"{type(e).__name__}: {e}")
            return

        if kind == "commands":
            _tool = _meta.get("tool", "")
            _lines = []
            for _label, _table in (("Install", self._SYNC_CMD),
                                   ("Add a package", self._ADD_CMD)):
                _c = _table.get(_tool)
                if _c:
                    _lines.append(f"# {_label}\n{' '.join(_c)}")
            if not _lines:
                QMessageBox.information(
                    self, tr("export"),
                    tr("this_project_has_no_recognised_tool"))
                return
            _text = f"# {_meta['name']} \u2014 {_tool}\ncd {_path}\n\n" \
                    + "\n\n".join(_lines)
            QApplication.clipboard().setText(_text)
            self._show_project_command(f"cd {_path}", _text)
            QMessageBox.information(
                self, tr("copied_2"),
                tr("the_project_s_own_commands_are"))
            return

        # requirements: read the environment, not the declaration
        _env = _meta.get("env_path", "") or self._cached_env_for(_path)
        if not _env:
            QMessageBox.information(
                self, tr("no_environment_2"),
                tr("has_no_environment_yet_so_there").format(p0=_meta['name']))
            return

        _py = os.path.join(_env, "Scripts" if os.name == "nt" else "bin",
                           "python.exe" if os.name == "nt" else "python")
        if not os.path.isfile(_py):
            QMessageBox.warning(
                self, tr("export"),
                tr("no_interpreter_found_in").format(env=_env))
            return

        _dst, _ = QFileDialog.getSaveFileName(
            self, tr("dlg.export_requirements_txt"),
            os.path.join(_path, "requirements.txt"), tr("flt.text"))
        if not _dst:
            return

        self._show_project_command(f'"{_py}" -m pip freeze > "{_dst}"')
        try:
            from src.utils.platform_utils import subprocess_args
            _kw = subprocess_args()
        except Exception:
            _kw = {}
        try:
            r = off_ui(subprocess.run, [_py, "-m", "pip", "freeze"],
                               capture_output=True, text=True, timeout=60,
                               encoding="utf-8", errors="replace", **_kw)
            with open(_dst, "w", encoding="utf-8") as fh:
                fh.write(r.stdout)
        except Exception as e:
            QMessageBox.warning(self, tr("export_failed"), f"{type(e).__name__}: {e}")
            return

        try:
            from src.utils.logger import banner_command
            banner_command(f'pip freeze > "{_dst}"',
                           context=f"Export requirements ({_meta['name']})")
        except Exception:
            pass
        QMessageBox.information(self, tr("exported"), tr("written_to").format(dst=_dst))

    def _clone_project(self):
        """Copy a project to a new folder beside it.

        Copies the tree and drops the environment: `.venv` is a build product,
        tied to absolute paths inside its own `pyvenv.cfg`, and a copied one
        points at the original. The clone gets a fresh one the first time its
        tool is run, which is both correct and what the tool expects. The same
        goes for caches and version control -- a clone is a new project, not a
        second checkout of the old one's history.
        """
        from PySide6.QtWidgets import QInputDialog, QApplication
        import shutil

        _src = self._selected_project_path()
        if not _src or not os.path.isdir(_src):
            return

        _parent = os.path.dirname(_src)
        _base = os.path.basename(_src)
        _suggest = f"{_base}-copy"
        _n = 2
        while os.path.exists(os.path.join(_parent, _suggest)):
            _suggest = f"{_base}-copy{_n}"
            _n += 1

        name, ok = QInputDialog.getText(
            self, "Clone Project",
            f"Copy of:\n{_src}\n\nName for the clone:", text=_suggest)
        if not ok or not name.strip():
            return
        _dst = os.path.join(_parent, name.strip())
        if os.path.exists(_dst):
            QMessageBox.warning(
                self, tr("already_there"),
                tr("this_path_already_exists").format(dst=_dst))
            return

        _skip = shutil.ignore_patterns(
            ".venv", "venv", "__pycache__", ".git", ".mypy_cache",
            ".pytest_cache", ".ruff_cache", ".tox", ".nox", "dist", "build",
            "*.pyc", ".DS_Store")

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            shutil.copytree(_src, _dst, ignore=_skip, symlinks=True)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            _log.warning(f"[Projects] clone failed: {e!r}")
            QMessageBox.critical(self, tr("clone_failed"), f"{type(e).__name__}: {e}")
            return
        finally:
            try:
                QApplication.restoreOverrideCursor()
            except Exception:
                pass

        # Rename the project inside pyproject.toml as well, so the clone is
        # not a second row with the same name. Only the [project] name is
        # touched: [project.scripts] entries and the src/ package directory
        # keep the original name, because changing those would break the
        # imports they refer to. Anything deeper is the user's to do.
        try:
            _pp = os.path.join(_dst, "pyproject.toml")
            if os.path.isfile(_pp):
                with open(_pp, "r", encoding="utf-8") as fh:
                    _txt = fh.read()
                _old_name = read_project_meta(_src)["name"]
                _new_name = name.strip()
                if _old_name and _old_name != _new_name:
                    _txt = _txt.replace(f'name = "{_old_name}"',
                                        f'name = "{_new_name}"', 1)
                    with open(_pp, "w", encoding="utf-8") as fh:
                        fh.write(_txt)
        except Exception as e:
            _log.warning(f"[Projects] could not rename clone in pyproject: {e!r}")

        try:
            from src.utils.logger import banner_command
            banner_command(f'cp -r "{_src}" "{_dst}"'
                           if os.name != "nt" else
                           f'robocopy "{_src}" "{_dst}" /E /XD .venv .git __pycache__',
                           context=f"Clone project ({_base})")
        except Exception:
            pass

        self._record_project(_dst)
        _log.info(f"[Projects] cloned {_src} -> {_dst}")
        self._refresh_projects()
        QMessageBox.information(
            self, tr("cloned"),
            "✅  " + tr("the_environment_was_not_copied_it").format(p0=os.path.basename(_dst), dst=_dst))

    def _delete_project(self):
        """Delete the project folder from disk, after asking twice.

        Two gates, because this is the one action here that cannot be undone
        and the folder may hold work that exists nowhere else. The second gate
        asks for the project's name to be typed: a confirm dialog is answered
        reflexively, a name is not.
        """
        from PySide6.QtWidgets import QInputDialog, QApplication
        import shutil

        _path = self._selected_project_path()
        if not _path or not os.path.isdir(_path):
            return
        _name = os.path.basename(_path)

        if QMessageBox.warning(
                self, tr("delete_from_disk_2"),
                tr("permanently_delete_this_project_and_everything").format(path=_path),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No) != QMessageBox.Yes:
            return

        typed, ok = QInputDialog.getText(
            self, "Confirm deletion",
            f"Type the project name to confirm:\n\n{_name}")
        if not ok or typed.strip() != _name:
            if ok:
                QMessageBox.information(
                    self, tr("not_deleted"),
                    tr("the_name_did_not_match_so"))
            return

        try:
            from src.utils.logger import banner_command
            banner_command(f'rm -rf "{_path}"' if os.name != "nt"
                           else f'rmdir /s /q "{_path}"',
                           context=f"Delete project ({_name})")
        except Exception:
            pass

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            shutil.rmtree(_path)
        except Exception as e:
            _log.warning(f"[Projects] delete failed: {e!r}")
            QMessageBox.critical(self, tr("delete_failed"), f"{type(e).__name__}: {e}")
            return
        finally:
            QApplication.restoreOverrideCursor()

        _log.info(f"[Projects] deleted {_path}")
        self._drop_project_record(_path)
        self._refresh_projects()

    def _clear_project_list(self):
        """Forget every listed project. The folders themselves are untouched."""
        _n = len(self._known_project_paths())
        if not _n:
            return
        if QMessageBox.question(
                self, tr("clear_list_2"),
                tr("stop_listing_all_projects_no_folders").format(n=_n),
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            self.config.set("recent_projects", [])
            self.config.save()
        except Exception as e:
            _log.warning(f"[Projects] could not clear list: {e!r}")
        self._refresh_projects()

    def _record_project(self, path):
        """Add a project to the recorded list (used by clone and by scan)."""
        try:
            import datetime
            meta = read_project_meta(path)
            entries = self.config.get("recent_projects", []) or []
            if not isinstance(entries, list):
                entries = []
            entries = [e for e in entries
                       if not (isinstance(e, dict)
                               and os.path.normcase(e.get("path", ""))
                               == os.path.normcase(str(path)))]
            entries.insert(0, {
                "name": meta["name"], "path": str(path), "tool": meta["tool"],
                "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            })
            self.config.set("recent_projects", entries[:100])
            self.config.save()
        except Exception as e:
            _log.warning(f"[Projects] could not record {path}: {e!r}")

    def _drop_project_record(self, path):
        """Remove a project from the recorded list, leaving the disk alone."""
        try:
            entries = self.config.get("recent_projects", []) or []
            entries = [e for e in entries
                       if not (isinstance(e, dict)
                               and os.path.normcase(e.get("path", ""))
                               == os.path.normcase(str(path)))]
            self.config.set("recent_projects", entries)
            self.config.save()
        except Exception as e:
            _log.warning(f"[Projects] could not drop {path}: {e!r}")

    def _forget_project(self):
        """Drop it from the list. The directory itself is left alone.

        Deleting a project from disk is stage 3, and deliberately not offered
        yet: removing a row and removing someone's work should never be one
        click apart until the second one is properly guarded.
        """
        _path = self._selected_project_path()
        if not _path:
            return
        if QMessageBox.question(
                self, tr("remove_from_list"),
                tr("stop_listing_this_project_the_folder").format(path=_path),
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        self._drop_project_record(_path)
        self._refresh_projects()
