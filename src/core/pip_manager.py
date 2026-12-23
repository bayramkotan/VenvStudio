"""
VenvStudio - Pip Manager
Package installation, removal, listing, and search operations
"""

import subprocess
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from src.utils.platform_utils import get_pip_executable, get_python_executable


@dataclass
class PackageInfo:
    """Information about an installed package."""
    name: str
    version: str
    latest_version: str = ""
    summary: str = ""
    is_outdated: bool = False


def _tool(name: str) -> str:
    """PATH first, then where the tool installs itself (B230)."""
    import shutil
    found = shutil.which(name)
    if found:
        return found
    from src.core.tool_registry import find_tool
    return find_tool(name)


class PipManager:
    """Manages pip/uv operations for a specific virtual environment."""

    def __init__(self, venv_path: Path, backend: str = "pip", env_type: str = "venv"):
        self.venv_path = venv_path
        self.env_type = env_type  # N7: hatch/pdm/pixi use different install commands
        self.pip_exe = get_pip_executable(venv_path)
        self.python_exe = get_python_executable(venv_path)
        self._ssl_available = None  # cached SSL check
        self._backend = backend  # "pip" or "uv"
        self._uv_exe = None  # cached uv path
        self._shared_cache_dir: str = ""  # set by package_panel if shared cache enabled

    def _find_uv(self) -> Optional[str]:
        """Find uv executable — check venv, system Scripts, then PATH."""
        if self._uv_exe is not None:
            return self._uv_exe if self._uv_exe else None
        import shutil, sys, os
        from src.utils.platform_utils import get_platform
        is_win = get_platform() == "windows"

        # 1. Check venv Scripts/bin
        if is_win:
            venv_uv = self.venv_path / "Scripts" / "uv.exe"
        else:
            venv_uv = self.venv_path / "bin" / "uv"
        if venv_uv.exists():
            self._uv_exe = str(venv_uv)
            return self._uv_exe

        # 2. System PATH
        found = _tool("uv")
        if found:
            self._uv_exe = found
            return self._uv_exe

        # 3. Scripts dir next to system python
        scripts_dir = os.path.join(os.path.dirname(sys.executable),
                                    "Scripts" if is_win else "bin")
        uv_cand = os.path.join(scripts_dir, "uv.exe" if is_win else "uv")
        if os.path.isfile(uv_cand):
            self._uv_exe = uv_cand
            return self._uv_exe

        # 4. User base Scripts (pip install --user uv)
        try:
            import site
            user_scripts = os.path.join(
                site.getusersitepackages(), "..", "..",
                "Scripts" if is_win else "bin"
            )
            uv_user = os.path.normpath(os.path.join(
                user_scripts, "uv.exe" if is_win else "uv"
            ))
            if os.path.isfile(uv_user):
                self._uv_exe = uv_user
                return self._uv_exe
        except Exception:
            pass

        self._uv_exe = ""
        return None

    def _ensure_uv(self, callback=None) -> bool:
        """Ensure uv is available, install globally if not."""
        if self._find_uv():
            return True
        # Try to install uv via pip (into venv)
        try:
            if callback:
                callback("Installing uv (one-time setup)...")
            from src.utils.platform_utils import subprocess_args
            result = subprocess.run(
                [str(self.python_exe), "-m", "pip", "install", "uv"],
                **subprocess_args(capture_output=True, text=True, timeout=120)
            )
            if result.returncode == 0:
                self._uv_exe = None  # reset cache
                return self._find_uv() is not None
        except Exception:
            pass
        return False

    @property
    def backend(self) -> str:
        return self._backend

    @backend.setter
    def backend(self, value: str):
        self._backend = value if value in ("pip", "uv") else "pip"

    def _check_ssl(self) -> bool:
        """Check if SSL is available in this environment's Python."""
        if self._ssl_available is not None:
            return self._ssl_available
        try:
            from src.utils.platform_utils import subprocess_args, appimage_clean_env
            import os, sys
            kwargs = subprocess_args(capture_output=True, text=True, timeout=5)
            # AppImage/EXE'de SSL sertifika yolunu ayarla
            if os.environ.get("APPIMAGE") or getattr(sys, "frozen", False):
                env = kwargs.get("env") or os.environ.copy()
                for cp in (
                    "/etc/ssl/certs/ca-certificates.crt",
                    "/etc/pki/tls/certs/ca-bundle.crt",
                    "/etc/ssl/ca-bundle.pem",
                ):
                    if os.path.isfile(cp):
                        env["SSL_CERT_FILE"] = cp
                        env["REQUESTS_CA_BUNDLE"] = cp
                        break
                env.pop("APPIMAGE", None)
                env.pop("APPDIR", None)
                env.pop("ARGV0", None)
                env.pop("OWD", None)
                kwargs["env"] = env
            result = subprocess.run(
                [str(self.python_exe), "-c", "import ssl; print('OK')"],
                **kwargs
            )
            self._ssl_available = result.returncode == 0 and "OK" in result.stdout
        except Exception:
            self._ssl_available = False
        return self._ssl_available

    def _run_pip(self, args: List[str], timeout: int = 120) -> subprocess.CompletedProcess:
        """Run a pip/uv command and return the result."""
        from src.utils.platform_utils import subprocess_args
        import os, sys

        # Sistem SSL sertifika dosyasını bul
        _cert_path = None
        for _cp in (
            "/etc/ssl/certs/ca-certificates.crt",
            "/etc/pki/tls/certs/ca-bundle.crt",
            "/etc/ssl/ca-bundle.pem",
            "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem",
        ):
            if os.path.isfile(_cp):
                _cert_path = _cp
                break

        # Resolve shared cache dir
        _cache_dir = (self._shared_cache_dir or "").strip()

        # Use uv if selected and available
        if self._backend == "uv":
            uv_exe = self._find_uv()
            if uv_exe:
                cmd = [uv_exe, "pip"] + args + ["--python", str(self.python_exe)]
            else:
                # Fallback: try python -m uv (uv might be installed as a package)
                cmd = [str(self.python_exe), "-m", "uv", "pip"] + args
        else:
            cmd = [str(self.python_exe), "-m", "pip"] + args
            # Add --cert if SSL cert found
            if _cert_path and args and args[0] in ("install", "download", "list", "search"):
                cmd.extend(["--cert", _cert_path])
            # Add --cache-dir for pip if shared cache is enabled
            if _cache_dir and args and args[0] in ("install", "download"):
                cmd.extend(["--cache-dir", _cache_dir])

        # SSL sertifika dosyasını her zaman ayarla
        sp_kwargs = subprocess_args(capture_output=True, text=True, timeout=timeout)
        import os
        # subprocess_args already provides a clean env on AppImage (Linux).
        # If it didn't set one (Windows / non-AppImage Linux), copy os.environ.
        # Use explicit None check so we don't discard a valid clean env dict.
        env = sp_kwargs["env"] if "env" in sp_kwargs else os.environ.copy()
        # Belt-and-suspenders: always strip these on Linux regardless of AppImage detection.
        # They can leak from parent shells and break PyQt5 / PyQtWebEngine in venvs.
        if sys.platform == "linux":
            for _var in (
                "LD_LIBRARY_PATH", "LD_PRELOAD",
                "PYTHONPATH", "PYTHONHOME",
                "APPIMAGE", "APPDIR", "ARGV0", "OWD",
                "APPIMAGE_EXTRACT_AND_RUN",
                "GDK_PIXBUF_MODULEDIR", "GDK_PIXBUF_MODULE_FILE",
                "GIO_MODULE_DIR", "GIO_EXTRA_MODULES",
                "GSETTINGS_SCHEMA_DIR",
            ):
                env.pop(_var, None)
        else:
            # Windows: only strip the handful that can appear cross-platform
            env.pop("APPIMAGE", None)
            env.pop("APPDIR", None)
            env.pop("ARGV0", None)
            env.pop("OWD", None)
        if "SSL_CERT_FILE" not in env:
            for cp in (
                "/etc/ssl/certs/ca-certificates.crt",
                "/etc/pki/tls/certs/ca-bundle.crt",
                "/etc/ssl/ca-bundle.pem",
                "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem",
            ):
                if os.path.isfile(cp):
                    env["SSL_CERT_FILE"] = cp
                    env["REQUESTS_CA_BUNDLE"] = cp
                    break
        # uv: inject UV_CACHE_DIR if shared cache enabled
        if _cache_dir and self._backend == "uv":
            env["UV_CACHE_DIR"] = _cache_dir

        sp_kwargs["env"] = env

        return subprocess.run(cmd, **sp_kwargs)

    def _is_pipx_home(self) -> bool:
        """True when venv_path is the pipx home rather than a real venv.

        pipx home has no site-packages of its own: every app lives in its own
        environment under <home>/venvs/<app>/.
        """
        try:
            from src.utils.platform_utils import get_pipx_home
            _home = get_pipx_home()
            if not _home:
                return False
            return Path(_home).resolve() == Path(self.venv_path).resolve()
        except Exception:
            return False

    def _list_pipx_packages(self) -> List[PackageInfo]:
        """List apps installed with pipx.

        Running pip list against the pipx home returns nothing, because the
        apps are installed into separate environments under venvs/. That
        emptiness made the launcher believe nothing was installed and offer
        to install an app that was already there.
        """
        from src.utils.platform_utils import get_pipx_cmd, subprocess_args
        try:
            _cmd = get_pipx_cmd()
            if not _cmd:
                return []
            result = subprocess.run(
                list(_cmd) + ["list", "--json"],
                **subprocess_args(capture_output=True, text=True, timeout=60)
            )
            if result.returncode != 0:
                return []
            _data = json.loads(result.stdout)
            _out = []
            for _name, _entry in (_data.get("venvs") or {}).items():
                _meta = (_entry or {}).get("metadata", {})
                _main = _meta.get("main_package", {})
                _out.append(PackageInfo(
                    name=_main.get("package") or _name,
                    version=_main.get("package_version", ""),
                ))
            return _out
        except (json.JSONDecodeError, subprocess.TimeoutExpired, Exception):
            return []

    def list_packages(self) -> List[PackageInfo]:
        """List all installed packages."""
        if self._is_pipx_home():
            return self._list_pipx_packages()
        try:
            result = self._run_pip(["list", "--format=json"])
            if result.returncode == 0:
                raw = json.loads(result.stdout)
                return [
                    PackageInfo(name=p["name"], version=p["version"])
                    for p in raw
                ]
        except (json.JSONDecodeError, subprocess.TimeoutExpired, Exception):
            pass
        from src.core.venv_manager_common import installed_from_disk
        return [PackageInfo(name=n, version=v)
                for n, v in installed_from_disk(self.venv_path)]

    def list_outdated(self) -> List[PackageInfo]:
        """List outdated packages."""
        try:
            result = self._run_pip(["list", "--outdated", "--format=json"], timeout=60)
            if result.returncode == 0:
                raw = json.loads(result.stdout)
                return [
                    PackageInfo(
                        name=p["name"],
                        version=p["version"],
                        latest_version=p.get("latest_version", ""),
                        is_outdated=True,
                    )
                    for p in raw
                ]
        except (json.JSONDecodeError, subprocess.TimeoutExpired, Exception):
            pass
        return []

    def install_packages(
        self,
        packages: List[str],
        upgrade: bool = False,
        callback=None,
    ) -> Tuple[bool, str]:
        """
        Install one or more packages.
        Returns (success, output_message).
        """
        if not packages:
            return False, "No packages specified"

        # N7: Route to the correct tool for hatch/pdm/pixi
        if self.env_type == "hatch":
            return self._install_hatch(packages, upgrade=upgrade, callback=callback)
        if self.env_type == "pdm":
            return self._install_pdm(packages, upgrade=upgrade, callback=callback)
        if self.env_type == "pixi":
            return self._install_pixi(packages, upgrade=upgrade, callback=callback)
        if self.env_type == "poetry":
            return self._install_poetry(packages, upgrade=upgrade, callback=callback)

        # conda envs may ship without pip (e.g. `micromamba create python=3.13`).
        # Installing a pip app (Gradio, Streamlit...) then failed with
        # "[WinError 2]". Bootstrap pip via ensurepip if it's missing.
        try:
            import subprocess as _sp
            from src.utils.platform_utils import subprocess_args as _spa
            _check = _sp.run([str(self.python_exe), "-m", "pip", "--version"],
                             **_spa(capture_output=True, text=True, timeout=30))
            if _check.returncode != 0:
                if callback:
                    callback("pip not found in this env — bootstrapping via ensurepip...")
                _sp.run([str(self.python_exe), "-m", "ensurepip", "--upgrade"],
                        **_spa(capture_output=True, text=True, timeout=120))
        except Exception:
            pass

        # If uv backend selected, ensure it's available
        if self._backend == "uv":
            if not self._ensure_uv(callback):
                if callback:
                    callback("uv not available, falling back to pip...")
                self._backend = "pip"  # temporary fallback

        cmd = ["install"]
        if upgrade:
            cmd.append("--upgrade")
        cmd.extend(packages)

        try:
            if callback:
                callback(f"Installing: {', '.join(packages)}...")

            result = self._run_pip(cmd, timeout=300)

            output = result.stdout + result.stderr

            if result.returncode == 0:
                return True, output
            else:
                # B194/F206: pip says "No matching distribution" for two
                # different reasons and this branch assumed the first one.
                #
                # Bayram, 2026-07-24: tensorflow into a Python 3.14.5
                # environment answered "Please check the package names".
                # The name was right; there is no 3.14 wheel. He went
                # looking for a typo. Telling someone to check something
                # that is already correct is worse than saying nothing: it
                # sends them away from the cause.
                #
                # Each name is now asked about separately -- does PyPI know
                # it, and does anything install on THIS Python -- so the
                # answer names which of the two it is, with a did-you-mean
                # for a real typo and the versions that do work for the
                # other.
                if "No matching distribution" in output or "Could not find" in output:
                    _why = self._explain_not_found(packages, output)
                    if _why:
                        return False, _why
                    # Could not reach PyPI to tell the two apart. pip's own
                    # words beat a guess.
                    return False, f"Installation failed:\n{output}"
                return False, f"Installation failed:\n{output}"

        except subprocess.TimeoutExpired:
            return False, "Installation timed out (300s)"
        except Exception as e:
            return False, f"Error: {str(e)}"

    def _env_python_xy(self):
        """(major, minor) of the environment's own Python, or None.

        Asked of the interpreter rather than assumed from the host: the
        whole point is that the environment may be on a different Python
        from the one VenvStudio runs on.
        """
        try:
            from src.utils.platform_utils import subprocess_args as _spa
            _r = subprocess.run(
                [str(self.python_exe), "-c",
                 "import sys;print('%d.%d'%sys.version_info[:2])"],
                **_spa(capture_output=True, text=True, timeout=10))
            _v = (_r.stdout or _r.stderr).strip().split(".")
            return (int(_v[0]), int(_v[1]))
        except Exception:
            return None

    def _explain_not_found(self, packages, output: str) -> str:
        """B194/F206: the real reason pip found no distribution, or ""."""
        _xy = self._env_python_xy()
        if not _xy:
            return ""
        import sys as _sys
        _plat = {"win32": "win", "linux": "linux",
                 "darwin": "macos"}.get(_sys.platform, "")
        if not _plat:
            return ""
        try:
            from src.core.package_check import explain_no_distribution
            return explain_no_distribution(packages, _xy[0], _xy[1], _plat,
                                           pip_output=output)
        except Exception:
            return ""

    # ── N7: Modern env install helpers ───────────────────────────────────────

    def _install_hatch(self, packages, upgrade=False, callback=None):
        """Install packages via hatch run pip install."""
        import shutil, subprocess as _sp
        from src.utils.platform_utils import subprocess_args as _spa
        hatch = _tool("hatch")
        if not hatch:
            return False, "hatch not found on PATH"
        cmd = [hatch, "run", "pip", "install"]
        if upgrade:
            cmd.append("--upgrade")
        cmd.extend(packages)
        if callback:
            callback(f"Installing via hatch: {', '.join(packages)}...")
        try:
            r = _sp.run(cmd, capture_output=True, timeout=300,
                        cwd=str(self.venv_path), **_spa(text=True))
            out = r.stdout + r.stderr
            if r.returncode == 0:
                # B44: this installs into the environment and writes NOTHING
                # to pyproject.toml, because hatch has no `add` command to
                # route to. Half a job is acceptable here -- refusing would
                # take away a capability that works -- but only if it is
                # SAID. Silent half-jobs are what this whole item is about.
                out += (
                    "\n\n--- note ---\n"
                    "Installed into the environment only. hatch has no 'add'\n"
                    "command, so pyproject.toml was NOT updated: this package\n"
                    "will be gone the next time the environment is rebuilt.\n"
                    "To keep it, add it to [project] dependencies by hand --\n"
                    "the next 'hatch run' installs it from there.")
                return True, out
            return False, f"hatch install failed:\n{out}"
        except Exception as e:
            return False, f"Error: {e}"

    def _uninstall_with_tool(self, tool: str, args: list, packages,
                             callback=None):
        """Remove packages with the project tool, so pyproject.toml is updated.

        B44. `pip uninstall` empties the environment and leaves the manifest
        saying the package is still required, which is how a removed package
        reappears on the next install.
        """
        import shutil, subprocess as _sp, os as _o
        from src.utils.platform_utils import subprocess_args as _spa
        # B121: same guard as _install_poetry. poetry, pdm and pixi all run
        # in a project directory, and _project_dir() falls back to the
        # environment's own path when there is no project -- which is exactly
        # the case for a cloned environment. Without this the tool answers
        # with its own message about a missing manifest in a virtualenvs
        # cache directory, which tells the user nothing.
        _pdir = self._project_dir()
        if not any((Path(_pdir) / _f).is_file()
                   for _f in ("pyproject.toml", "pixi.toml")):
            return False, (
                f"Could not find the project this environment belongs to.\n\n"
                f"A {tool} environment always serves a project directory, "
                f"and `{tool} remove` takes the package out of that "
                f"project's manifest as well as out of the environment. "
                f"VenvStudio looked for that directory and did not find "
                f"one.\n\n"
                f"If the project is somewhere else, open it once from the "
                f"Projects tab and try again.")
        _exe = _tool(tool)
        if not _exe and tool == "pixi":
            _cand = _o.path.expanduser("~/.pixi/bin/pixi")
            _exe = _cand if _o.path.isfile(_cand) else None
        if not _exe:
            return False, (f"{tool} not found on PATH — cannot remove the "
                           f"package from pyproject.toml. Install {tool}, or "
                           f"edit the manifest by hand.")
        cmd = [_exe] + list(args) + list(packages)
        if callback:
            callback(f"Removing via {tool}: {', '.join(packages)}...")
        try:
            r = _sp.run(cmd, capture_output=True, timeout=600,
                        cwd=_pdir, **_spa(text=True))
            out = r.stdout + r.stderr
            if r.returncode == 0:
                return True, out
            return False, f"{tool} {args[0]} failed:\n{out}"
        except Exception as e:
            return False, f"Error: {e}"

    def _uninstall_hatch_note(self, packages, callback=None):
        """hatch has no remove command, so say what to do instead.

        B44/B65. Verified against hatch 1.18.0: there is no `hatch remove`
        and no `hatch add`. A dependency is added or removed by editing
        [project] dependencies in pyproject.toml, and hatch installs the
        change itself on the next `hatch run` -- it prints "Checking
        dependencies" and fetches it, which was measured.

        Running `pip uninstall` here would empty the environment while
        leaving the manifest asking for the package, and hatch would put it
        straight back. Doing nothing and saying why is the honest answer.
        """
        _names = ", ".join(packages)
        if callback:
            callback(f"hatch has no remove command — {_names} left alone")
        return False, (
            f"hatch has no 'remove' command, so VenvStudio will not touch "
            f"this environment.\n\n"
            f"Remove {_names} from [project] dependencies in the project's "
            f"pyproject.toml. The next 'hatch run' applies the change.\n\n"
            f"Uninstalling with pip instead would empty the environment while "
            f"the manifest still asked for the package, and hatch would "
            f"reinstall it.")

    def _install_poetry(self, packages, upgrade=False, callback=None):
        """Install packages via `poetry add`.

        B44. This branch did not exist: a poetry environment fell through to
        plain `pip install`, which puts the package in the environment and
        writes NOTHING to pyproject.toml. Measured on a fresh `poetry new`
        project -- after `pip install packaging` the module imports fine and
        pyproject.toml still has an empty `dependencies = []`. The package is
        then absent from the project on the next machine, and nothing warned
        anyone. `poetry add` records `packaging (>=26.3,<27.0)` as well as
        installing it.

        There is a second, sharper reason not to let pip loose in a
        tool-managed environment: while measuring this, `pip install` into
        poetry's OWN environment replaced a dependency and broke poetry
        outright (ModuleNotFoundError: cleo). pip does not know what the tool
        pinned; the tool does.
        """
        import shutil, subprocess as _sp
        from src.utils.platform_utils import subprocess_args as _spa
        # B121 (Bayram: add package fails on a CLONED environment).
        # `poetry add` runs in a project directory, and _project_dir() falls
        # back to the environment's own path when it cannot find one. For a
        # cloned environment there IS no project: cloning copies the packages,
        # not the pyproject.toml that a poetry environment exists to serve.
        # Poetry then answered with its own message about not finding a
        # pyproject.toml in a virtualenvs cache directory, which explains
        # nothing to someone who just pressed Add Package.
        _pdir = self._project_dir()
        if not (Path(_pdir) / "pyproject.toml").is_file():
            return False, (
                f"Could not find the project this environment belongs to.\n\n"
                f"A Poetry environment is never standalone: it always serves "
                f"a directory containing pyproject.toml, and `poetry add` "
                f"writes the dependency there as well as installing it. "
                f"VenvStudio looked for that directory and did not find "
                f"one.\n\n"
                f"Searched under:\n  \u2022 the projects you have opened\n"
                f"  \u2022 your environment directory\n"
                f"  \u2022 your projects directory\n\n"
                f"If the project is somewhere else, open it once from the "
                f"Projects tab and try again.")
        # Checked AFTER the project, because a missing project is the reason
        # this cannot work at all -- whether poetry is installed is a
        # secondary question.
        poetry = _tool("poetry")
        if not poetry:
            return False, "poetry not found on PATH"
        cmd = [poetry, "add"] + list(packages)
        if callback:
            callback(f"Installing via poetry: {', '.join(packages)}...")
        try:
            r = _sp.run(cmd, capture_output=True, timeout=600,
                        cwd=_pdir, **_spa(text=True))
            out = r.stdout + r.stderr
            if r.returncode == 0:
                return True, out
            return False, f"poetry add failed:\n{out}"
        except Exception as e:
            return False, f"Error: {e}"

    def _project_dir(self) -> str:
        """Where the project lives, which is not always where the env lives.

        B44. poetry, hatch and pdm keep the project files and the real
        environment in two separate places, and their commands read
        pyproject.toml from the WORKING DIRECTORY. The marker written at
        creation time records the project; without it the env path is the
        best guess available.
        """
        import json as _j
        _m = self.venv_path / ".venvstudio_env"
        if _m.exists():
            try:
                _d = _j.loads(_m.read_text(encoding="utf-8"))
                for _k in ("poetry_project_dir", "project_dir"):
                    _p = _d.get(_k, "")
                    if _p and Path(_p).is_dir():
                        return str(_p)
            except Exception:
                pass

        # B44 second pass. The marker is written when VenvStudio creates the
        # environment, and Bayram's poetry envs were not created by it -- his
        # `ptr-project-fm2xxDZ4-py3.14` has no marker at all, so `poetry add`
        # ran in the virtualenvs directory and answered "could not find a
        # pyproject.toml file ... or its parents".
        #
        # Poetry names an environment after its project, so the mapping runs
        # backwards: `<name>-<8-char hash>-py<version>` yields `ptr-project`.
        # That name is then matched against the projects VenvStudio already
        # knows about, comparing pyproject's own `name` first, because the
        # directory on disk is `ptr_project` while poetry calls it
        # `ptr-project` -- underscores and hyphens are interchangeable to
        # poetry and not to the filesystem.
        _pname = self._poetry_project_name()
        if _pname:
            for _cand in self._known_project_dirs():
                if self._pyproject_name(_cand) == _pname:
                    return _cand
                if Path(_cand).name.replace("_", "-").lower() == _pname:
                    return _cand
        return str(self.venv_path)

    def _poetry_project_name(self) -> str:
        """`ptr-project` from `ptr-project-fm2xxDZ4-py3.14`, or "".

        B141: the pattern lives in platform_utils now, because venv_manager
        needed the same answer and had derived it differently -- with
        rsplit("-", 2), which broke on the double hyphen poetry sometimes
        produces and showed the hash in the environment table.
        """
        from src.utils.platform_utils import poetry_env_display_name
        _n = poetry_env_display_name(self.venv_path.name)
        return _n.lower() if _n != self.venv_path.name else ""

    @staticmethod
    def _pyproject_name(project_dir: str) -> str:
        """The `name` a project calls itself, normalised the way poetry does."""
        try:
            _t = (Path(project_dir) / "pyproject.toml").read_text(
                encoding="utf-8", errors="replace")
        except OSError:
            return ""
        import re as _re
        _m = _re.search(r'^\s*name\s*=\s*["\']([^"\']+)["\']', _t, _re.M)
        return _m.group(1).replace("_", "-").lower() if _m else ""

    @staticmethod
    def _known_project_dirs() -> list:
        """Projects VenvStudio has recorded, newest first."""
        try:
            from src.core.config_manager import ConfigManager as _CM
            _out = []
            for _e in (_CM().get("recent_projects", []) or []):
                _p = _e.get("path") if isinstance(_e, dict) else _e
                if _p and Path(_p).is_dir():
                    _out.append(str(_p))

            # B121: VenvStudio creates poetry projects in the ENVIRONMENT
            # directory -- `poetry new C:\venv\ptr-clone` -- and does not add
            # them to recent_projects, which is a Projects-tab list. So the
            # project it made itself was invisible here, and `poetry add` on
            # a perfectly good environment answered that there was no
            # project. Look there too.
            try:
                _cm = _CM()
                _envdir = ""
                if hasattr(_cm, "get_venv_base_dir"):
                    _envdir = _cm.get_venv_base_dir() or ""
                if not _envdir:
                    _envdir = _cm.get("venv_base_dir", "") or ""
                if _envdir and Path(_envdir).is_dir():
                    for _d in sorted(Path(_envdir).iterdir()):
                        if (_d / "pyproject.toml").is_file():
                            _out.append(str(_d))
                # And where new projects are made from the Projects tab: a
                # project can exist on disk without having been opened since,
                # which is enough for recent_projects not to know it.
                _pdir = _cm.get("last_project_dir", "") or ""
                if _pdir and Path(_pdir).is_dir():
                    for _d in sorted(Path(_pdir).iterdir()):
                        if (_d / "pyproject.toml").is_file():
                            _out.append(str(_d))
            except Exception:
                pass
            return _out
        except Exception:
            return []

    def _install_pdm(self, packages, upgrade=False, callback=None):
        """Install packages via pdm add."""
        import shutil, subprocess as _sp
        from src.utils.platform_utils import subprocess_args as _spa
        pdm = _tool("pdm")
        if not pdm:
            return False, "pdm not found on PATH"
        cmd = [pdm, "add"] + list(packages)
        if callback:
            callback(f"Installing via pdm: {', '.join(packages)}...")
        try:
            r = _sp.run(cmd, capture_output=True, timeout=300,
                        cwd=str(self.venv_path), **_spa(text=True))
            out = r.stdout + r.stderr
            if r.returncode == 0:
                return True, out
            return False, f"pdm add failed:\n{out}"
        except Exception as e:
            return False, f"Error: {e}"

    def _install_pixi(self, packages, upgrade=False, callback=None):
        """Install packages via pixi add --pypi."""
        import shutil, subprocess as _sp, os
        from src.utils.platform_utils import subprocess_args as _spa
        # Prefer ~/.pixi/bin/pixi over system pixi
        pixi = os.path.expanduser("~/.pixi/bin/pixi")
        if not os.path.isfile(pixi):
            pixi = shutil.which("pixi") or "pixi"
        cmd = [pixi, "add", "--pypi"] + list(packages)
        if callback:
            callback(f"Installing via pixi: {', '.join(packages)}...")
        try:
            r = _sp.run(cmd, capture_output=True, timeout=300,
                        cwd=str(self.venv_path), **_spa(text=True))
            out = r.stdout + r.stderr
            if r.returncode == 0:
                return True, out
            return False, f"pixi add failed:\n{out}"
        except Exception as e:
            return False, f"Error: {e}"

    # ─────────────────────────────────────────────────────────────────────────

    def uninstall_packages(
        self,
        packages: List[str],
        callback=None,
    ) -> Tuple[bool, str]:
        """Uninstall one or more packages.

        Flag handling per backend:
        - pip:  needs ``-y`` (otherwise prompts "Proceed (Y/n)?")
        - uv:   does NOT accept ``-y`` (it's already non-interactive;
                ``uv pip uninstall -y …`` errors out with
                "unexpected argument '-y' found"). This was B-uv-uninst.
        B44: that last sentence used to read "Other backends (poetry, pipx,
        conda) are handled outside PipManager — see package_panel.py command
        templates." A grep of package_panel.py for `poetry add`, `poetry
        remove`, `pdm remove` and `pixi remove` returns NOTHING. They were
        not handled anywhere; every one of them ran `pip uninstall`.

        Installing already routed hatch, pdm and pixi to their own tools
        while removing routed none of them -- so a package added with
        `pdm add` (which writes pyproject.toml) was removed with `pip
        uninstall` (which does not). The dependency line survived, and the
        package came back on the next install. Verified on real projects:
        after `poetry remove` and `pdm remove` the line is gone from
        pyproject.toml; after `pip uninstall` it is still there.
        """
        if not packages:
            return False, "No packages specified"

        # Same routing as install_packages. hatch is deliberately absent from
        # both: it has no add and no remove command -- its whole command list
        # is build/check/clean/config/dep/env/fmt/lock/new/project/publish/
        # python/run/self/shell/status/test/version -- so there is nothing to
        # route to. See _uninstall_hatch_note.
        _tool_removers = {
            "poetry": ("poetry", ["remove"]),
            "pdm": ("pdm", ["remove"]),
            "pixi": ("pixi", ["remove", "--pypi"]),
            # NOT uv: env_type "uv" is a plain venv that uv happened to
            # create, and it need not have a pyproject.toml at all -- `uv
            # remove` would fail there. install_packages does not use `uv
            # add` either, and the two must stay symmetric: removing with a
            # manifest-editing command what was installed without one is the
            # exact mismatch this whole item is about.
        }
        if self.env_type in _tool_removers:
            return self._uninstall_with_tool(
                *_tool_removers[self.env_type], packages=packages,
                callback=callback)
        if self.env_type == "hatch":
            return self._uninstall_hatch_note(packages, callback=callback)

        cmd = ["uninstall"]
        if self._backend != "uv":
            cmd.append("-y")
        cmd.extend(packages)

        try:
            if callback:
                callback(f"Uninstalling: {', '.join(packages)}...")

            result = self._run_pip(cmd, timeout=60)
            output = result.stdout + result.stderr

            if result.returncode == 0:
                return True, output
            else:
                return False, f"Uninstall failed:\n{output}"

        except subprocess.TimeoutExpired:
            return False, "Uninstall timed out"
        except Exception as e:
            return False, f"Error: {str(e)}"

    def _detect_backend_kind(self) -> str:
        """Best-effort env kind for export: 'conda' | 'poetry' | 'pipx' | 'plain'.

        PipManager only knows venv_path + backend ('pip'/'uv'), not whether the
        env is conda or poetry. Export must diverge by kind: a conda env's real
        packages come from the conda metadata (pip freeze misses them), and a
        poetry project should export from its lock (pip freeze lists whatever is
        installed, not the declared deps). Detect from on-disk signals.
        """
        try:
            if self._is_pipx_home():
                return "pipx"
        except Exception:
            pass
        try:
            _vp = Path(self.venv_path)
            # conda/micromamba envs carry a conda-meta/ directory
            if (_vp / "conda-meta").is_dir():
                return "conda"
            # poetry: our marker records type, and the real venv lives under a
            # pypoetry cache path
            _marker = _vp / ".venvstudio_env"
            if _marker.exists():
                try:
                    with open(_marker, encoding="utf-8") as _mf:
                        if json.load(_mf).get("type") == "poetry":
                            return "poetry"
                except Exception:
                    pass
            if "pypoetry" in str(_vp).lower():
                return "poetry"
        except Exception:
            pass
        return "plain"

    def _freeze_conda(self) -> str:
        """`micromamba list --export` — captures conda-installed packages that
        `pip freeze` never sees. Falls back to pip freeze if micromamba is
        unavailable, so export still produces something."""
        try:
            from src.core.micromamba_installer import get_micromamba_exe
            from src.utils.platform_utils import subprocess_args
            _mm = get_micromamba_exe()
            if _mm:
                _r = subprocess.run(
                    [str(_mm), "list", "--export", "-p", str(self.venv_path)],
                    **subprocess_args(capture_output=True, text=True, timeout=60)
                )
                if _r.returncode == 0 and _r.stdout.strip():
                    # micromamba prefixes a human header line
                    # ('List of packages in environment: "..."') and may emit
                    # '#'-comment lines. Neither is a valid requirements entry
                    # -- `micromamba create --file` chokes on them -- so strip
                    # anything that isn't a real 'name=version=build' spec.
                    _lines = [
                        _ln for _ln in _r.stdout.splitlines()
                        if _ln.strip() and not _ln.lstrip().startswith("#")
                        and "=" in _ln
                    ]
                    if _lines:
                        return "\n".join(_lines) + "\n"
        except Exception:
            pass
        # Fallback: pip freeze (misses conda-only packages, but better than empty)
        try:
            _r = self._run_pip(["freeze"])
            if _r.returncode == 0:
                return _r.stdout
        except Exception:
            pass
        return ""

    def _freeze_poetry(self) -> str:
        """`poetry export` from the project's lock — the declared/locked deps,
        not just whatever happens to be installed. Needs poetry-plugin-export
        (bundled in older Poetry, separate in 2.x); falls back to pip freeze."""
        try:
            import shutil as _sh
            from src.utils.platform_utils import subprocess_args
            _poetry = _tool("poetry")
            _proj = None
            _marker = Path(self.venv_path) / ".venvstudio_env"
            if _marker.exists():
                try:
                    with open(_marker, encoding="utf-8") as _mf:
                        _proj = json.load(_mf).get("poetry_project_dir") or None
                except Exception:
                    _proj = None
            if _poetry and _proj:
                _r = subprocess.run(
                    [_poetry, "export", "-f", "requirements.txt",
                     "--without-hashes", "--output", "-"],
                    cwd=str(_proj),
                    **subprocess_args(capture_output=True, text=True, timeout=120)
                )
                if _r.returncode == 0 and _r.stdout.strip():
                    return _r.stdout
        except Exception:
            pass
        # Fallback: pip freeze from the real venv
        try:
            _r = self._run_pip(["freeze"])
            if _r.returncode == 0:
                return _r.stdout
        except Exception:
            pass
        return ""

    def freeze(self) -> str:
        """Get pip freeze output (requirements.txt format).

        A pipx home has no site-packages of its own -- every app lives in a
        separate environment under venvs/ -- so `pip freeze` there returns
        nothing and export reported "No packages to export" for an
        environment that plainly listed several apps. Build the same
        name==version lines from what pipx itself reports.
        """
        _kind = self._detect_backend_kind()
        if _kind == "pipx":
            _apps = self._list_pipx_packages()
            if not _apps:
                return ""
            return "\n".join(
                f"{p.name}=={p.version}" if p.version else p.name
                for p in _apps
            ) + "\n"
        if _kind == "conda":
            return self._freeze_conda()
        if _kind == "poetry":
            return self._freeze_poetry()
        try:
            # B119 (Bayram: "Ne varsa export etsin"). Plain `pip freeze`
            # leaves out pip, setuptools and wheel, so an environment holding
            # only those exported an empty file while the table said it had a
            # package. --all lists them, which is what he asked for: export
            # what is in the environment, not what pip judges worth listing.
            result = self._run_pip(["freeze", "--all"])
            if result.returncode == 0:
                return result.stdout
        except (subprocess.TimeoutExpired, Exception):
            pass
        from src.core.venv_manager_common import installed_from_disk
        return "".join(f"{n}=={v}\n"
                       for n, v in installed_from_disk(self.venv_path))

    def export_requirements(self, filepath: Path) -> Tuple[bool, str]:
        """Export installed packages to a requirements.txt file."""
        content = self.freeze()
        if not content:
            return False, "No packages to export"

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return True, f"Requirements exported to {filepath}"
        except IOError as e:
            return False, f"Error exporting: {str(e)}"

    def import_requirements(self, filepath: Path, callback=None) -> Tuple[bool, str]:
        """Install packages from a requirements.txt file."""
        if not filepath.exists():
            return False, f"File not found: {filepath}"

        try:
            if callback:
                callback(f"Installing from {filepath.name}...")

            result = self._run_pip(
                ["install", "-r", str(filepath)],
                timeout=600,
            )
            output = result.stdout + result.stderr

            if result.returncode == 0:
                return True, output
            else:
                return False, f"Some installations failed:\n{output}"

        except subprocess.TimeoutExpired:
            return False, "Installation timed out (600s)"
        except Exception as e:
            return False, f"Error: {str(e)}"

    def search_pypi(self, query: str) -> str:
        """
        Search PyPI for packages (pip search is deprecated, so we provide
        a message directing users to pypi.org).
        """
        return f"Visit https://pypi.org/search/?q={query} to search for packages"

    def get_package_info(self, package_name: str) -> Optional[Dict]:
        """Get detailed info about an installed package."""
        try:
            result = self._run_pip(["show", package_name])
            if result.returncode == 0:
                info = {}
                for line in result.stdout.splitlines():
                    if ": " in line:
                        key, value = line.split(": ", 1)
                        info[key.strip()] = value.strip()
                return info
        except (subprocess.TimeoutExpired, Exception):
            pass
        return None
