"""VenvStudio - MainWindow: Environment List Mixin
Environment table refresh, selection, and detail loading (moved from main_window.py).
"""
from src.utils.platform_utils import (  # B149
    env_context as _ectx, panel_env_label as _plbl)
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QApplication, QMenu, QMessageBox, QTableWidgetItem,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor, QAction

from src.gui.workers import EnvDetailWorker
from src.utils.i18n import tr
from src.utils.platform_utils import bold_font_from as _bold_font_from

# N-item (Bayram, 2026-08-18): the summary row used to collapse every env
# living outside base_dir into one vague "Other locations" chip, which sat
# oddly next to the concrete pipx/pdm/poetry chips and told the user nothing
# about WHERE those envs actually were. Now each distinct parent directory
# gets its own chip, and new locations simply appear as new chips.
def _shorten_location(path_str: str, max_len: int = 34) -> str:
    """Home-relative, middle-elided display form of a directory path.

    Full paths blow out the single-line summary row, so collapse the home
    directory to ~ and elide the middle of anything still too long. The
    untouched path goes in the label's tooltip instead.
    """
    import os as _os
    try:
        home = _os.path.expanduser("~")
        if home and path_str.lower().startswith(home.lower()):
            path_str = "~" + path_str[len(home):]
    except Exception:
        pass
    if len(path_str) <= max_len:
        return path_str
    keep = max_len - 1
    head = keep // 2
    return path_str[:head] + "\u2026" + path_str[-(keep - head):]


def _broken_env_tooltip(env, reason: str) -> str:
    """What to tell someone whose environment has lost its Python (B199).

    The old row said "0 packages" and nothing else, and the reasonable
    conclusion was that the environment was empty. It was not: Bayram's
    held 166 packages and 1.6 GB at the moment it was reported as empty,
    and he deleted it. The number and the reason both belong here.
    """
    _n = int(getattr(env, "package_count", 0) or 0)
    _lines = [f"{env.name} cannot run: its Python is missing.", "", reason, ""]
    if _n:
        _lines.append(f"Nothing has been lost -- {_n} package(s) are still "
                      f"on disk ({env.size}).")
        _lines.append("Install that Python version again and the environment "
                      "works as before. Or export this environment's "
                      "requirements and build a new one.")
        _lines.append("")
        _lines.append("Deleting it is the one thing that WOULD lose them.")
    else:
        _lines.append("No packages were found on disk either.")
    return "\n".join(_lines)


def _under_base(env_path, base_dir) -> bool:
    """Does this environment live in the base directory?

    B226 (Bayram, 2026-12-04). The summary row asked
    `str(e.path).startswith(_base_dir)`, which is true for a SIBLING whose
    name merely begins the same way. With the base directory at
    /home/bayram/venv, an environment in /home/bayram/venv-old was counted
    under the base directory -- so the base chip claimed environments and
    gigabytes that are not there, and the location chip that should have
    named /home/bayram/venv-old never appeared, because the same test put
    those environments in the wrong bucket at both ends.

    Comparing the path's parts rather than its characters is what makes
    "venv-old" a different directory from "venv" instead of a longer
    spelling of it. Windows is compared case-folded, because the
    filesystem is.
    """
    import os as _os
    try:
        _e = _os.path.normpath(str(env_path))
        _b = _os.path.normpath(str(base_dir))
    except Exception:
        return False
    if _os.name == "nt":
        _e, _b = _os.path.normcase(_e), _os.path.normcase(_b)
    if _e == _b:
        return True
    return _e.startswith(_b + _os.sep)


def _location_chips(other_envs, fmt_size, max_chips: int = 3):
    """Build one summary chip per distinct location, plus a tooltip line.

    Returns (chips, tooltip_lines). Locations are grouped by the env's
    PARENT directory, so C:/vs/ddd and C:/vs/eee share one "C:/vs" chip.
    Beyond max_chips the remainder is folded into a single overflow chip so
    a user with envs scattered across a dozen directories does not push the
    total off the end of the row -- the tooltip still lists every one.
    """
    import os as _os
    from pathlib import Path as _P

    groups = {}
    for e in other_envs:
        try:
            parent = str(_P(e.path).parent)
        except Exception:
            parent = str(e.path)
        key = _os.path.normcase(parent)
        if key not in groups:
            groups[key] = [parent, []]
        groups[key][1].append(e)

    # Busiest location first, then alphabetical, so the chip order is stable
    # across refreshes instead of following dict insertion order.
    items = sorted(groups.values(), key=lambda g: (-len(g[1]), g[0].lower()))

    chips = []
    for disp, lst in items[:max_chips]:
        chips.append(f"\U0001f4cd {_shorten_location(disp)}  \u2022  "
                     f"{len(lst)} env(s)  \u2022  {fmt_size(lst)}")
    rest = items[max_chips:]
    if rest:
        rest_envs = [e for _d, l in rest for e in l]
        chips.append(f"\U0001f4cd +{len(rest)} more location(s)  \u2022  "
                     f"{len(rest_envs)} env(s)  \u2022  {fmt_size(rest_envs)}")

    tooltip_lines = [f"{disp}  \u2022  {len(lst)} env(s)  \u2022  {fmt_size(lst)}"
                     for disp, lst in items]
    return chips, tooltip_lines


# N34 (2026-08-14): env-type-specific commands for the Environments
# table's right-click menu -- each (label, command) pair runs, in a
# real terminal, AFTER the env is activated the normal way (reuses
# open_terminal_at's run_after param, which already knows how to chain
# a command onto every terminal/platform/env-type combination). Falls
# back to the "venv" list for any type not explicitly listed here.
ENV_TYPE_COMMANDS = {
    "venv": [
        ("📋 pip list", "pip list"),
        ("🔄 pip list --outdated", "pip list --outdated"),
        ("🧊 pip freeze", "pip freeze"),
    ],
    "uv": [
        ("📋 pip list", "pip list"),
        ("🔄 pip list --outdated", "pip list --outdated"),
        ("🧊 pip freeze", "pip freeze"),
    ],
    "hatch": [
        ("📋 pip list", "pip list"),
        ("🔄 pip list --outdated", "pip list --outdated"),
    ],
    "pdm": [
        ("📋 pdm list", "pdm list"),
        ("📋 pip list", "pip list"),
    ],
    "poetry": [
        ("📋 poetry show", "poetry show"),
        ("📋 pip list", "pip list"),
    ],
    "conda": [
        ("📋 conda list", "conda list"),
        ("ℹ️ conda info", "conda info"),
    ],
    "pixi": [
        ("📋 pixi list", "pixi list"),
        ("📋 pip list", "pip list"),
    ],
    "pipx": [
        ("📋 pipx list", "pipx list"),
    ],
}


