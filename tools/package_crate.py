#!/usr/bin/env python3
"""Stage the Rust core as a crate that stands on its own.

    python3 tools/package_crate.py            # stage it in build/crate
    python3 tools/package_crate.py --check    # and build it the way crates.io will
    python3 tools/package_crate.py --publish  # and upload it (CARGO_REGISTRY_TOKEN)

core-rs reads src/utils/*.json, which is outside the crate, and cargo packs
nothing from outside. The staged copy has the three files in data/, the
licence, and the version from src/utils/constants.py -- so the number is
written in one place and `cargo install venvstudio-core` gives the same
version as `pip install venvstudio`.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(ROOT, "build", "crate")
DATA = ("conflict_rules.json", "package_catalog.json", "applications.json")


def app_version() -> str:
    with open(os.path.join(ROOT, "src", "utils", "constants.py"),
              encoding="utf-8") as fh:
        return re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', fh.read(),
                         re.M).group(1)


def _set_version(path, pattern, version):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    text, count = re.subn(pattern, rf'\g<1>"{version}"', text, count=1,
                          flags=re.M)
    if count != 1:
        raise SystemExit(f"no version line in {path}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def stage() -> str:
    version = app_version()
    shutil.rmtree(STAGE, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "core-rs"), STAGE,
                    ignore=shutil.ignore_patterns("target", "data"))
    os.makedirs(os.path.join(STAGE, "data"))
    for name in DATA:
        shutil.copy2(os.path.join(ROOT, "src", "utils", name),
                     os.path.join(STAGE, "data", name))
    shutil.copy2(os.path.join(ROOT, "LICENSE"), os.path.join(STAGE, "LICENSE"))
    _set_version(os.path.join(STAGE, "Cargo.toml"), r"^(version = )\"[^\"]+\"",
                 version)
    _set_version(os.path.join(STAGE, "Cargo.lock"),
                 r"^(name = \"venvstudio-core\"\nversion = )\"[^\"]+\"", version)
    return version


def _cargo(*args) -> int:
    print("$ cargo " + " ".join(args), flush=True)
    return subprocess.call(["cargo", *args], cwd=STAGE)


def already_there(version) -> bool:
    """crates.io refuses a version twice; a re-run release must not fail."""
    import urllib.error
    import urllib.request
    request = urllib.request.Request(
        f"https://crates.io/api/v1/crates/venvstudio-core/{version}",
        headers={"User-Agent": "VenvStudio release (bayramkotan/VenvStudio)"})
    try:
        with urllib.request.urlopen(request, timeout=20):
            return True
    except urllib.error.HTTPError as exc:
        return exc.code != 404
    except OSError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--publish", action="store_true")
    args = ap.parse_args()
    version = stage()
    print(f"venvstudio-core {version} staged in {STAGE}")
    # --allow-dirty: build/ is not tracked, so to cargo every file is new.
    if args.check:
        return _cargo("package", "--locked", "--allow-dirty")
    if args.publish:
        if already_there(version):
            print(f"venvstudio-core {version} is on crates.io already.")
            return 0
        return _cargo("publish", "--locked", "--allow-dirty")
    return 0


if __name__ == "__main__":
    sys.exit(main())
