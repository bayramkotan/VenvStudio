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
    # B247 (Bayram, 2026-12-04): say what these numbers ARE.
    #
    # The log line read "Dropped env cache (cache schema None -> 2)" and he
    # read the 2 as a version. It is ENV_CACHE_SCHEMA, a counter with no
    # relation to APP_VERSION -- the whole point of B213 is that the two are
    # different things -- but nothing on the line said so, and a bare
    # "None -> 2" next to a version number in every other line reads as one.
    if prev_schema != schema:
        if prev_schema is None:
            return ("one-time: the marker was written by a build older than "
                    "v1.6.116 and records no cache layout number")
        return (f"the cache layout changed (layout {prev_schema} -> {schema}; "
                f"this is not a version number)")
    if version_key(prev_version) < version_key(min_version):
        return f"written by v{prev_version or '<unknown>'}, older than v{min_version}"
    return ""


def apply_env_cache_policy(log=None) -> str:
    """Drop env_cache.json if it has stopped meaning what it says, and
    record what this version wrote. Returns a one-line description of what
    happened, for the log.

    B242 (Bayram, 2026-12-04). env_cache_wipe_reason() was added in B213
    and main.py was taught to use it -- but `vs` and `venvstudio` do not
    run main.py. pyproject.toml points both entry points at src/main.py,
    a second launcher that still held the ORIGINAL version-compare-and-
    delete. So for everyone who installed from PyPI, including Bayram, the
    cache went on being thrown away after every single release and the
    first launch went on paying for a full rescan:

        Version change detected ({"version": "1.6.117", "cache_schema": 2}
        -> 1.6.118) - removed stale cache

    That line is also the marker being printed raw: the old code reads the
    marker as plain text, and since B213 it is JSON.

    src/src_main.py held a third copy of the same block; B249 deleted it,
    since nothing imported it. The comment in src/main.py about the Qt font
    already says what went wrong here:
    "this file being a partial copy of that one is what caused the bug".
    So the policy lives here now, in one function, and the launchers call
    it.
    """
    import json as _json
    from src.utils.constants import (APP_VERSION, ENV_CACHE_SCHEMA,
                                     ENV_CACHE_MIN_VERSION)
    from src.utils.platform_utils import get_config_dir

    def _say(msg, warn=False):
        if log is not None:
            try:
                (log.warning if warn else log.info)(msg)
            except Exception:
                pass
        return msg

    try:
        _cfg_dir = Path(get_config_dir())
        _marker = _cfg_dir / ".venvstudio_last_version"
        _cache_file = _cfg_dir / "env_cache.json"

        _prev, _prev_schema = "", None
        if _marker.exists():
            try:
                _raw = _marker.read_text(encoding="utf-8",
                                         errors="replace").strip()
                try:
                    _d = _json.loads(_raw)
                    _prev = str(_d.get("version", ""))
                    _prev_schema = _d.get("cache_schema")
                except Exception:
                    _prev = _raw            # plain-text marker, pre-B213
            except Exception:
                pass

        _why = env_cache_wipe_reason(_prev, _prev_schema,
                                     ENV_CACHE_SCHEMA, ENV_CACHE_MIN_VERSION)
        _out = ""
        if _why:
            if _cache_file.exists():
                try:
                    _cache_file.unlink()
                    _out = _say(f"Env cache dropped -- {_why}. "
                                f"From the next launch it survives releases.")
                except Exception as _ce:
                    _out = _say(f"Could not remove stale cache: {_ce}", True)
            else:
                _out = _say(f"No env cache to drop -- {_why}")
        elif _prev and _prev != APP_VERSION:
            _out = _say(f"Env cache kept across v{_prev} -> v{APP_VERSION} "
                        f"(cache layout {ENV_CACHE_SCHEMA} unchanged)")
        else:
            _out = "env cache kept"

        if _prev != APP_VERSION or _prev_schema != ENV_CACHE_SCHEMA:
            try:
                _cfg_dir.mkdir(parents=True, exist_ok=True)
                _marker.write_text(
                    _json.dumps({"version": APP_VERSION,
                                 "cache_schema": ENV_CACHE_SCHEMA}),
                    encoding="utf-8")
            except Exception as _ve:
                _say(f"Could not write version marker: {_ve}", True)
        return _out
    except Exception as _e:
        return _say(f"Env cache policy skipped: {_e}", True)