class EnvListMixin:
    """Mixin for MainWindow: environment table refresh, selection, detail loading."""

    def _update_env_summary(self):
        """Recompute just the header summary line (counts + GB) from the
        in-memory env list, without a full rescan. Called after add/delete
        so the top bar's total size updates immediately. Previously this
        method didn't exist and callers guarded with hasattr(), so the
        summary only changed on a full _refresh_env_list()."""
        try:
            from pathlib import Path as _Path
            base_key = getattr(self.venv_manager, "_base_key", None)
            from src.core.venv_manager import VenvManager
            envs = VenvManager._mem_envs.get(base_key, []) if base_key else []
            if not envs:
                return
            _base_dir = str(self.venv_manager.base_dir)
            _base_envs = [e for e in envs if _under_base(e.path, _base_dir)
                          and e.env_type not in ("poetry", "pipx", "hatch", "pdm", "pixi")]
            _poetry_envs = [e for e in envs if e.env_type == "poetry"]
            _pipx_envs   = [e for e in envs if e.env_type == "pipx"]
            _hatch_envs  = [e for e in envs if e.env_type == "hatch"]
            _pdm_envs    = [e for e in envs if e.env_type == "pdm"]
            _pixi_envs   = [e for e in envs if e.env_type == "pixi"]
            _other_envs = [e for e in envs
                           if not _under_base(e.path, _base_dir)
                           and e.env_type not in ("poetry", "pipx", "hatch", "pdm", "pixi")]

            def _fmt_size(lst):
                total = 0
                for e in lst:
                    s = e.size or "0 MB"
                    try:
                        n, u = s.strip().split()
                        mult = {"B":1,"KB":1024,"MB":1024**2,
                                "GB":1024**3,"TB":1024**4}.get(u, 1)
                        total += float(n) * mult
                    except Exception:
                        pass
                for unit in ("B", "KB", "MB", "GB", "TB"):
                    if total < 1024:
                        return f"{total:.1f} {unit}"
                    total /= 1024
                return "?"

            parts = [f"\U0001f4c2 {self.venv_manager.base_dir}  \u2022  "
                     f"{len(_base_envs)} env(s)  \u2022  {_fmt_size(_base_envs)}"]
            _loc_tooltip = []
            if _other_envs:
                _chips, _loc_tooltip = _location_chips(_other_envs, _fmt_size)
                parts.extend(_chips)
            if _poetry_envs:
                parts.append(f"\U0001f4dc poetry  \u2022  {len(_poetry_envs)} "
                             f"env(s)  \u2022  {_fmt_size(_poetry_envs)}")
            if _pipx_envs:
                parts.append(f"\U0001f4e6 pipx  \u2022  {len(_pipx_envs)} "
                             f"env(s)  \u2022  {_fmt_size(_pipx_envs)}")
            if _hatch_envs:
                parts.append(f"\U0001f3a9 hatch  \u2022  {len(_hatch_envs)} "
                             f"env(s)  \u2022  {_fmt_size(_hatch_envs)}")
            if _pdm_envs:
                parts.append(f"\U0001f4e6 pdm  \u2022  {len(_pdm_envs)} "
                             f"env(s)  \u2022  {_fmt_size(_pdm_envs)}")
            if _pixi_envs:
                parts.append(f"\U0001f986 pixi  \u2022  {len(_pixi_envs)} "
                             f"env(s)  \u2022  {_fmt_size(_pixi_envs)}")
            parts.append(f"\U0001f5c2 total  \u2022  {_fmt_size(envs)}")
            self.info_label.setText("        ".join(parts))
            self.info_label.setToolTip(
                "Environments outside the base directory:\n" + "\n".join(_loc_tooltip)
                if _loc_tooltip else "")
        except Exception:
            pass

    def _refresh_env_list(self, force: bool = False):
        """Phase 1: Load from cache instantly. Phase 2: fetch missing in background.
        If force=True (manual Refresh button), invalidates all caches first.
        """
        self._log.debug(f"_refresh_env_list called (force={force})")

        # Remember the selected environment across the rebuild. Clearing the
        # table drops the selection, and Qt then selects the first row, so a
        # refresh triggered while an install finished silently moved the user
        # to another environment. The next click -- "install it then" -- went
        # to the wrong env. The Quick Launch dropdown below already restores
        # its own selection this way.
        _keep_selected = ""
        try:
            _sel_row = self.env_table.currentRow()
            if _sel_row >= 0:
                _sel_item = self.env_table.item(_sel_row, 0)
                if _sel_item:
                    _keep_selected = _sel_item.text().strip()
        except Exception:
            pass

        self.env_table.setRowCount(0)

        # Manual refresh: invalidate all caches, show overlay, disable button
        if force:
            self.venv_manager.invalidate_all_caches()
            # Disable refresh button
            if hasattr(self, "_refresh_btn"):
                self._refresh_btn.setEnabled(False)
                self._refresh_btn.setText("⏳ Refreshing...")
            # Show prominent banner immediately
            self.loading_label.setText("🔄  Refreshing environments — please wait...")
            self.loading_label.setVisible(True)
            self.statusBar().showMessage("Refreshing environments...")
            # Force UI update so banner appears before heavy work starts
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()

        # Fast load — never skip_calc (pyvenv.cfg reading is fast, no subprocess)
        envs = self.venv_manager.list_venvs_fast(skip_calc=False)

        # ── Sort ──────────────────────────────────────────────────────────
        # _env_sort_column: -1=default(type-group→alpha), 0=Name, 1=Type,
        #   2=Path, 3=Runtime, 4=Packages, 5=Size, 6=Created
        _sort_col = getattr(self, "_env_sort_column", -1)
        _sort_asc = getattr(self, "_env_sort_asc", True)

        def _size_bytes(s):
            """Convert "12.3 MB" → float bytes for numeric sort."""
            try:
                n, u = (s or "0 B").strip().split()
                return float(n) * {"B":1,"KB":1024,"MB":1024**2,
                                   "GB":1024**3,"TB":1024**4}.get(u, 1)
            except Exception:
                return 0.0

        if _sort_col == -1:
            # Default: venv/uv/hatch/pdm/pixi first (alpha), poetry second (alpha), pipx last
            def _env_sort_key(e):
                if e.env_type == "pipx":
                    return (2, e.name.lower())
                elif e.env_type == "poetry":
                    return (1, e.name.lower())
                else:
                    return (0, e.name.lower())
            envs = sorted(envs, key=_env_sort_key)
        else:
            _col_key = {
                0: lambda e: e.name.lower(),
                1: lambda e: e.env_type.lower(),
                2: lambda e: str(e.path).lower(),
                3: lambda e: str(e.python_version or "").lower(),
                4: lambda e: int(e.package_count or 0),
                5: lambda e: _size_bytes(e.size),
                6: lambda e: e.created or "",
            }.get(_sort_col, lambda e: e.name.lower())
            envs = sorted(envs, key=_col_key, reverse=not _sort_asc)

        # ── Update header labels with sort indicator ───────────────────────
        _base_labels = ["Name", "Type", "Path", "Runtime", "Packages", "Size", "Created", "Default"]
        _hdr = self.env_table.horizontalHeader()
        for _ci, _lbl in enumerate(_base_labels):
            if _ci == _sort_col:
                _arrow = "  ▲" if _sort_asc else "  ▼"
                self.env_table.setHorizontalHeaderItem(
                    _ci, __import__('PySide6.QtWidgets', fromlist=['QTableWidgetItem']).QTableWidgetItem(_lbl + _arrow)
                )
            else:
                self.env_table.setHorizontalHeaderItem(
                    _ci, __import__('PySide6.QtWidgets', fromlist=['QTableWidgetItem']).QTableWidgetItem(_lbl)
                )

        # Also show loading if some envs are missing cache in normal load
        has_missing_cache = any(e.python_version == "..." for e in envs)
        if not force:
            self.loading_label.setVisible(has_missing_cache)
            if has_missing_cache:
                self.statusBar().showMessage("Loading environments...")
        self.env_table.setRowCount(len(envs))

        # Sync quick launch env selector
        if hasattr(self, "ql_env_selector"):
            current_ql = self.ql_env_selector.currentData()
            self.ql_env_selector.blockSignals(True)
            self.ql_env_selector.clear()
            self.ql_env_selector.addItem(tr("select_environment"), "")

            # B135 (Bayram): Quick Launch listed environments only, so a
            # project could not be reached from here at all -- and projects
            # are where most work starts.
            #
            # Two headings rather than one mixed list. This panel is narrow
            # and the two are not the same kind of thing: picking an
            # environment selects it, picking a project means "the
            # environment this project uses". Mixed together, `ml` and
            # `project_pdm` look alike and the wrong one gets clicked.
            _envs_valid = [e for e in envs if e.is_valid]
            if _envs_valid:
                self.ql_env_selector.addItem("\u2500\u2500 Environments", None)
                _i = self.ql_env_selector.count() - 1
                self.ql_env_selector.model().item(_i).setEnabled(False)
            for env in _envs_valid:
                self.ql_env_selector.addItem(f"  {env.name}", env.name)

            # Projects come from the cache built in v1.6.91 (1910 ms -> 11 ms),
            # which is what makes listing them here cheap enough to do on
            # every refresh.
            try:
                _projects = self._ql_project_entries(_envs_valid)
            except Exception:
                _projects = []
            if _projects:
                self.ql_env_selector.addItem("\u2500\u2500 Projects", None)
                _i = self.ql_env_selector.count() - 1
                self.ql_env_selector.model().item(_i).setEnabled(False)
                # B148c: keep the name and the tool beside the path. The
                # dropdown only carries one value per row, and set_venv needs
                # three -- without the label the header says "Environment:
                # px_test" for something the Projects page calls a project,
                # and without the tool the panel guesses from a directory
                # named ".pixi/envs/default".
                if not hasattr(self, "_ql_project_meta"):
                    self._ql_project_meta = {}
                for _pname, _ename, _tool in _projects:
                    self.ql_env_selector.addItem(
                        f"  \U0001f4c1 {_pname}  ({_tool})", _ename)
                    self._ql_project_meta[str(_ename)] = (_pname, _tool)
            idx = self.ql_env_selector.findData(current_ql)
            if idx >= 0:
                self.ql_env_selector.setCurrentIndex(idx)
            else:
                # Previously selected env no longer exists — clear QL buttons
                self.ql_env_selector.setCurrentIndex(0)
                self._rebuild_ql_buttons(set())
            self.ql_env_selector.blockSignals(False)

        _type_labels = {
            "venv":         "🐍 venv",
            "uv":           "⚡ uv",
            "poetry":       "📜 Poetry",
            "pipx":         "📦 pipx",
            "conda":        "🦎 Conda",
            "system_tools": "🗂 Tools",
            "hatch":        "🏗️ Hatch",
            "pdm":          "📦 PDM",
            "pixi":         "🌊 Pixi",
        }
        # B183: previously hardcoded pastel Catppuccin Mocha colours, which
        # were illegible on a light background. Pick darker, saturated
        # versions for light themes and the original pastels for dark
        # themes. We detect light vs dark by looking at the active 'bg'
        # palette colour — light themes have a near-white bg.
        _is_light_theme = False
        try:
            _bg = (self._c().get("bg") or "").lower()
            _bg_hex = _bg.lstrip("#")
            if len(_bg_hex) >= 6:
                _r = int(_bg_hex[0:2], 16)
                _g = int(_bg_hex[2:4], 16)
                _b = int(_bg_hex[4:6], 16)
                _is_light_theme = (_r * 299 + _g * 587 + _b * 114) / 1000 > 128
            self._log.debug(
                f"env_table colours: bg={_bg!r} → light_theme={_is_light_theme}"
            )
        except Exception as _e:
            self._log.debug(f"env_table colour detection failed: {_e}")
        # Cached so the async detail-ready handler (rows filled in later
        # from a background scan) can match this same styling instead of
        # falling back to Qt's unstyled default (N24: async-updated rows
        # had a different font/colour than rows painted synchronously here).
        self._is_light_theme = _is_light_theme
        if _is_light_theme:
            _type_colors = {
                "uv":           "#8a6d00",  # darker amber, more contrast on white
                "poetry":       "#5b2c6f",  # very deep purple
                "pipx":         "#0c5a72",  # very dark teal
                "conda":        "#1b5e20",  # dark forest green
                "system_tools": None,
            }
            _path_color_default = "#333333"  # nearly black
        else:
            _type_colors = {
                "uv":           "#f9e2af",
                "poetry":       "#cba6f7",
                "pipx":         "#89dceb",
                "conda":        "#a6e3a1",
                "system_tools": None,
            }
            _path_color_default = "#bac2de"

        # Bold font used for ALL columns (B183 — previously only name was
        # bold, other columns looked anaemic next to it on light themes)
        # B174 fix: copy from table's current font (which honours QSS pixel-size).
        # Bare QFont() yields a Windows default whose pointSize() is -1, which
        # triggers QFont::setPointSize(-1) warnings during Qt's font cascade.
        _row_font = _bold_font_from(self.env_table)
        _row_font.setBold(True)
        self._row_font = _row_font

        for i, env in enumerate(envs):
            etype = getattr(env, "env_type", "venv")
            # B199: an environment whose interpreter has gone missing. It is
            # still a venv and still holds its packages, so it is NOT shown
            # as a tools folder and NOT shown as empty.
            _broken = bool(getattr(env, "broken", False))
            _breason = str(getattr(env, "broken_reason", "") or "")
            _danger = self._c().get("danger", "#f38ba8")

            # ── Name column ──
            name_item = QTableWidgetItem(f"  {env.name}")
            _color = _type_colors.get(etype)
            if _broken:
                name_item.setForeground(QColor(_danger))
                name_item.setToolTip(_broken_env_tooltip(env, _breason))
            elif etype == "system_tools":
                name_item.setForeground(QColor(self._c().get("accent", "#89b4fa")))
                name_item.setToolTip("System tools environment — install R, RStudio, Ollama, DBeaver etc. from Launch tab")
            elif _color:
                name_item.setForeground(QColor(_color))
                name_item.setToolTip(f"{_type_labels.get(etype, etype)} environment")
            elif not env.is_valid:
                name_item.setForeground(Qt.red)
                name_item.setToolTip("Invalid environment (Python not found)")
            elif _is_light_theme:
                # Default venv on light theme — needs a dark fg too
                name_item.setForeground(QColor("#1f2937"))
            name_item.setFont(_row_font)
            self.env_table.setItem(i, 0, name_item)

            # ── Type column ──
            # B199: the type cell is where the eye lands after the name, so
            # it carries the warning. etype stays the real one underneath --
            # delete, clone and rename all read it from UserRole.
            _type_text = ("⚠️ Needs Python" if _broken
                          else _type_labels.get(etype, "🐍 venv"))
            type_item = QTableWidgetItem(f"  {_type_text}")
            type_item.setData(Qt.UserRole, etype)  # store raw env_type for deletion etc.
            if _broken:
                type_item.setForeground(QColor(_danger))
                type_item.setToolTip(_broken_env_tooltip(env, _breason))
            elif _color:
                type_item.setForeground(QColor(_color))
            elif etype == "system_tools":
                type_item.setForeground(QColor(self._c().get("accent", "#89b4fa")))
            elif _is_light_theme:
                type_item.setForeground(QColor("#1f2937"))
            type_item.setFont(_row_font)
            self.env_table.setItem(i, 1, type_item)

            # ── Path column ──
            _full_path = str(env.path)
            _display_path = _full_path
            path_item = QTableWidgetItem(f"  {_display_path}")
            path_item.setToolTip(_full_path)
            path_item.setForeground(QColor(_path_color_default))
            path_item.setFont(_row_font)
            self.env_table.setItem(i, 2, path_item)

            # ── Runtime column: Python version or "----" ──
            _rv = str(env.python_version).strip()
            if _rv and _rv not in ("Unknown", "?", "..."):
                # B199: the version still comes from pyvenv.cfg, which needs
                # no interpreter to read. Saying "Python 3.13.13 (missing)"
                # names the thing to reinstall; "----" named nothing.
                _runtime_str = (f"  Python {_rv}  (missing)" if _broken
                                else f"  Python {_rv}")
            else:
                _runtime_str = "  ----"
            _runtime_item = QTableWidgetItem(_runtime_str)
            _runtime_item.setFont(_row_font)
            if _broken:
                _runtime_item.setForeground(QColor(_danger))
                _runtime_item.setToolTip(_breason)
            elif _is_light_theme:
                _runtime_item.setForeground(QColor("#1f2937"))
            self.env_table.setItem(i, 3, _runtime_item)

            pkg = str(env.package_count) if env.package_count else "0"
            _pkg_item = QTableWidgetItem(f"  {pkg}")
            _pkg_item.setFont(_row_font)
            if _broken:
                # B199: counted off disk, because pip cannot be run without
                # the interpreter. Worth saying where the number came from.
                _pkg_item.setToolTip(
                    "Counted from site-packages on disk. pip could not be "
                    "asked -- that needs the interpreter, which is missing.")
            if _is_light_theme:
                _pkg_item.setForeground(QColor("#1f2937"))
            self.env_table.setItem(i, 4, _pkg_item)

            _size = env.size if env.size and env.size not in ("N/A", "?", "...") else "0 MB"
            _size_item = QTableWidgetItem(f"  {_size}")
            _size_item.setFont(_row_font)
            if _is_light_theme:
                _size_item.setForeground(QColor("#1f2937"))
            self.env_table.setItem(i, 5, _size_item)

            created_str = ""
            if env.created:
                try:
                    dt = datetime.fromisoformat(env.created)
                    created_str = dt.strftime("%Y-%m-%d %H:%M")
                except ValueError:
                    created_str = env.created[:16]
            _created_item = QTableWidgetItem(f"  {created_str}")
            _created_item.setFont(_row_font)
            if _is_light_theme:
                _created_item.setForeground(QColor("#1f2937"))
            self.env_table.setItem(i, 6, _created_item)

            # Default column
            default_env = self.config.get("default_env", "")
            default_item = QTableWidgetItem("⭐" if env.name == default_env else "")
            default_item.setTextAlignment(Qt.AlignCenter)
            default_item.setFlags(default_item.flags() & ~Qt.ItemIsEditable)
            self.env_table.setItem(i, 7, default_item)

        # Restore the selection captured before the rebuild. Signals stay
        # blocked so this does not look like a user click and re-trigger a
        # package reload for an env that is already loaded.
        if _keep_selected:
            for _row in range(self.env_table.rowCount()):
                _item = self.env_table.item(_row, 0)
                if _item and _item.text().strip() == _keep_selected:
                    self.env_table.blockSignals(True)
                    self.env_table.selectRow(_row)
                    self.env_table.blockSignals(False)
                    break
            else:
                self._log.debug(
                    f"_refresh_env_list: previously selected "
                    f"{_keep_selected!r} is gone, leaving default selection")

        # B148 (Bayram): "yanlisla tekrar basinca bu sefer bu launcher'i
        # default env'a da yukluyor". From his log, exactly that:
        #
        #   23:49:25  Install env='.venv'          <- installed into a project
        #   23:49:32  _on_env_selected: env='dl'   <- selection moved on its own
        #   23:49:34  Launching 'IPython' in env 'dl'
        #
        # A project environment is not a row in this table -- it lives beside
        # the project or in the tool's cache -- so after the refresh that
        # follows an install there is nothing to restore the selection to,
        # and it falls to the default. The panel follows it, and the next
        # click installs somewhere the user never chose.
        #
        # The table's selection may have to move. What must NOT move is the
        # environment the panel is pointed at, because that is the one every
        # button acts on.
        try:
            _pm = getattr(self.package_panel, "pip_manager", None)
            _before = getattr(_pm, "venv_path", None) if _pm else None
            # Carry the label and the tool back too, or a project restored
            # this way comes back as "(env: .venv)" -- the very thing B148c
            # was about.
            _before_lbl = getattr(self.package_panel, "_explicit_env_label", "")
            _before_type = getattr(self.package_panel, "_current_env_type", "")
            if _before is not None:
                from pathlib import Path as _P
                # B148 was half a fix: it only protected environments the
                # table does not list. Bayram hit the other half -- install
                # something from a launcher card, the refresh that follows
                # rebuilds the table, the table imposes ITS selection on the
                # panel, and the next click asks to install into whatever the
                # table happened to land on. From his log:
                #
                #   env_created -> _refresh_env_list
                #   _on_env_selected: env='(none)'
                #   _on_env_selected: env='ml'      <- panel dragged along
                #
                # The table's selection is the table's business. The panel is
                # pointed at an environment by the user, and a refresh is not
                # the user. No condition on whether the table lists it: being
                # listed was never a reason to move the panel.
                if _P(_before).is_dir():
                    _pm_now = getattr(self.package_panel, "pip_manager", None)
                    if (_pm_now is None
                            or str(getattr(_pm_now, "venv_path", "")) != str(_before)):
                        self._log.debug(
                            f"_refresh_env_list: keeping the panel on "
                            f"{_before} (the refresh tried to move it)")
                        if _before_lbl:
                            self.package_panel.set_venv(
                                _P(_before), env_type=_before_type or "venv",
                                label=_before_lbl)
                        else:
                            self.package_panel.set_venv(_P(_before))
        except Exception:
            pass

        # Group envs by location
        _base_dir = str(self.venv_manager.base_dir)
        _home = str(Path.home())
        _base_envs = [e for e in envs if _under_base(e.path, _base_dir)]
        _poetry_envs = [e for e in envs if e.env_type == "poetry"]
        _pipx_envs   = [e for e in envs if e.env_type == "pipx"]
        _hatch_envs  = [e for e in envs if e.env_type == "hatch"]
        _pdm_envs    = [e for e in envs if e.env_type == "pdm"]
        _pixi_envs   = [e for e in envs if e.env_type == "pixi"]
        # Remove external-managed envs from base count
        _base_envs = [e for e in _base_envs
                      if e.env_type not in ("poetry", "pipx", "hatch", "pdm", "pixi")]
        # N12 custom-location envs (venv/uv/etc created OUTSIDE base_dir,
        # e.g. via "Location: Browse..." in Create New Environment) fell
        # into no bucket at all -- not under base_dir, and not one of the
        # 5 package-manager-specific types above, so they were silently
        # missing from the summary row entirely even though their size
        # was already folded into the grand total (Bayram, 2026-08-16).
        _other_envs = [e for e in envs
                       if not _under_base(e.path, _base_dir)
                       and e.env_type not in ("poetry", "pipx", "hatch", "pdm", "pixi")]

        def _fmt_size(envs_list):
            total = 0
            for e in envs_list:
                s = e.size or "0 MB"
                try:
                    n, u = s.strip().split()
                    n = float(n)
                    mult = {"B":1,"KB":1024,"MB":1024**2,"GB":1024**3,"TB":1024**4}.get(u,1)
                    total += n * mult
                except Exception:
                    pass
            for unit in ["B","KB","MB","GB","TB"]:
                if total < 1024:
                    return f"{total:.1f} {unit}"
                total /= 1024
            return "?"

        parts = []
        _total_all = _fmt_size(envs)
        parts.append(f"📂 {self.venv_manager.base_dir}  •  {len(_base_envs)} env(s)  •  {_fmt_size(_base_envs)}")
        _loc_tooltip = []
        if _other_envs:
            _chips, _loc_tooltip = _location_chips(_other_envs, _fmt_size)
            parts.extend(_chips)
        if _poetry_envs:
            parts.append(f"📜 poetry  •  {len(_poetry_envs)} env(s)  •  {_fmt_size(_poetry_envs)}")
        if _pipx_envs:
            parts.append(f"📦 pipx  •  {len(_pipx_envs)} env(s)  •  {_fmt_size(_pipx_envs)}")
        if _hatch_envs:
            parts.append(f"🎩 hatch  •  {len(_hatch_envs)} env(s)  •  {_fmt_size(_hatch_envs)}")
        if _pdm_envs:
            parts.append(f"📦 pdm  •  {len(_pdm_envs)} env(s)  •  {_fmt_size(_pdm_envs)}")
        if _pixi_envs:
            parts.append(f"🦜 pixi  •  {len(_pixi_envs)} env(s)  •  {_fmt_size(_pixi_envs)}")
        parts.append(f"🗂 total  •  {_total_all}")
        self.info_label.setText("        ".join(parts))
        self.info_label.setToolTip(
            "Environments outside the base directory:\n" + "\n".join(_loc_tooltip)
            if _loc_tooltip else "")

        # Update package panel env dropdown
        env_list = [(e.name, e.path) for e in envs]
        self._last_env_list = env_list
        if self.package_panel is not None:
            if self.package_panel is not None: self.package_panel.populate_env_list(env_list)
        if self.settings_page is not None:
            self.settings_page.populate_vscode_envs(env_list)

        if not envs:
            self.loading_label.setVisible(False)
            self.statusBar().showMessage("No environments found")
            self._show_env_empty_state()
            return
        self._show_env_empty_state(False)

        # ── B218 (Bayram, 2026-12-04): column 3, not column 2 ────────────
        #
        # This asks "are any rows still waiting for their details", and it
        # asked COLUMN 2. The columns are
        #
        #     0 Name   1 Type   2 Path   3 Runtime   4 Packages   5 Size
        #
        # and the "----" placeholder this looks for is written into the
        # RUNTIME column, 20 lines above. Column 2 holds the path, which is
        # never "", "..." or "----" for an environment that is in the list
        # at all.
        #
        # So the condition was never true, missing_names was always empty,
        # and the else branch below ran every single time: the background
        # detail worker has not started since the column was added. An
        # environment with no cache entry -- a freshly created one, or one
        # whose cache was dropped -- therefore sat at "----", 0 packages
        # and 0 MB until something forced a full rescan.
        missing_names = [
            self.env_table.item(i, 0).text().strip()
            for i in range(self.env_table.rowCount())
            if self.env_table.item(i, 3) and self.env_table.item(i, 3).text().strip() in ("...", "", "----")
        ]

        if missing_names:
            # Stop previous worker if running.
            #
            # B219: requestInterruption(), not quit(). quit() returns a
            # QThread's event loop; EnvDetailWorker.run() is a plain loop
            # with no event loop, so quit() did nothing, the wait below
            # timed out, and the old worker kept writing results into a
            # table that had already been rebuilt underneath it.
            if hasattr(self, "_detail_worker") and self._detail_worker.isRunning():
                self._detail_worker.stop()
                try:
                    self._detail_worker.env_detail_ready.disconnect(
                        self._on_env_detail_ready)
                    self._detail_worker.all_done.disconnect(
                        self._on_all_details_done)
                except (RuntimeError, TypeError):
                    pass
                self._detail_worker.wait(2000)

            self._detail_worker = EnvDetailWorker(
                self.venv_manager,
                [e.name for e in envs],   # pass all when force=True so worker checks needs_refresh
                # B220: and where each one lives, so an env outside the
                # base directory is looked up where it actually is.
                [str(e.path) for e in envs],
            )
            self._detail_worker.env_detail_ready.connect(self._on_env_detail_ready)
            self._detail_worker.all_done.connect(self._on_all_details_done)
            self._detail_worker.start()
        else:
            self._on_all_details_done()

    def _show_env_empty_state(self, show: bool = True):
        """The panel that stands in for an empty table. B252.

        It names the directory that was searched, because "no environments
        found" and "no environments found HERE" are different problems and
        only the second one has an obvious fix.
        """
        _lbl = getattr(self, "env_empty_label", None)
        if _lbl is None:
            return
        _tbl = getattr(self, "env_table", None)
        if not show:
            _lbl.setVisible(False)
            if _tbl is not None:
                _tbl.setVisible(True)
            return
        # The table is hidden while the panel is up: an empty grid with
        # eight headers and no rows, sitting above the explanation, is the
        # thing the explanation is there to replace.
        if _tbl is not None:
            _tbl.setVisible(False)
        try:
            _c = self._c()
            _base = str(self.venv_manager.base_dir)
        except Exception:
            _c, _base = {}, ""
        _fg = _c.get("fg", "#cdd6f4")
        _muted = _c.get("fg_muted", "#9399b2")
        _accent = _c.get("accent", "#89b4fa")
        _lbl.setStyleSheet(
            f"padding: 28px 20px; "
            f"border: 1px solid {_c.get('border', '#45475a')}; "
            f"border-radius: 12px; "
            f"background-color: {_c.get('card', 'transparent')};")
        _lbl.setText(
            f"<div style='font-size:{_c.get('fs_subheader', 15)}px; "
            f"color:{_fg}; font-weight:bold;'>No environments yet</div>"
            f"<div style='font-size:{_c.get('fs_base', 13)}px; color:{_muted}; "
            f"margin-top:10px;'>Searched "
            f"<span style='color:{_accent};'>{_base or 'the base directory'}</span>"
            f" and the poetry, pipx, hatch, pdm, pixi and conda homes.</div>"
            f"<div style='font-size:{_c.get('fs_base', 13)}px; color:{_muted}; "
            f"margin-top:14px;'>Create one with <b>+ New Environment</b>, or "
            f"point VenvStudio somewhere else in "
            f"<b>Settings &#8594; Paths</b> if your environments live in "
            f"another folder.</div>")
        _lbl.setVisible(True)

    def _on_env_detail_ready(self, row, python_version, package_count, size):
        """Update a single row with detailed info from background thread."""
        if row < self.env_table.rowCount():
            _rv = str(python_version).strip()
            if _rv and _rv not in ("Unknown", "?", "..."):
                _runtime_str = f"  Python {_rv}"
            else:
                _runtime_str = "  ----"
            # N24: these items were created without the bold row font or
            # light-theme colour applied in the synchronous populate path
            # above, so rows filled in later by this async callback (e.g.
            # a fresh/uncached env) visibly mismatched the rest of the
            # table. Reuse the same cached font/theme flag.
            _font = getattr(self, "_row_font", None) or _bold_font_from(self.env_table)
            _light = getattr(self, "_is_light_theme", False)
            _runtime_item = QTableWidgetItem(_runtime_str)
            _pkg_item = QTableWidgetItem(f"  {package_count}")
            _size = size if size and size not in ("N/A", "?", "...") else "0 MB"
            _size_item = QTableWidgetItem(f"  {_size}")
            for _item in (_runtime_item, _pkg_item, _size_item):
                _item.setFont(_font)
                if _light:
                    _item.setForeground(QColor("#1f2937"))
            self.env_table.setItem(row, 3, _runtime_item)
            self.env_table.setItem(row, 4, _pkg_item)
            self.env_table.setItem(row, 5, _size_item)

    def _on_all_details_done(self):
        self.loading_label.setVisible(False)
        self.loading_label.setText("Loading environments...")  # reset text
        count = self.env_table.rowCount()
        self.statusBar().showMessage(f"Found {count} environment(s)")
        # Re-enable refresh button
        if hasattr(self, "_refresh_btn"):
            self._refresh_btn.setEnabled(True)
            self._refresh_btn.setText(f"🔄 {tr('refresh')}")

    def _update_info_label_fast(self, count):
        base_dir = self.config.get_venv_base_dir()
        self.info_label.setText(f"\U0001f4c2 {base_dir}  \u2022  {count} environment(s)")

    def _update_info_label(self):
        base_dir = self.config.get_venv_base_dir()
        count = self.env_table.rowCount()
        self.info_label.setText(f"\U0001f4c2 {base_dir}  \u2022  {count} environment(s)")

    def _on_env_selected(self):
        rows = self.env_table.selectionModel().selectedRows()
        has_selection = bool(rows)
        _sel_name = self.env_table.item(rows[0].row(), 0).text().strip() if has_selection else "(none)"
        self._log.debug(f"_on_env_selected: env={_sel_name!r} has_selection={has_selection}")
        self.btn_manage_pkgs.setEnabled(has_selection)
        self.btn_terminal.setEnabled(has_selection)
        # Resolve env_type for button visibility rules
        _sel_type = ""
        if has_selection:
            _rows = self.env_table.selectionModel().selectedRows()
            if _rows:
                _ti = self.env_table.item(_rows[0].row(), 1)
                if _ti:
                    _sel_type = _ti.data(Qt.UserRole) or _ti.text().strip().lower()
        _is_pipx   = _sel_type == "pipx"
        _is_poetry = _sel_type == "poetry"
        # Clone: hide for pipx
        self.btn_clone.setVisible(not _is_pipx)
        self.btn_clone.setEnabled(has_selection)
        # Rename: hide for pipx and poetry
        _show_rename = not _is_pipx and not _is_poetry
        self.btn_rename.setVisible(_show_rename)
        self.btn_rename.setEnabled(has_selection and _show_rename)
        if hasattr(self, "btn_rename_full"):
            self.btn_rename_full.setVisible(_show_rename)
            self.btn_rename_full.setEnabled(has_selection and _show_rename)
        self.btn_delete.setEnabled(has_selection)
        self.btn_export.setEnabled(has_selection)
        if hasattr(self, "btn_make_default"):
            self.btn_make_default.setEnabled(has_selection)

        if has_selection:
            row = rows[0].row()
            name = self.env_table.item(row, 0).text().strip()
            self.selected_env = name
            self.statusBar().showMessage(f"Selected: {name}")
            # Sync QL dropdown
            if hasattr(self, "ql_env_selector"):
                idx = self.ql_env_selector.findData(name)
                if idx >= 0:
                    self.ql_env_selector.blockSignals(True)
                    self.ql_env_selector.setCurrentIndex(idx)
                    self.ql_env_selector.blockSignals(False)
            # Sync package_panel — use actual path (handles pipx, poetry etc.)
            venv_path = self._get_env_path(name) or self.venv_manager.base_dir / name
            if venv_path.exists():
                if self.package_panel is not None: self.package_panel.set_venv(venv_path)
                # ── Track in recent envs (deferred — no UI blocking) ─────
                try:
                    type_item = self.env_table.item(row, 1)
                    raw_type = type_item.text().strip() if type_item else "venv"
                    env_type = "venv"
                    for k in ("uv", "poetry", "pipx", "conda", "venv"):
                        if k in raw_type.lower():
                            env_type = k
                            break
                    _vp = str(venv_path)
                    _nm = name
                    _et = env_type
                    from PySide6.QtCore import QTimer
                    QTimer.singleShot(300, lambda: self._track_recent(_nm, _vp, _et))
                except Exception:
                    pass
                # ─────────────────────────────────────────────────────

    def _open_default_env(self):
        """On startup, open default env in Packages if set."""
        default_env = self.config.get("default_env", "")
        if not default_env:
            return
        venv_path = self.venv_manager.base_dir / default_env
        if not venv_path.exists():
            return
        if self.package_panel is not None:
            self.package_panel.set_venv(venv_path)
        self._switch_page(0)
        # Sync env table selection
        for row in range(self.env_table.rowCount()):
            item = self.env_table.item(row, 0)
            if item and item.text().strip() == default_env:
                self.env_table.selectRow(row)
                break

    def _show_env_context_menu(self, pos):
        """Show right-click context menu on environment table."""
        self._log.debug(f"_show_env_context_menu at pos={pos.x()},{pos.y()}")
        from PySide6.QtWidgets import QMenu
        from PySide6.QtGui import QAction

        index = self.env_table.indexAt(pos)

        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ font-size: {self._c()['fs_base']}px; }} QMenu::item {{ padding: 6px 20px; }}")

        if not index.isValid():
            # Boş alana sağ tık — genel işlemler
            a_new = QAction("➕ New Environment", self)
            a_new.triggered.connect(self._create_env)
            menu.addAction(a_new)

            a_refresh = QAction("🔄 Refresh", self)
            a_refresh.triggered.connect(lambda: self._refresh_env_list(force=True))
            menu.addAction(a_refresh)

            menu.exec(self.env_table.viewport().mapToGlobal(pos))
            return

        # Satırı seç
        self.env_table.selectRow(index.row())
        name = self._get_selected_env_name()
        if not name:
            return

        # Resolve env_type for this row
        _ctx_type = ""
        _type_item = self.env_table.item(index.row(), 1)
        if _type_item:
            _ctx_type = _type_item.data(Qt.UserRole) or _type_item.text().strip().lower()
        _ctx_is_pipx   = _ctx_type == "pipx"
        _ctx_is_poetry = _ctx_type == "poetry"

        a_manage = QAction("📦 Manage Packages", self)
        a_manage.triggered.connect(self._on_env_double_click)
        menu.addAction(a_manage)

        menu.addSeparator()

        # N75: same glyph as the two buttons -- this one carried VS16,
        # which asks for emoji presentation and renders differently again.
        from src.utils.platform_utils import terminal_icon as _term_icon
        a_terminal = QAction(f"{_term_icon()}Open Terminal", self)
        a_terminal.triggered.connect(self._open_terminal)
        menu.addAction(a_terminal)

        # N34 (2026-08-14): env-type-specific commands, run in a real
        # terminal right after the env activates -- reuses
        # open_terminal_at's run_after param (already handles every
        # terminal/platform/env-type combination correctly).
        _cmd_list = ENV_TYPE_COMMANDS.get(_ctx_type, ENV_TYPE_COMMANDS["venv"])
        if _cmd_list:
            cmd_sub = menu.addMenu("⚡ Run Command")
            for _label, _cmd in _cmd_list:
                cmd_sub.addAction(_label, lambda c=_cmd: self._run_env_command(name, _ctx_type, c))

        a_folder = QAction("📁 Open Folder", self)
        a_folder.setToolTip("Open the environment folder in your file manager")
        a_folder.triggered.connect(self._open_env_folder)
        menu.addAction(a_folder)

        a_default = QAction("⭐ Make Default", self)
        a_default.triggered.connect(self._make_default_env)
        menu.addAction(a_default)

        menu.addSeparator()

        if not _ctx_is_pipx:
            a_clone = QAction("📋 Clone", self)
            a_clone.triggered.connect(self._clone_env)
            menu.addAction(a_clone)

        if not _ctx_is_pipx and not _ctx_is_poetry:
            a_rename = QAction("✏️ Rename (Name Only)", self)
            a_rename.setToolTip("Rename folder only — fast, but pip/python paths may break on Windows")
            a_rename.triggered.connect(self._rename_env_only)
            menu.addAction(a_rename)

            a_rename_full = QAction("🔄 Rename (Full)", self)
            a_rename_full.setToolTip("Clone with new name + delete old — slow but safe, all packages reinstalled")
            a_rename_full.triggered.connect(self._rename_env_full)
            menu.addAction(a_rename_full)

        export_sub = menu.addMenu("📤 Export")
        export_sub.addAction("📄 requirements.txt", self._export_requirements)
        export_sub.addAction("📄 requirements-frozen.txt", self._export_frozen)
        export_sub.addSeparator()
        export_sub.addAction("🐍 environment.yml (Conda)", self._export_conda_yml)
        export_sub.addAction("📦 pyproject.toml", self._export_pyproject)
        export_sub.addAction("📊 JSON", self._export_json)
        export_sub.addSeparator()
        export_sub.addAction("🐳 Dockerfile", self._export_dockerfile)
        export_sub.addAction("🐳 docker-compose.yml", self._export_docker_compose)
        export_sub.addSeparator()
        export_sub.addAction("📋 Copy to Clipboard", self._export_clipboard)

        menu.addSeparator()

        a_delete = QAction("🗑️ Delete", self)
        a_delete.setObjectName("danger")
        a_delete.triggered.connect(self._delete_env)
        menu.addAction(a_delete)

        menu.exec(self.env_table.viewport().mapToGlobal(pos))

    # N58 (Bayram, 2026-08-22): right-click commands used to run the tool by
    # BARE NAME, so the shell picked whatever came first on PATH. On his box
    # `type -a pixi` lists four of them and the winner is /usr/sbin/pixi -- an
    # unrelated distro program that answers `pixi list` with
    #     Error: No such command 'list'. (Did you mean one of: 'artist', ...)
    # while the real one sits second at ~/.pixi/bin/pixi. Same failure class as
    # the JupyterLab trampoline in v1.6.52: resolve by name and you get
    # whoever shouts loudest on PATH.
    #
    # Tools that BELONG TO THE ENV (pip, and anything the activation script
    # puts first) are deliberately left as bare names -- the terminal activates
    # the env before running the command, so those already resolve correctly,
    # and hardcoding a path there would break conda/pixi shells that shim them.
    # Only the standalone managers are pinned, and only when the registry can
    # actually produce a path.
    _PINNED_TOOLS = ("pixi", "pdm", "poetry", "conda", "pipx", "hatch", "uv")

    def _resolve_command_tool(self, command: str, env_path=None) -> str:
        """Rewrite a command's leading tool name to a real, runnable program."""
        parts = command.split()
        if not parts:
            return command
        tool = parts[0]

        # N62 (Bayram, 2026-08-22): "conda" is a LABEL, not necessarily a
        # program. VenvStudio creates conda envs with micromamba (the marker
        # says `"manager": "micromamba"`) and most machines running it have no
        # `conda` on PATH at all, so the context menu's `conda list` answered
        #     bash: conda: command not found
        # even though the env had just activated correctly. Keep the menu
        # label -- everyone calls these "conda commands" and the menus double
        # as teaching material -- but run whatever engine actually exists.
        if tool == "conda":
            _engine = ""
            try:
                from src.core.micromamba_installer import get_micromamba_exe
                _exe = get_micromamba_exe()
                if _exe and Path(_exe).exists():
                    _engine = str(_exe)
            except Exception:
                pass
            if not _engine:
                import shutil as _sh0
                _engine = _sh0.which("micromamba") or _sh0.which("conda") or ""
            if _engine:
                _rest = parts[1:]
                # micromamba needs to be told WHICH env; `conda list` inside an
                # activated shell would have inferred it, micromamba will not.
                if env_path and _rest and _rest[0] in ("list", "info"):
                    _rest = _rest + ["--prefix", str(env_path)]
                return " ".join([f"'{_engine}'"] + _rest)
            return command

        if tool not in self._PINNED_TOOLS:
            return command
        try:
            from src.core.tool_registry import ToolRegistry
            found = ToolRegistry().find(tool)
        except Exception:
            found = ""
        if not found:
            return command                      # better a bare name than nothing
        import shutil as _sh
        if " " in found:
            found = _sh.quote(found) if hasattr(_sh, "quote") else f'"{found}"'
        return " ".join([found] + parts[1:])

    # N59 (Bayram, 2026-08-22): PROJECT-scoped tools must run in the PROJECT,
    # not in the venv. `poetry show` inside
    # ~/.cache/pypoetry/virtualenvs/ptr-Prfhx0b6-py3.14 answers
    #     "Poetry could not find a pyproject.toml file in ... or its parents"
    # because for poetry the venv and the project sit in completely different
    # places. pdm, pixi and hatch are the same class -- they read
    # pyproject.toml / pixi.toml next to the project.
    #
    # The answer is written down already: the env's `.venvstudio_env` marker
    # carries `poetry_project_dir` (and the equivalent for the others). Read
    # the field. A first attempt here walked base_dir matching type+name, which
    # was both fragile and unnecessary -- the value was sitting in the file.
    _PROJECT_SCOPED = ("poetry", "pdm", "pixi", "hatch")
    _PROJECT_DIR_KEYS = ("poetry_project_dir", "pdm_project_dir",
                         "pixi_project_dir", "hatch_project_dir",
                         "project_dir")

    def _ql_project_entries(self, valid_envs) -> list:
        """(project name, environment name, tool) for Quick Launch (B135).

        Only projects whose environment is in the list: Quick Launch's whole
        job is to start something INSIDE an environment, and a project with
        no environment yet has nothing to start. Those belong on the Projects
        page, where creating one is a button away.

        The match is by environment path rather than by name, because a
        poetry project's environment is called something else entirely --
        ptr-project lives in ptr-project-fm2xxDZ4-py3.14.
        """
        from pathlib import Path as _P
        try:
            from src.gui.projects_page import read_project_meta
        except Exception:
            return []

        # B135 follow-up (Bayram: "5-6 proje olmasina ragmen sadece bir
        # tane gosteriyor"). MEASURED on his machine -- five projects, four
        # with an environment that exists on disk:
        #
        #   htc-test           hatch   ~/.local/share/hatch/env/virtual/...
        #   px_test            pixi    <project>/.pixi/envs/default
        #   first_pdm_project  pdm     <project>/.venv
        #   ptr-1              poetry  ~/.cache/pypoetry/virtualenvs/...
        #
        # Only the poetry one appears in the Environments table: hatch, pdm
        # and pixi keep their environments beside the project or in their own
        # cache, and that table lists neither. Requiring a match against it
        # threw three of the four away.
        #
        # A project's environment is wherever the project says it is. The
        # test is that it exists, not that something else already knows
        # about it.
        _by_path = {}
        for _e in valid_envs:
            try:
                _by_path[str(_P(_e.path).resolve())] = _e.name
            except Exception:
                continue

        try:
            _entries = self.config.get("recent_projects", []) or []
        except Exception:
            _entries = []

        _out = []
        for _entry in _entries:
            _path = _entry.get("path") if isinstance(_entry, dict) else _entry
            if not _path:
                continue
            try:
                _meta = read_project_meta(_P(_path))
            except Exception:
                continue
            _envp = (_meta or {}).get("env_path") or ""
            if not _envp:
                continue
            try:
                _ep = _P(_envp)
                if not _ep.is_dir():
                    continue
                _key = str(_ep.resolve())
            except Exception:
                continue
            # Its name in the table when it is there; its own path when it is
            # not -- which is what _on_ql_env_changed resolves against.
            _out.append((_meta.get("name") or _P(_path).name,
                         _by_path.get(_key) or _envp,
                         _meta.get("tool") or "?"))
        return sorted(_out, key=lambda t: t[0].lower())

    def _project_dir_for(self, name: str, env_type: str) -> str:
        """Directory a project-scoped command should run in, or '' if n/a."""
        if env_type not in self._PROJECT_SCOPED:
            return ""
        import json as _json
        import os as _os

        def _from_marker(d):
            try:
                data = _json.loads((Path(d) / ".venvstudio_env").read_text(encoding="utf-8", errors="replace"))
            except Exception:
                return ""
            for key in self._PROJECT_DIR_KEYS:
                val = data.get(key, "")
                if val and _os.path.isdir(val):
                    return val
            return ""

        # The venv itself may carry the marker...
        env_path = self._get_env_path(name) or ""
        found = _from_marker(env_path) if env_path else ""
        if found:
            return found

        # ...otherwise the project dir under base_dir carries it, and that dir
        # is what we are looking for anyway.
        try:
            base = self.venv_manager.base_dir
            cand = Path(base) / name
        except Exception:
            return ""
        found = _from_marker(cand)
        if found:
            return found
        # The plain convention, but only if it really is a project --
        # never cd into an unrelated folder that shares the name.
        for f in ("pyproject.toml", "pixi.toml"):
            if (cand / f).is_file():
                return str(cand)

        # B137: everything above needs the project to sit under
        # base_dir or to have left a marker. Neither is true for an
        # environment poetry made on its own, and then this returned
        # "" and the command ran in the virtualenvs cache:
        #
        #   "Poetry could not find a pyproject.toml file in
        #    ~/.cache/pypoetry/virtualenvs/pppp-InEhWoJ9-py3.14 or its
        #    parents"
        #
        # PipManager._project_dir() already solves that case: it
        # derives `pppp` from the environment name and searches the
        # recorded projects, the environment directory and the
        # projects directory (B121, v1.6.94). Asking it rather than
        # repeating it -- this file and pip_manager disagreeing about
        # where a project lives IS the bug being fixed.
        try:
            from src.core.pip_manager import PipManager
            _pm = PipManager(Path(env_path or cand), env_type=env_type)
            _found = _pm._project_dir()
            if _found and str(_found) != str(env_path):
                for f in ("pyproject.toml", "pixi.toml"):
                    if (Path(_found) / f).is_file():
                        return str(_found)
        except Exception:
            pass
        return ""

    def _offer_project_for_env(self, name: str, env_type: str,
                               tool: str) -> str:
        """Offer to create the project this environment is missing (B137).

        Bayram: the environment `pppp` exists, its project does not -- there
        is no pyproject.toml named pppp anywhere under his home. Refusing was
        honest but not useful: what he wants is for VenvStudio to make one.

        Only poetry is offered, and that is not an oversight. Linking an
        EXISTING environment to a NEW project is a per-tool act:

          poetry  `poetry env use <python>` -- verified, it is what the
                  clone flow already runs
          pdm     `pdm use <python>` exists but has never been run here
          hatch   manages its own environment directory; a new project gets
                  a new environment rather than adopting this one
          pixi    same, and the environment lives inside the project

        Offering an unverified command would mean a project that looks right
        and installs into a different environment than the one on screen --
        worse than saying so.

        Returns the project directory, or "" if nothing was created.
        """
        if tool != "poetry":
            QMessageBox.information(
                self, f"{tool} needs a project",
                f"'{name}' has no project directory, and {tool} reads and "
                f"writes pyproject.toml with the project rather than with "
                f"the environment.\n\n"
                f"For {tool}, a new project comes with its own environment "
                f"rather than adopting this one, so creating it here would "
                f"leave you with two. Use the Projects tab \u2192 New "
                f"Project, or Open Terminal to work in this environment "
                f"directly.")
            return ""

        try:
            _base = self.venv_manager.base_dir
        except Exception:
            _base = str(Path.home())
        _suggest = str(Path(_base) / name)

        if QMessageBox.question(
                self, "Create a project?",
                f"'{name}' is a poetry environment with no project.\n\n"
                f"poetry keeps environments in a cache and the project "
                f"somewhere else; this one's project is gone \u2014 deleted, "
                f"moved, or never made.\n\n"
                f"Create one at\n  {_suggest}?\n\n"
                f"Note: poetry will build its OWN environment for the new "
                f"project the first time you install into it. This one "
                f"cannot be adopted \u2014 `poetry env use` takes an "
                f"interpreter and makes a fresh environment from it, which "
                f"was measured rather than assumed. You will want to delete "
                f"'{name}' afterwards.",
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return ""

        # No file picker. The location is not a question: projects go under
        # the environment directory with the environment's own name, which is
        # where VenvStudio puts every project it creates. Asking would be a
        # dialog whose answer is already on screen in the one above.
        _target = Path(_base) / name

        import shutil as _sh
        import subprocess as _sp
        from src.utils.platform_utils import subprocess_args
        # B230: the shared lookup, not shutil.which. On Windows this is the
        # line that answered "poetry is not on PATH" on a machine where
        # poetry was installed and working -- the installer puts it in
        # %APPDATA%\Python\Scripts, and a GUI started from the Start Menu
        # does not have that on PATH until the next login.
        from src.core.tool_registry import find_tool as _find_tool
        _poetry = _find_tool("poetry")
        if not _poetry:
            QMessageBox.warning(
                self, "poetry not found",
                "poetry could not be found.\n\n"
                "Looked on PATH, in VenvStudio's tool registry, in "
                "%APPDATA%\\Python\\Scripts, in ~/.local/bin and in "
                "poetry's own install directory.\n\n"
                "Settings \u2192 Toolchain can install it.")
            return ""

        _env_path = self._get_env_path(name) or ""
        try:
            # `poetry new` refuses to write into a non-empty directory, so an
            # existing one gets `poetry init -n` instead.
            if _target.exists() and any(_target.iterdir()):
                _target.mkdir(parents=True, exist_ok=True)
                _r = _sp.run([_poetry, "init", "-n"], cwd=str(_target),
                             capture_output=True, text=True, timeout=120,
                             **subprocess_args())
            else:
                _r = _sp.run([_poetry, "new", str(_target)],
                             capture_output=True, text=True, timeout=120,
                             **subprocess_args())
            if _r.returncode != 0:
                QMessageBox.warning(
                    self, "Could not create the project",
                    (_r.stdout or "") + (_r.stderr or ""))
                return ""

            # A project straight out of `poetry new` has no poetry.lock, and
            # the very next command fails on it. MEASURED with poetry 2.4.3:
            #
            #   poetry show   -> "Error: poetry.lock not found.
            #                     Run `poetry lock` to create it."
            #   poetry check --lock -> "poetry.lock was not found."
            #   poetry install -> works, and writes the lock itself
            #
            # So the lock is written here rather than leaving the user to
            # meet that error the second after VenvStudio said the project
            # was ready. It costs one resolve of an empty dependency list.
            _sp.run([_poetry, "lock"], cwd=str(_target),
                    capture_output=True, text=True, timeout=300,
                    **subprocess_args())

            # NO env-use step. MEASURED on 2026-09-11: pointing
            # `poetry env use` at an existing virtualenv's python does NOT
            # adopt that virtualenv -- poetry takes the interpreter and
            # builds a NEW environment in its cache:
            #
            #   $ poetry env use /tmp/pt2/existing-env/bin/python
            #   Creating virtualenv proj-c4-F1Hct-py3.12 in ~/.cache/...
            #
            # So the orphaned environment cannot be adopted. Saying that
            # plainly is better than quietly leaving the user with two.
        except Exception as _e:
            QMessageBox.warning(self, "Could not create the project", str(_e))
            return ""

        # Leave a marker so the next lookup does not have to search at all.
        try:
            import json as _j
            _m = Path(_env_path) / ".venvstudio_env" if _env_path else None
            if _m:
                _d = {}
                if _m.exists():
                    try:
                        _d = _j.loads(_m.read_text(encoding="utf-8"))
                    except Exception:
                        _d = {}
                _d["poetry_project_dir"] = str(_target)
                _m.write_text(_j.dumps(_d), encoding="utf-8")
        except Exception:
            pass

        QMessageBox.information(
            self, "Project created",
            f"{_target}\n\nThe command will run there.\n\n"
            f"poetry will create its own environment for this project on the "
            f"first install; '{name}' is now an orphan and can be deleted "
            f"from this page.")
        return str(_target)

    def _run_env_command(self, name: str, env_type: str, command: str):
        """N34: activate the given environment in a real terminal and
        run `command` right after -- reuses open_terminal_at's run_after
        param, the same activation logic _open_terminal_here already
        relies on (venv/uv/hatch/pdm/poetry/conda/pixi/pipx all handled
        there, nothing new invented here)."""
        if not name:
            return
        real_path = self._get_env_path(name)
        if not real_path:
            QMessageBox.warning(self, "Environment Not Found", f"Could not resolve a path for '{name}'.")
            return

        # Project-scoped tools need the project, not the venv (see N59).
        _proj = self._project_dir_for(name, env_type)
        _first = (command.split()[:1] or [""])[0]
        if _first in self._PROJECT_SCOPED:
            if _proj:
                real_path = Path(_proj)   # str here made open_terminal_at do str / str
            else:
                # B137 (Bayram): the environment has no project. This used to
                # fall through and run the command in the environment itself,
                # where poetry answered with its own message:
                #
                #   "Poetry could not find a pyproject.toml file in
                #    ~/.cache/pypoetry/virtualenvs/pppp-InEhWoJ9-py3.14 or
                #    its parents"
                #
                # Measured on his machine: there is no pyproject.toml named
                # pppp anywhere under $HOME. The search was not failing --
                # the project genuinely does not exist, and the environment
                # outlived it.
                #
                # Running anyway and letting the tool complain is the worst
                # of both: the message names a cache directory the user never
                # chose, and says nothing about what to do.
                _made = self._offer_project_for_env(name, env_type, _first)
                if not _made:
                    return
                real_path = Path(_made)
        # B76: this read the key "terminal_type" while Settings writes
        # "default_terminal", so it always came back empty and this call
        # passed "" -- auto-detection, not the user's choice. open_terminal_at
        # now reads the setting itself (get_configured_terminal), correct key
        # and all, so passing nothing here is both shorter and RIGHT: one
        # place decides, and a caller cannot ask the wrong drawer.
        _to_run = self._resolve_command_tool(command, self._get_env_path(name))
        try:
            from src.utils.platform_utils import open_terminal_at
            _ok = open_terminal_at(real_path,
                                   env_type=env_type, run_after=_to_run)
            if _ok is False:
                QMessageBox.warning(
                    self, "Terminal Failed",
                    f"Could not open a terminal to run '{command}'.\n\n"
                    f"Check Settings \u2192 Default Terminal, and see the log "
                    f"for the underlying error.")
                return
            # Show the SHORT form: the absolute path is an implementation
            # detail, and these menus double as teaching material.
            self.statusBar().showMessage(f"Running '{command}' in '{name}'…")

            # B142b (Bayram): "these menus double as teaching material" was
            # written here long ago and nothing acted on it -- the command
            # ran in a terminal that opens, scrolls past and is gone, while
            # the panel built for exactly this stayed empty.
            #
            # Order matters: what was ENTERED first, then what VenvStudio had
            # to do around it. Someone learning needs the first line; the
            # second explains why the same command typed into a plain shell
            # would not work.
            try:
                from src.utils.platform_utils import last_terminal_command
                _ran = last_terminal_command()
                _where = _proj or real_path
                self.show_command(
                    command,
                    context=f"{command} {_ectx(_plbl(self) or name, bool(_plbl(self)))}".strip())
                self._fill_cmd_hints([
                    ("\U0001f4a1", command, f"Run inside '{name}'."),
                    ("", "", f"cd {_where}"),
                    ("", "", command),
                    ("\u2139\ufe0f", "Why a terminal opened first",
                     "The command needs the environment active, and "
                     "activation belongs to a shell -- it cannot be done to "
                     "a process from outside. VenvStudio opened one, "
                     "activated it, and handed the command over:"),
                    ("", "", _ran or f"cd {_where}"),
                ])
            except Exception:
                pass
        except Exception as e:
            QMessageBox.warning(self, "Command Failed", f"Could not run '{command}' in '{name}':\n{e}")

    def _make_default_env(self):
        name = self._get_selected_env_name()
        if not name:
            return
        current_default = self.config.get("default_env", "")
        if name == current_default:
            QMessageBox.information(self, "Default Env", f"'{name}' is already the default environment.")
            return
        reply = QMessageBox.question(
            self, "Make Default Environment",
            f"Set '{name}' as the default environment?\n\nVenvStudio will open this environment on startup.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.config.set("default_env", name)
            self._refresh_env_list()
            self.statusBar().showMessage(f"✅ '{name}' set as default environment")

    def _on_env_double_click(self):
        self._open_package_manager()

    def _get_env_path(self, name: str) -> "Path | None":
        """Return actual path for env — handles pipx, poetry etc."""
        # 1. Check table Path column tooltip (fast)
        for row in range(self.env_table.rowCount()):
            item = self.env_table.item(row, 0)
            if item and item.text().strip() == name:
                path_item = self.env_table.item(row, 2)
                if path_item and path_item.toolTip():
                    return Path(path_item.toolTip())
                break
        # 2. Fallback: scan venv list (handles pipx home)
        try:
            for env in self.venv_manager.list_venvs_fast(skip_calc=True):
                if env.name == name:
                    return env.path
        except Exception:
            pass
        return self.venv_manager.base_dir / name

    def _get_selected_env_name(self):
        rows = self.env_table.selectionModel().selectedRows()
        if rows:
            return self.env_table.item(rows[0].row(), 0).text().strip()
        return ""

