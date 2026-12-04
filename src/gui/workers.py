"""
VenvStudio — Background worker threads.

QThread workers extracted from main_window.py to keep that module focused on
the window/UI. Each worker wraps a long-running VenvManager operation (clone,
delete, rename, detail-fetch) and reports progress/results via Qt signals so
the GUI stays responsive.

These classes depend only on a VenvManager instance passed in at construction
— they hold no reference to MainWindow, which is what makes them safe to live
in their own module.
"""

from PySide6.QtCore import QThread, Signal


class CloneWorker(QThread):
    """Worker thread for cloning environments with progress."""
    progress = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, venv_manager, source, target, parent=None,
                 source_type="venv", source_path=None):
        # parent keeps the thread in the QObject hierarchy so closeEvent can
        # find and wait for it. Without it, a caller that reassigns its only
        # reference (starting a second operation) leaves a running QThread
        # with no owner -- fatal on Windows (B186).
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.source = source
        self.target = target
        # Without source_type, clone_venv defaulted to 'venv' and cloned a
        # poetry/conda/pipx env as a plain venv (N1). Carry the real type +
        # path so clone_venv dispatches to the right branch.
        self.source_type = source_type
        self.source_path = source_path
        self._cancelled = False

    def run(self):
        success, msg = self.venv_manager.clone_venv(
            self.source, self.target, callback=self._on_progress,
            source_path=self.source_path, source_type=self.source_type
        )
        if self._cancelled:
            import shutil
            target_path = self.venv_manager.base_dir / self.target
            if target_path.exists():
                shutil.rmtree(target_path, ignore_errors=True)
            self.finished.emit(False, "Clone cancelled by user")
        else:
            self.finished.emit(success, msg)

    def _on_progress(self, message):
        if not self._cancelled:
            self.progress.emit(message)

    def cancel(self):
        self._cancelled = True


class EnvDetailWorker(QThread):
    """Background worker to load env details only for envs missing cache.
    Uses ThreadPoolExecutor so large envs don't block each other.

    B219 (Bayram, 2026-12-04): it can also be asked to stop.

    The caller used to stop it with quit() + wait(2000). quit() asks a
    QThread's EVENT LOOP to return, and this thread has no event loop --
    run() is a plain loop -- so quit() did nothing at all, the wait timed
    out after two seconds, and the old worker carried on emitting into a
    table that had meanwhile been rebuilt. Row 3 of the old list is not
    row 3 of the new one, so a refresh landed one environment's Python
    version and package count on another environment's row.

    A thread with no event loop is stopped by asking it to stop and having
    it look: requestInterruption() sets the flag, and the loop below checks
    it between results and before each fetch.
    """
    env_detail_ready = Signal(int, str, int, str)  # row, python_ver, pkg_count, size
    all_done = Signal()

    def __init__(self, venv_manager, env_names, env_paths=None, parent=None):
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.env_names = env_names
        # B220: where each env actually lives, in the same order as
        # env_names. Without it this worker rebuilt the path as
        # base_dir / name, which is true only for plain venvs created in
        # the base directory -- a poetry env under ~/.cache/pypoetry, a
        # pipx home, a hatch env under ~/.local/share/hatch or anything
        # the user put somewhere else all resolved to a directory that
        # does not exist. The marker check then found nothing, the cache
        # lookup missed, and every refresh re-scanned them from scratch.
        self.env_paths = list(env_paths or [])
        # Qt's own requestInterruption() is only honoured while the thread
        # is actually running -- it is a no-op before start() and after
        # the run has ended -- so the flag is kept here as well and both
        # are consulted. A stop asked for a moment too early must not be
        # the one that gets lost.
        self._stopped = False

    def stop(self):
        """Ask this worker to finish without emitting anything more."""
        self._stopped = True
        self.requestInterruption()

    def _should_stop(self) -> bool:
        return self._stopped or self.isInterruptionRequested()

    def _path_for(self, i, name):
        from pathlib import Path as _P
        if i < len(self.env_paths) and self.env_paths[i]:
            return _P(self.env_paths[i])
        return self.venv_manager.base_dir / name

    def _fetch_one(self, args):
        i, name = args
        if self._should_stop():
            return None
        venv_path = self._path_for(i, name)
        # Skip marker-based envs — already resolved by list_venvs_fast
        marker = venv_path / ".venvstudio_env"
        if marker.exists():
            return None
        cached = self.venv_manager._read_cache(venv_path)
        if cached:
            return None  # already loaded by list_venvs_fast
        info = self.venv_manager.get_venv_info(name, use_cache=False)
        if info:
            return (i, info.python_version, info.package_count, info.size)
        return None

    def run(self):
        from concurrent.futures import ThreadPoolExecutor, as_completed
        args = list(enumerate(self.env_names))
        # Max 4 threads — avoids hammering disk with too many simultaneous pip list calls
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(self._fetch_one, a): a for a in args}
            for future in as_completed(futures):
                result = future.result()
                if self._should_stop():
                    break
                if result:
                    self.env_detail_ready.emit(*result)
        if not self._should_stop():
            self.all_done.emit()