def is_inside(key: str, base_key: str) -> bool:
    """Is this cache key the base directory, or something under it?

    B223 (Bayram, 2026-12-04). sync_cache_with_disk asked
    `key.startswith(base_key)`, and a plain string prefix does not mean
    "inside a directory":

        base_key   /home/bayram/venv
        key        /home/bayram/venv-old/ml     startswith -> True

    `venv-old`, `venv2`, `venvs`, `venv_backup` -- any sibling whose name
    begins with the base directory's name. Those keys were then checked
    against the names of the base directory's own children, never found,
    and deleted. Every launch: the cache entry for each such environment
    was thrown away, so the next list re-ran the interpreter and pip for
    it from scratch, and then wrote a cache entry that the following
    launch deleted again.

    Keys come from _cache_key, which resolves the path and uses forward
    slashes on every platform, so one separator is all that is needed to
    tell a child from a sibling. Windows paths are compared case-folded
    because the filesystem is: C:/Users/... and c:/users/... are the same
    directory and must not produce two entries.
    """
    import platform as _p
    if not key or not base_key:
        return False
    _k, _b = key, base_key.rstrip("/")
    if _p.system().lower() == "windows":
        _k, _b = _k.lower(), _b.lower()
    return _k == _b or _k.startswith(_b + "/")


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
            # B224: `with`, so the handle is closed here rather than
            # whenever the garbage collector gets to it.
            with open(f, encoding="utf-8") as _fh:
                type(self)._all_cache = json.load(_fh)
        except (json.JSONDecodeError, IOError, OSError, ValueError):
            type(self)._all_cache = {}
        if not isinstance(type(self)._all_cache, dict):
            type(self)._all_cache = {}
        return type(self)._all_cache

    def _save_all_cache(self, data: Dict[str, Any]) -> None:
        type(self)._all_cache = data  # update memory cache
        try:
            cache_file = self._get_cache_file()
            cache_file.parent.mkdir(parents=True, exist_ok=True)

            # B224 (Bayram, 2026-12-04): write a new file and move it over
            # the old one, rather than truncating the real file and filling
            # it in.
            #
            # open(cache_file, "w") empties env_cache.json before the first
            # byte of the new content is written. From that moment until
            # json.dump returns, the file on disk is the wrong length --
            # empty, or half an entry. Anything that interrupts the app in
            # that window leaves it that way: closing the laptop lid, the
            # process being killed, the machine losing power, or Windows
            # ending the process at shutdown. The next launch reads it,
            # gets a JSONDecodeError, falls back to {} and rescans every
            # environment -- the 2.5-second startup instead of the 0.4-
            # second one, with no indication of why.
            #
            # os.replace is atomic on POSIX and on Windows (MoveFileEx with
            # MOVEFILE_REPLACE_EXISTING), so a reader sees either the whole
            # old file or the whole new one and never a partial write. The
            # temporary file is created in the same directory because a
            # rename across filesystems is not atomic -- and on Linux the
            # config directory and /tmp are routinely different mounts.
            import os as _os
            import tempfile as _tf
            _fd, _tmp = _tf.mkstemp(dir=str(cache_file.parent),
                                    prefix=".env_cache-", suffix=".tmp")
            try:
                with _os.fdopen(_fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    _os.fsync(f.fileno())
                _os.replace(_tmp, str(cache_file))
            except Exception:
                try:
                    _os.unlink(_tmp)
                except OSError:
                    pass
                raise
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
        # Up to 1.6.137 the packaged builds asked themselves for the Python
        # version of pipx and wrote "VenvStudio v1.6.136" down as the answer.
        if str(entry.get("python_version", "")).startswith("VenvStudio"):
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

    def drop_cache(self, venv_path: Path) -> None:
        """Forget an environment that is going away, or one about to be made.

        B303. The cache is filed under the path, and nothing removed the
        entry on delete. Deleting `ml` and creating a new `ml` showed the
        new, empty environment with the old one's packages and size.
        """
        try:
            all_cache = self._load_all_cache()
            if all_cache.pop(self._cache_key(Path(venv_path)), None) is not None:
                self._save_all_cache(all_cache)
        except Exception as e:
            _log.debug(f"[Cache] could not drop {venv_path}: {e}")

    def invalidate_cache(self, venv_path: Path) -> None:
        all_cache = self._load_all_cache()
        key = self._cache_key(venv_path)
        if key in all_cache:
            all_cache[key]["needs_refresh"] = 1
        else:
            all_cache[key] = {"needs_refresh": 1}
        self._save_all_cache(all_cache)
