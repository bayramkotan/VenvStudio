#!/usr/bin/env python3
"""Does the wheel that ships still carry the brand marks?

B284. v1.6.133 shipped the kotan.tech and VenvStudio marks as data-files
under sys.prefix/share/venvstudio/brand. A `pip install --user` puts
data-files under the user base instead, so on Bayram's Windows machine
the About window and the sidebar strip opened without either picture.
B281 moved the marks into the package, beside links.py, and the unit
tests check the configuration that puts them there.

Configuration is not the wheel. Bayram, 2026-12-14: other people must
not run into this, and it must not happen in the next release. So this
asks the question about the artifact itself, the same way a user meets
it:

  1. take the wheel (the one about to be uploaded, or build one),
  2. install it with --user into an empty, throwaway user base -- the
     exact install that failed,
  3. from a directory outside the repository, so the import cannot fall
     back to the source tree, point sys.prefix at a directory that does
     not exist and ask links.brand_icon for every mark at every size.

Any mark not found is a failure, and in CI that stops the upload.

    python3 tools/check_wheel_brand.py                     # builds a wheel
    python3 tools/check_wheel_brand.py --wheel dist/x.whl  # checks that one

Exit code 0 when every mark resolves from the installed wheel, 1 when
one does not, 2 when the check could not run (no pip here, or the wheel
would not build). A machine without pip skips with 2 and says so; CI
always has pip, so there the check always runs.
"""

import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Runs inside the installed copy. sys.prefix is pointed somewhere that
# does not exist, so the only way a mark can be found is next to the
# installed links.py -- which is the whole point of B281.
PROBE = r"""
import os, sys, json
from src.utils import links
sys.prefix = os.path.join(os.sep, "kesinlikle", "olmayan", "prefix")
out = {"links": links.__file__, "marks": {}}
for name, _label, _url in links.BRANDS:
    for size in (26, 48) + tuple(links.BRAND_SIZES):
        out["marks"]["%s@%d" % (name, size)] = links.brand_icon(name, size)
print(json.dumps(out))
"""


def _run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **kw)


def _build(dest):
    r = _run([sys.executable, "-m", "pip", "wheel", "--no-deps", "-q",
              "-w", dest, ROOT])
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        return None
    found = glob.glob(os.path.join(dest, "venvstudio-*.whl"))
    return found[0] if found else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--wheel", help="check this wheel instead of building one")
    args = ap.parse_args()

    if _run([sys.executable, "-m", "pip", "--version"]).returncode != 0:
        print("SKIP: pip is not available for %s" % sys.executable)
        return 2

    with tempfile.TemporaryDirectory() as tmp:
        wheel = args.wheel
        if wheel:
            matches = glob.glob(wheel)
            wheel = matches[0] if len(matches) == 1 else None
            if not wheel:
                print("no single wheel matches %s" % args.wheel)
                return 2
        else:
            wheel = _build(os.path.join(tmp, "dist"))
            if not wheel:
                print("the wheel did not build")
                return 2
        print("wheel       %s" % os.path.basename(wheel))

        env = dict(os.environ)
        env["PYTHONUSERBASE"] = os.path.join(tmp, "userbase")
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONNOUSERSITE", None)
        r = _run([sys.executable, "-m", "pip", "install", "-q", "--user",
                  "--no-deps", "--no-warn-script-location",
                  "--break-system-packages", wheel], env=env)
        if r.returncode != 0:
            print(r.stdout + r.stderr)
            print("the wheel would not install with --user")
            return 2
        print("installed   --user into an empty user base")

        outside = os.path.join(tmp, "elsewhere")
        os.makedirs(outside)
        r = _run([sys.executable, "-c", PROBE], env=env, cwd=outside)
        if r.returncode != 0:
            print(r.stdout + r.stderr)
            print("the installed copy would not import")
            return 1

        result = json.loads(r.stdout.strip().splitlines()[-1])
        if not os.path.abspath(result["links"]).startswith(
                os.path.abspath(env["PYTHONUSERBASE"])):
            print("imported %s, not the installed copy" % result["links"])
            return 1
        missing = sorted(k for k, v in result["marks"].items() if not v)
        print("resolved    %d of %d (sys.prefix pointed nowhere)"
              % (len(result["marks"]) - len(missing), len(result["marks"])))
        if missing:
            print("MISSING     " + ", ".join(missing))
            return 1
        print("the wheel carries every brand mark")
        return 0


if __name__ == "__main__":
    sys.exit(main())