class DeleteWorker(QThread):
    """Worker thread for deleting environments with progress."""
    progress = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, venv_manager, name, env_path=None, env_type="venv",
                 parent=None):
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.name = name
        self.env_path = env_path
        self.env_type = env_type

    def run(self):
        success, msg = self.venv_manager.delete_venv(
            self.name, callback=self.progress.emit,
            env_path=self.env_path, env_type=self.env_type
        )
        self.finished.emit(success, msg)


class RenameOnlyWorker(QThread):
    """Worker thread for fast rename — folder rename only."""
    progress = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, venv_manager, old_name, new_name, parent=None,
                 env_type="venv", old_path=None):
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.old_name = old_name
        self.new_name = new_name
        # Type-aware so rename_venv's poetry/conda/pipx guards fire instead
        # of folder-renaming a non-venv env (N1/N5).
        self.env_type = env_type
        self.old_path = old_path

    def run(self):
        self.progress.emit(f"Renaming '{self.old_name}' → '{self.new_name}'...")
        success, msg = self.venv_manager.rename_venv(
            self.old_name, self.new_name,
            old_path=self.old_path, env_type=self.env_type)
        self.finished.emit(success, msg)


class RenameFullWorker(QThread):
    """Worker thread for full rename — clone + delete with same packages."""
    progress = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, venv_manager, old_name, new_name, parent=None,
                 env_type="venv", old_path=None):
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.old_name = old_name
        self.new_name = new_name
        # Type-aware so rename_full_venv -> clone_venv keeps the env type
        # (N1: poetry full-rename was producing a venv).
        self.env_type = env_type
        self.old_path = old_path

    def run(self):
        success, msg = self.venv_manager.rename_full_venv(
            self.old_name, self.new_name, callback=self.progress.emit,
            old_path=self.old_path, env_type=self.env_type
        )
        self.finished.emit(success, msg)


class CreateWorker(QThread):
    """Worker thread for async environment creation."""
    progress = Signal(str)
    finished = Signal(bool, str)

    def __init__(self, venv_manager, name, python_path, with_pip,
                 system_site_packages, parent=None):
        super().__init__(parent)
        self.venv_manager = venv_manager
        self.name = name
        self.python_path = python_path
        self.with_pip = with_pip
        self.system_site_packages = system_site_packages
        self._cancelled = False

    def run(self):
        success, msg = self.venv_manager.create_venv(
            name=self.name,
            python_path=self.python_path,
            with_pip=self.with_pip,
            system_site_packages=self.system_site_packages,
            callback=self._on_progress,
        )
        if self._cancelled:
            import shutil
            venv_path = self.venv_manager.base_dir / self.name
            if venv_path.exists():
                shutil.rmtree(venv_path, ignore_errors=True)
            self.finished.emit(False, "Creation cancelled by user")
        else:
            self.finished.emit(success, msg)

    def _on_progress(self, message):
        if not self._cancelled:
            self.progress.emit(message)

    def cancel(self):
        self._cancelled = True
