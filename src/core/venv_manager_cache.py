"""
venv_manager cache mixin — split from venv_manager.py.

Holds the on-disk env cache helpers (env_cache.json read/write, keying,
invalidation). Mixed into VenvManager; relies only on self.* attributes
set up by VenvManager.__init__ (base_dir etc.) plus the module logger.
"""

import os
import json
import logging
import platform as _platform
from pathlib import Path
from typing import Optional, Dict, Any

from src.core.venv_manager_common import _fmt_path

_log = logging.getLogger("venvstudio.core.venv_manager")


def version_key(text) -> tuple:
    """A version as numbers, for comparing. Unreadable sorts oldest.

    B213. Sorting versions as text is how a release once believed itself
    current: "1.6.99" > "1.6.113" as strings. Anything that cannot be read
    becomes (0, 0, 0), which here means "older than any floor we check
    against" -- the safe direction, because it drops the cache.
    """
    try:
        return tuple(int(_p) for _p in str(text).split(".")[:3])
    except Exception:
        return (0, 0, 0)


def env_cache_wipe_reason(prev_version, prev_schema, schema, min_version) -> str:
    """Why env_cache.json should be dropped, or "" to keep it.

    B213 (Bayram, 2026-12-02). main.py used to drop the cache whenever
    APP_VERSION differed from the last recorded one. Its stated reason was
    the pre-v1.4.96 pip-list race: one bug, more than a hundred releases
    ago. The standing cost was that the first launch after EVERY release
    rescanned every environment. From his own log, v1.6.113:

        Version change detected (1.6.112 -> 1.6.113) - removed stale env
        cache at ~/.config/VenvStudio/env_cache.json
        [Startup] _refresh_env_list: 2547 ms

    against 386 ms on the next launch with the cache intact. For a project
    that releases several times a week, that is most of the launches that
    matter.

    A cached entry says python_version, package_count, size and
    needs_refresh about an ENVIRONMENT. None of it is about VenvStudio, so
    the version is the wrong thing to compare. ENV_CACHE_SCHEMA is, and it
    is raised by hand when one of those fields changes meaning.

    The old guard stays as a floor: a cache written before min_version is
    dropped whatever its schema says.

    prev_schema is None for a marker written before B213, which was plain
    text and recorded no schema. That earns one last wipe, after which a
    version change alone costs nothing.

    A pure function so the decision can be tested without a config
    directory, an app version, or a launch.
    """
    if prev_schema != schema:
        return f"cache schema {prev_schema} -> {schema}"
    if version_key(prev_version) < version_key(min_version):
        return f"written by v{prev_version or '<unknown>'}, older than v{min_version}"
    return ""


class _CacheMixin:
    """Env cache persistence (env_cache.json). Mixed into VenvManager."""

    def _get_cache_file(self) -> Path:
        system = _platform.system().lower()
        if system == "windows":
            base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        elif system == "darwin":
            base = Path.home() / "Library" / "Application Support"
        else:
            base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        cache_dir = base / "VenvStudio"
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir / "env_cache.json"

    def _load_all_cache(self) -> Dict[str, Any]:
        """Load cache from memory if available, otherwise from disk once."""
        if type(self)._all_cache is not None:
            return type(self)._all_cache
        f = self._get_cache_file()
        if not f.exists():
            type(self)._all_cache = {}
            return type(self)._all_cache
        try:
            type(self)._all_cache = json.load(open(f, encoding="utf-8"))
        except (json.JSONDecodeError, IOError):
            type(self)._all_cache = {}
        return type(self)._all_cache

    def _save_all_cache(self, data: Dict[str, Any]) -> None:
        type(self)._all_cache = data  # update memory cache
        try:
            cache_file = self._get_cache_file()
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            _log.warning(f"⚠️ [Cache] Write error: {e}")

    def _cache_key(self, venv_path: Path) -> str:
        """Consistent cache key — always forward slashes, no leading slash on Windows."""
        key = str(venv_path.resolve()).replace("\\", "/").replace("\\\\", "/")
        # pathlib.resolve() on Windows sometimes returns /C:/... — strip leading slash
        if len(key) > 2 and key[0] == "/" and key[2] == ":":
            key = key[1:]
        return key

    def _read_cache(self, venv_path: Path) -> Optional[Dict[str, Any]]:
        all_cache = self._load_all_cache()
        key = self._cache_key(venv_path)
        entry = all_cache.get(key)
        if not entry:
            _log.debug(f"📦 [Cache] MISS: {_fmt_path(key)}")
            return None
        if entry.get("needs_refresh", 1) == 1:
            _log.debug(f"♻️ [Cache] STALE: {_fmt_path(key)} (needs_refresh=1)")
            return None
        _log.debug(f"✅ [Cache] HIT: {_fmt_path(key)} (py={entry.get('python_version','?')} pkgs={entry.get('package_count','?')})")
        return entry

    def write_cache(self, venv_path: Path, python_version: str, package_count: int, size: str) -> None:
        all_cache = self._load_all_cache()
        all_cache[self._cache_key(venv_path)] = {
            "python_version": python_version,
            "package_count": package_count,
            "size": size,
            "needs_refresh": 0,
        }
        self._save_all_cache(all_cache)
        _log.info(f"💾 [Cache] Written: {_fmt_path(venv_path)} → py={python_version} pkgs={package_count} size={size}")
        _log.debug(f"📄 [Cache] File: {_fmt_path(self._get_cache_file())}")

    # ── custom (non-default-folder) environment locations ────────
    # N12 (2026-08-14): Bayram wants base_dir to STAY a fixed default
    # (only Settings changes it), while envs created at a DIFFERENT,
    # one-off location are tracked separately here so list_venvs_fast()
    # still finds them without scanning arbitrary folders on disk.
    # Same env_cache.json pattern/location, separate file.

    def _get_custom_locations_file(self) -> Path:
        return self._get_cache_file().parent / "custom_env_locations.json"

    def _load_custom_locations(self) -> list:
        f = self._get_custom_locations_file()
        if not f.exists():
            return []
        try:
            data = json.load(open(f, encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, IOError):
            return []

    def _save_custom_locations(self, locations: list) -> None:
        try:
            f = self._get_custom_locations_file()
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, "w", encoding="utf-8") as fh:
                json.dump(locations, fh, indent=2)
        except Exception as e:
            _log.warning(f"⚠️ [CustomLoc] Write error: {e}")

    def add_custom_location(self, name: str, path: Path, env_type: str) -> None:
        """Register an env created OUTSIDE base_dir so list_venvs_fast()
        picks it up. Keyed on normalized path (dedupes same-location
        re-registration, e.g. if a name changes later)."""
        locations = self._load_custom_locations()
        key = self._cache_key(path)
        locations = [c for c in locations if self._cache_key(Path(c["path"])) != key]
        locations.append({"name": name, "path": str(path), "env_type": env_type})
        self._save_custom_locations(locations)
        _log.info(f"📌 [CustomLoc] Registered: {name} → {_fmt_path(path)}")

    def remove_custom_location(self, path: Path) -> None:
        locations = self._load_custom_locations()
        key = self._cache_key(path)
        new_locations = [c for c in locations if self._cache_key(Path(c["path"])) != key]
        if len(new_locations) != len(locations):
            self._save_custom_locations(new_locations)

    def invalidate_cache(self, venv_path: Path) -> None:
        all_cache = self._load_all_cache()
        key = self._cache_key(venv_path)
        if key in all_cache:
            all_cache[key]["needs_refresh"] = 1
        else:
            all_cache[key] = {"needs_refresh": 1}
        self._save_all_cache(all_cache)
