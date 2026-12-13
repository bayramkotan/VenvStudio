#!/usr/bin/env python3
"""Do the two implementations give the same answer?

B276. The Rust core and the Python core read the same data files, which
stops the DATA drifting apart. Nothing about that stops the LOGIC
drifting apart, and the logic in question is the conflict check -- the
layer every install and every removal goes through, and the one
v1.6.132 existed because the Python CLI went round.

So this asks the question directly: for every rule in the table, across
a grid of Python versions and environment types, does `vs-core check
--json` produce exactly the findings `check_static` produces?

It is exhaustive rather than sampled. 218 rules times 7 Python versions
times 8 environment types is 12,208 answers, and every one of them is
compared -- name, note, reasons, severity, category and alternative. A
sampled check would pass happily while a rule nobody sampled behaved
differently.

Every rule is passed in ONE call per (python, env_type) pair rather than
one call each, so the whole grid is 56 invocations and runs in a couple
of seconds.

    python3 tools/check_rust_parity.py
    python3 tools/check_rust_parity.py --binary path/to/vs-core
    python3 tools/check_rust_parity.py --json report.json

Exit code 0 when they agree, 1 when they do not, 2 when the binary is
not there to ask.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

#: Enough to straddle every boundary in the table, which is checked
#: rather than assumed: tests/test_b276_rust_core.py walks every rule and
#: fails if any gate never fires against this grid.
#:
#: Measured on the table as it stands: floors 3.5-3.12, ceilings
#: 3.10-3.15, latest_python 3.7-3.13. So the grid has to reach 3.4 to sit
#: below the lowest floor and 3.16 to sit above the highest ceiling --
#: without that last one, tensorflow's 3.14 and orange3's 3.15 were never
#: exercised at all, which is what that test found on its first run.
PYTHONS = ("3.4", "3.8", "3.9", "3.10", "3.11", "3.12", "3.13", "3.14",
           "3.15", "3.16")

#: Every backend VenvStudio manages. pipx is the one most rules block.
ENV_TYPES = ("venv", "uv", "poetry", "hatch", "pdm", "pixi", "conda", "pipx")

DEFAULT_BINARY = os.path.join(ROOT, "core-rs", "target", "debug", "vs-core")
RELEASE_BINARY = os.path.join(ROOT, "core-rs", "target", "release", "vs-core")


def find_binary(given: str = "") -> str:
    for candidate in (given, DEFAULT_BINARY, RELEASE_BINARY,
                      DEFAULT_BINARY + ".exe", RELEASE_BINARY + ".exe"):
        if candidate and os.path.exists(candidate):
            return candidate
    return ""


def python_side(packages, python_version, env_type):
    """What check_static says, as plain dicts."""
    from src.core.conflict_resolver import check_static
    report = check_static(packages, python_version=python_version,
                          env_type=env_type)
    return {"blocks": report.blocks, "warnings": report.warnings}


def rust_side(binary, packages, python_version, env_type):
    """What vs-core says, as plain dicts."""
    proc = subprocess.run(
        [binary, "check", "--json", "--python", python_version,
         "--env-type", env_type, "--"] + list(packages),
        capture_output=True, text=True)
    # Exit 3 means it refused, which is an answer, not a failure. Only a
    # code outside {0, 3} means the binary itself went wrong.
    if proc.returncode not in (0, 3):
        raise RuntimeError("vs-core exited %d: %s"
                           % (proc.returncode, proc.stderr.strip()))
    try:
        payload = json.loads(proc.stdout)
    except ValueError as exc:
        raise RuntimeError("vs-core did not print JSON: %s" % exc)
    return {"blocks": payload.get("blocks") or [],
            "warnings": payload.get("warnings") or []}


def differences(want, got, python_version, env_type):
    """Every way the two answers differ, in words a reader can act on."""
    out = []
    for bucket in ("blocks", "warnings"):
        a, b = want[bucket], got[bucket]
        names_a = [f["name"] for f in a]
        names_b = [f["name"] for f in b]
        if names_a != names_b:
            only_py = [n for n in names_a if n not in names_b]
            only_rs = [n for n in names_b if n not in names_a]
            out.append({
                "python": python_version, "env_type": env_type,
                "bucket": bucket, "what": "different packages",
                "only_in_python": only_py, "only_in_rust": only_rs,
            })
            continue
        for fa, fb in zip(a, b):
            for field in ("note", "reasons", "severity", "category",
                          "alternative"):
                if fa.get(field) != fb.get(field):
                    out.append({
                        "python": python_version, "env_type": env_type,
                        "bucket": bucket, "package": fa["name"],
                        "what": field,
                        "in_python": fa.get(field), "in_rust": fb.get(field),
                    })
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--binary", default="",
                        help="the vs-core binary to ask")
    parser.add_argument("--json", default="",
                        help="write the differences to this file")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    binary = find_binary(args.binary)
    if not binary:
        print("vs-core is not built. Build it first:")
        print("    cd core-rs && cargo build")
        return 2

    from src.utils.data_files import load_conflict_rules
    rules, aliases = load_conflict_rules()
    packages = list(rules)

    if not args.quiet:
        print("binary      %s" % binary)
        print("rules       %d" % len(packages))
        print("grid        %d Python versions x %d env types = %d answers"
              % (len(PYTHONS), len(ENV_TYPES),
                 len(packages) * len(PYTHONS) * len(ENV_TYPES)))
        print()

    problems = []
    compared = 0
    for python_version in PYTHONS:
        for env_type in ENV_TYPES:
            want = python_side(packages, python_version, env_type)
            got = rust_side(binary, packages, python_version, env_type)
            problems.extend(differences(want, got, python_version, env_type))
            compared += len(packages)
        if not args.quiet:
            print("  Python %-5s  %s" % (
                python_version,
                "ok" if not problems else "%d fark" % len(problems)))

    # The alias table is the other way a name reaches a rule, and it is
    # keyed inconsistently on purpose -- PyQt5 and pyqt5 both have to
    # land on the same place. Checked separately because the grid above
    # only passes canonical keys.
    alias_problems = []
    probes = sorted(aliases) + ["PyQt5", "tensorflow_gpu", "numpy>=1.26",
                                "rich[jupyter]", "TENSORFLOW", "ta_lib"]
    want = python_side(probes, "3.12", "venv")
    got = rust_side(binary, probes, "3.12", "venv")
    alias_problems = differences(want, got, "3.12", "venv")
    problems.extend(alias_problems)
    if not args.quiet:
        print("  aliases %-5s  %s" % (
            len(probes), "ok" if not alias_problems else
            "%d fark" % len(alias_problems)))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(problems, fh, indent=2, ensure_ascii=False)

    print()
    if problems:
        print("%d DIFFERENCE(S):" % len(problems))
        for p in problems[:25]:
            print("  -", json.dumps(p, ensure_ascii=False))
        if len(problems) > 25:
            print("  ... and %d more" % (len(problems) - 25))
        return 1

    print("%d answers compared, the two implementations agree."
          % (compared + len(probes)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
