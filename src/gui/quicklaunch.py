"""VenvStudio - MainWindow: Quick Launch Mixin
Quick Launch panel logic — env selector, installed-package buttons
(moved from main_window.py).
"""
from PySide6.QtWidgets import QLabel, QPushButton
from PySide6.QtCore import QThread, Signal

from src.core.venv_manager import VenvManager
from src.utils.i18n import tr


class QuickLaunchMixin:
    """Mixin for MainWindow: Quick Launch panel."""

    def _on_ql_env_changed(self, idx):
        """Sol sidebar QL dropdown değişti — her şeyi sync et."""
        if not hasattr(self, "ql_env_selector"):
            return
        venv_name = self.ql_env_selector.itemData(idx)
        if not venv_name:
            self._rebuild_ql_buttons(set())
            return

        # B135. The Projects half of this dropdown carries an environment
        # PATH rather than a name, because hatch, pdm and pixi keep their
        # environments beside the project or in their own cache and the
        # Environments table lists none of them -- measured on Bayram's
        # machine, three of his four projects.
        #
        # A name still resolves the old way. An absolute path is used as it
        # is: _get_env_path would answer None for it and the fallback would
        # build base_dir / "<the whole path>".
        from pathlib import Path as _P
        _as_path = _P(str(venv_name))
        if _as_path.is_absolute() and _as_path.is_dir():
            venv_path = _as_path
            # B135 follow-up: the directory name is useless for uv and pdm,
            # whose environments are called `.venv` and sit beside the
            # project. Every log line and every command banner then said
            # "env: .venv", and two different projects were indistinguishable
            # from each other:
            #
            #     [Install] env='.venv' type=venv ...   <- which project?
            #
            # The project's own directory is the name worth showing. hatch
            # and pixi are unaffected: theirs are already named after the
            # project.
            venv_name = _as_path.name
            _parts = [q.name for q in (_as_path, *_as_path.parents)]
            if venv_name.startswith("."):
                # uv, pdm:  <project>/.venv
                venv_name = _as_path.parent.name or venv_name
            elif ".pixi" in _parts:
                # pixi:  <project>/.pixi/envs/default -- the last two are
                # fixed, so "default" names nothing. Walk up past .pixi.
                _i = _parts.index(".pixi")
                if _i + 1 < len(_parts) and _parts[_i + 1]:
                    venv_name = _parts[_i + 1]
        else:
            venv_path = (self._get_env_path(venv_name)
                         or self.venv_manager.base_dir / venv_name)
        if not venv_path.exists() and not (venv_path.parent / ".venvstudio_env").exists():
            pass  # pipx path may not have standard structure
        # Env tablosunda ilgili satırı seç
        for row in range(self.env_table.rowCount()):
            item = self.env_table.item(row, 0)
            if item and item.text().strip() == venv_name:
                self.env_table.blockSignals(True)
                self.env_table.selectRow(row)
                self.env_table.blockSignals(False)
                break
        # package_panel sync (sayfa değiştirme!)
        #
        # B148c: pass the label and the tool for a project, exactly as the
        # Projects page does. Without them the header read "Environment:
        # px_test" while the Projects page calls the same thing a project,
        # and the panel had to guess the tool from a directory named
        # ".pixi/envs/default".
        if self.package_panel is not None:
            _meta = getattr(self, "_ql_project_meta", {}).get(
                str(self.ql_env_selector.itemData(idx)))
            if _meta:
                _pname, _tool = _meta
                self.package_panel.set_venv(venv_path,
                                            env_type=_tool or "venv",
                                            label=_pname)
            else:
                self.package_panel.set_venv(venv_path)

    def _ql_load_env_packages(self, venv_name: str):
        """Sadece QL için paket listesi yükle — sağ paneli değiştirme."""
        from pathlib import Path
        from src.core.pip_manager import PipManager
        from src.core.venv_manager import VenvManager
        import json

        venv_path = self._get_env_path(venv_name) or self.venv_manager.base_dir / venv_name
        if not venv_path.exists() and not (venv_path.parent / ".venvstudio_env").exists():
            pass  # pipx path may not have standard structure

        class _QLWorker(QThread):
            done = Signal(str, list)
            def __init__(self, venv_path, parent=None):
                super().__init__(parent)
                self._vp = venv_path
            def run(self):
                try:
                    import subprocess, sys
                    python = self._vp / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
                    # B151: suppress console flash on Windows
                    _kw = dict(capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
                    if sys.platform == "win32":
                        _kw["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
                    r = subprocess.run(
                        [str(python), "-m", "pip", "list", "--format=json"],
                        **_kw
                    )
                    if r.returncode == 0:
                        pkgs = json.loads(r.stdout)
                        self.done.emit(self._vp.name, pkgs)
                except Exception:
                    self.done.emit(self._vp.name, [])

        def _on_done(env_name, pkgs):
            # Cache'e kaydet
            try:
                vm = VenvManager(self.config.get_venv_base_dir())
                all_cache = vm._load_all_cache()
                key = "pkg_list:" + str(self.venv_manager.base_dir / env_name).replace("\\", "/")
                all_cache[key] = {"packages": [{"name": p["name"], "version": p["version"]} for p in pkgs], "needs_refresh": 0}
                vm._save_all_cache(all_cache)
            except Exception:
                pass
            # Sadece QL hâlâ bu env'i gösteriyorsa güncelle
            if hasattr(self, "ql_env_selector") and self.ql_env_selector.currentData() == env_name:
                installed = {p["name"].lower() for p in pkgs}
                self._rebuild_ql_buttons(installed)

        self._ql_worker = _QLWorker(venv_path, parent=self)
        self._ql_worker.done.connect(_on_done)
        self._ql_worker.start()

    def _get_installed_from_cache(self, env_name: str) -> set:
        """Cache'den paket isimlerini oku — subprocess yok."""
        try:
            from src.core.venv_manager import VenvManager
            vm = VenvManager(self.config.get_venv_base_dir())
            all_cache = vm._load_all_cache()
            venv_path = self.venv_manager.base_dir / env_name
            our_path = str(venv_path).lower().replace("\\", "/")
            for key, entry in all_cache.items():
                if not key.startswith("pkg_list:"):
                    continue
                key_path = key[len("pkg_list:"):].lower().replace("\\", "/")
                if key_path == our_path and entry.get("needs_refresh", 1) == 0:
                    pkgs = entry.get("packages", [])
                    if pkgs:
                        return {p["name"].lower() for p in pkgs}
        except Exception:
            pass
        return set()

    def _sync_ql_selector_for_env(self, env_path, label: str = ""):
        """Point the dropdown at an environment given by PATH (B148b).

        _sync_ql_selector matches on the name in the table, which a project
        environment does not have -- it is carried as a path instead. And a
        project created a moment ago is not in the list at all yet, so the
        row is added rather than the dropdown left pointing somewhere else.
        """
        if not hasattr(self, "ql_env_selector"):
            return
        from pathlib import Path as _P
        _want = str(_P(env_path))
        _idx = self.ql_env_selector.findData(_want)
        if _idx < 0:
            # Also try the plain name, for an environment the table lists.
            _idx = self.ql_env_selector.findData(_P(env_path).name)
        if _idx < 0:
            self.ql_env_selector.addItem(
                f"  \U0001f4c1 {label or _P(env_path).name}", _want)
            _idx = self.ql_env_selector.count() - 1
        self.ql_env_selector.blockSignals(True)
        self.ql_env_selector.setCurrentIndex(_idx)
        self.ql_env_selector.blockSignals(False)
        # The buttons still have to follow: blocking the signal above stops
        # _on_ql_env_changed from running, and that is what rebuilds them.
        try:
            _inst = getattr(self.package_panel, "installed_package_names", set())
            self._rebuild_ql_buttons(_inst)
        except Exception:
            pass

    def _sync_ql_selector(self, env_name: str):
        """Üst dropdown değişince QL + env tablosunu sync et."""
        # QL selector
        if hasattr(self, "ql_env_selector"):
            idx = self.ql_env_selector.findData(env_name)
            if idx >= 0:
                self.ql_env_selector.blockSignals(True)
                self.ql_env_selector.setCurrentIndex(idx)
                self.ql_env_selector.blockSignals(False)
        # Env tablosu satırı
        for row in range(self.env_table.rowCount()):
            item = self.env_table.item(row, 0)
            if item and item.text().strip() == env_name:
                self.env_table.blockSignals(True)
                self.env_table.selectRow(row)
                self.env_table.blockSignals(False)
                break

    def _update_ql_buttons(self, env_name: str = ""):
        """package_panel'deki yükleme bittikten sonra çağrılır — fresh data kullan."""
        # installed_package_names her zaman şu anki package_panel env'ine aittir
        installed = getattr(self.package_panel, "installed_package_names", set())
        self._rebuild_ql_buttons(installed)
        # QL selector'ı package_panel'in env'iyle sync et
        if hasattr(self, "ql_env_selector") and self.package_panel is not None and self.package_panel.pip_manager:
            current_env = self.package_panel.pip_manager.venv_path.name
            self._sync_ql_selector(current_env)

    def _rebuild_ql_buttons(self, installed: set):
        """Verilen installed set'e göre QL butonlarını yeniden oluştur."""
        if not hasattr(self, "ql_buttons_layout"):
            return
        while self.ql_buttons_layout.count():
            item = self.ql_buttons_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        c = self._c()
        app_defs = getattr(self.package_panel, "app_definitions", [])
        has_any = False
        # env path for detecting system apps installed INSIDE a conda env
        _envp = None
        if self.package_panel is not None and getattr(self.package_panel, "pip_manager", None):
            _envp = self.package_panel.pip_manager.venv_path

        def _system_app_present(app) -> bool:
            """System apps (package == '__system__') aren't pip packages, so
            the pip-list check never matched them — R/DBeaver etc. installed
            into a conda env were always filtered out. Detect them by exe:
            on system PATH, or inside the current env's bin/Scripts."""
            import shutil as _sh
            from pathlib import Path as _P
            from src.utils.platform_utils import get_platform as _gp
            _cmds = app.get("system_commands", {})
            _exe = (_cmds.get(_gp()) or _cmds.get("linux", [""]))[0]
            if not _exe:
                return False
            if _sh.which(_exe):
                return True
            if _envp:
                for sub in (_P(_envp) / "Scripts", _P(_envp) / "bin",
                            _P(_envp) / "Library" / "bin"):
                    if (sub / _exe).exists() or (sub / (_exe + ".exe")).exists():
                        return True
            return False

        # Respect each card's env_types, exactly like the launcher grid does.
        # Without this, system apps that also exist on the system PATH (R,
        # DBeaver...) showed up under EVERY env, not just conda ones.
        _env_type = getattr(self.package_panel, "_current_env_type", "venv")
        if _env_type in ("uv", "poetry", "pipx"):
            _match = {"venv"}
        elif _env_type == "conda":
            _match = {"venv", "conda"}
        else:
            _match = {_env_type}

        for app in app_defs:
            # B135 follow-up (Bayram: "neden yuklenmemis external yani
            # uygulamalar cikiyor?"). External Apps -- VS Code, Antigravity,
            # Weka, Git, Code::Blocks -- have a download_url because
            # VenvStudio cannot install them into an environment at all.
            # _system_app_present found them with shutil.which, which only
            # says they exist SOMEWHERE ON THIS MACHINE.
            #
            # Quick Launch answers "what is in THIS environment". A program
            # installed system-wide is not in it, and the same five would
            # appear under every environment in the list.
            #
            # Their detection was removed from the External Apps window on
            # 2026-09-14 for being unreliable -- guessing an executable name
            # reported installed software as missing. Keeping the same guess
            # here, where it produces buttons rather than a label, is worse.
            if app.get("download_url"):
                continue
            _types = set(app.get("env_types",
                ["venv"] if not app.get("system_app")
                else ["conda", "system_tools"]))
            if not (_match & _types):
                continue
            if app.get("system_app") or app.get("package", "").lower() == "__system__":
                if not _system_app_present(app):
                    continue
            elif app["package"].lower() not in installed:
                continue
            has_any = True
            btn = QPushButton(f"{app['icon']} {app['name']}")
            btn.setFixedHeight(30)
            btn.setStyleSheet(
                f"QPushButton {{ font-size: {self._c()['fs_small']}px; text-align: left; padding: 2px 8px; "
                f"background-color: {c['sidebar']}; color: {c['fg']}; "
                f"border: 1px solid {c['border']}; border-radius: 4px; }}"
                f"QPushButton:hover {{ background-color: {c['hover']}; border-color: {c['accent']}; }}"
            )
            btn.clicked.connect(lambda checked, a=app: self.package_panel._launch_app(a) if self.package_panel else None)
            self.ql_buttons_layout.addWidget(btn)
        if not has_any:
            lbl = QLabel(f"    {tr('no_apps_installed')}")
            lbl.setStyleSheet(f"color: {self._c()['fg_muted']}; font-size: {self._c()['fs_tiny']}px; padding: 4px;")
            self.ql_buttons_layout.addWidget(lbl)

        # B259. Until B254 this container sized itself to its contents, so
        # the buttons sat together whatever their number. B254 put it inside
        # a QScrollArea with setWidgetResizable(True), which stretches it to
        # the viewport height -- and a QVBoxLayout with slack and no stretch
        # shares that slack BETWEEN its items. Two buttons in a tall sidebar
        # therefore drifted apart, which is what Bayram saw in v1.6.122.
        #
        # One stretch at the end takes all of it, so the buttons pack to the
        # top and the scroll area still scrolls once they overflow. Added
        # here rather than once at construction because the loop above
        # empties the layout on every rebuild, which would take the spacer
        # with it.
        self.ql_buttons_layout.addStretch(1)

