#!/usr/bin/env python3
"""Does the packaged build actually run?

B294. Given the .exe, the AppImage or the macOS binary, this runs a handful
of commands that need every data file, then opens the window and visits every
page. Anything wrong is exit code 1, and in CI that stops the upload.

    python3 tools/check_frozen.py dist/VenvStudio.exe
    python3 tools/check_frozen.py dist/VenvStudio/VenvStudio
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile

COMMANDS = (
    (["version"], "VenvStudio"),
    (["catalog", "--categories"], "Data Exploration"),
    (["show", "tensorflow"], "tensorflow"),
    (["launch", "--list"], "JupyterLab"),
    (["learn", "--lang", "tr"], "quickstart"),
    (["completion", "bash"], "complete -F"),
)


def _env(home):
    env = dict(os.environ)
    # A clean home, so the build is tested and not the machine's settings.
    env.update(HOME=home, USERPROFILE=home, APPDATA=home, LOCALAPPDATA=home,
               XDG_CONFIG_HOME=home, XDG_CACHE_HOME=home,
               QT_QPA_PLATFORM="offscreen", VENVSTUDIO_NONINTERACTIVE="1",
               VENVSTUDIO_QUIET="1")
    # Nothing of this interpreter may leak into the frozen one.
    for name in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(name, None)
    return env


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("binary")
    ap.add_argument("--timeout", type=int, default=180,
                    help="Seconds for each start; a one-file build unpacks "
                         "itself every time")
    args = ap.parse_args()
    binary = os.path.abspath(args.binary)
    if not os.path.isfile(binary):
        print(f"not there: {binary}")
        return 1
    failed = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        env = _env(home)

        def _run(argv, **extra):
            return subprocess.run(
                [binary, *argv], capture_output=True, text=True,
                encoding="utf-8", errors="replace", cwd=home,
                stdin=subprocess.DEVNULL, timeout=args.timeout,
                env={**env, **extra})

        for argv, expected in COMMANDS:
            name = " ".join(argv)
            try:
                r = _run(argv)
                good = r.returncode == 0 and expected in r.stdout
                detail = f"exit {r.returncode}\n{(r.stderr or r.stdout)[-1500:]}"
            except subprocess.TimeoutExpired:
                good, detail = False, f"no answer in {args.timeout} s"
            print(f"{'ok  ' if good else 'FAIL'} {name}")
            if not good:
                failed += 1
                print(detail)

        try:
            r = _run(["catalog", "--json"])
            count = len(json.loads(r.stdout))
            print(f"ok   catalog --json, {count} packages")
        except Exception as exc:
            failed += 1
            print(f"FAIL catalog --json: {exc}")

        report = os.path.join(home, "selftest.txt")
        try:
            r = _run([], VENVSTUDIO_SELFTEST=report)
            code, tail = r.returncode, (r.stderr or "")[-3000:]
        except subprocess.TimeoutExpired:
            code, tail = "timeout", ""
        pages = ""
        if os.path.exists(report):
            with open(report, encoding="utf-8") as fh:
                pages = fh.read()
        print("window:\n" + (pages or "the window never opened"))
        if code != 0 or not pages:
            failed += 1
            print(f"FAIL window, exit {code}\n{tail}")
    print("the build runs" if not failed else f"{failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
