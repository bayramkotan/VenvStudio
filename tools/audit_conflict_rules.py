#!/usr/bin/env python3
"""Check CONFLICT_RULES against reality instead of against memory.

B263. The table in constants.py is 218 hand-written entries and it was
written in 2026-08. Packages move: TensorFlow published 3.13 and 3.14
wheels, Orange3 went to 3.15, Keras became a pure-Python wheel with no
upper bound at all. Every one of those left a rule behind that now blocks
an install that would have worked, and a rule that lies in the user's
favour is still a rule that lies.

Reviewing 218 entries by eye does not work at this volume -- it was tried.
So the table is compared with the only source that cannot be out of date:
what PyPI actually serves today.

Two modes, because they answer different questions:

  (default, no network)  Is the table internally coherent? Does any note
                         contradict its own fields, is any min above its
                         own max, does every alias point at a real key?
                         This is what CI runs: it needs no network, so it
                         cannot go red because PyPI was slow.

  --online               Does the table match PyPI? Fetches the current
                         release of every package named in it, reads
                         requires_python and the wheel tags that were
                         actually built, and prints the rules that no
                         longer hold. Exit code 1 if any does not.

Deliberately not run from the application: a GUI that phones 218 PyPI
endpoints on startup would be slow and rude, and the answer changes on
upstream's schedule, not the user's. The audit belongs in the release
process, which is where it is.

    python tools/audit_conflict_rules.py              # CI, offline
    python tools/audit_conflict_rules.py --online     # before a release
    python tools/audit_conflict_rules.py --online --json out.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

VALID_SEVERITY = ("error", "warning")
# B275: the field list used to be written out again here, next to the one
# in the loader. Two copies of the list of legal fields means a field can
# be added to one and rejected by the other, which is the whole class of
# bug this project keeps paying for. One list, imported.
from src.utils.data_files import RULE_FIELDS as _RULE_FIELDS  # noqa: E402

VALID_KEYS = set(_RULE_FIELDS)

#: Keys a rule may carry for whoever edits the JSON. The loader strips
#: them, so audit_offline never sees them and cannot check them -- that
#: is what audit_data_files is for.
EDITOR_KEYS = {"_section", "_history"}

# PyPI is asked for the current release only. 40 s because tensorflow's
# metadata document is large and the runner is not always fast.
PYPI = "https://pypi.org/pypi/%s/json"
TIMEOUT = 40

# Packages that are genuinely not on PyPI. Named rather than guessed, so a
# typo in a rule key still shows up as a miss.
NOT_ON_PYPI = {
    "detectron2": "GitHub only, never published to PyPI",
    "winreg": "part of the standard library on Windows",
}

# Rules that disagree with PyPI ON PURPOSE. Each needs a reason, so that a
# deliberate decision cannot be mistaken for a rule nobody updated -- and
# so that a rule added here has to be argued for in writing.
DELIBERATE = {
    "tensorflow-gpu":
        "Discontinued after 2.12.0. The wheel is a stub that carries no "
        "requires-python, so PyPI reports no upper bound, but 2.12.0 "
        "targeted 3.8-3.11 and the GPU build moved into `tensorflow`. The "
        "ceiling stays at 3.11 so that newer Pythons are told to use that "
        "package instead of installing a stub.",
}


# ── reading the table ──────────────────────────────────────────────────────

def load_rules():
    from src.utils.constants import CONFLICT_RULES, CONFLICT_RULES_ALIASES
    return CONFLICT_RULES, CONFLICT_RULES_ALIASES


def py_tuple(v):
    """"3.12" -> (3, 12). The same two-integer comparison check_static uses."""
    if not v:
        return None
    parts = str(v).strip().split(".")
    try:
        return (int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    except (ValueError, IndexError):
        return None


# ── the offline audit ──────────────────────────────────────────────────────

def audit_offline(rules, aliases):
    """Everything that can be known without asking anyone. Returns problems."""
    problems = []

    for name, rule in sorted(rules.items()):
        where = "CONFLICT_RULES[%r]" % name

        if not isinstance(rule, dict):
            problems.append("%s is not a dict" % where)
            continue

        unknown = set(rule) - VALID_KEYS
        if unknown:
            problems.append("%s has unknown field(s): %s"
                            % (where, ", ".join(sorted(unknown))))

        if rule.get("severity") not in VALID_SEVERITY:
            problems.append("%s severity is %r, not one of %s"
                            % (where, rule.get("severity"), VALID_SEVERITY))

        if name != name.lower().replace("_", "-"):
            problems.append("%s key is not normalised (lowercase, hyphens)"
                            % where)

        lo, hi = py_tuple(rule.get("min_python")), py_tuple(rule.get("max_python"))
        if lo and hi and lo > hi:
            problems.append("%s min_python %s is above max_python %s -- the "
                            "rule can never be satisfied"
                            % (where, rule["min_python"], rule["max_python"]))

        # latest_python is what the CURRENT release needs. Below it pip
        # resolves to an older release, so it is information, never a block;
        # above max_python it would be nonsense.
        latest = py_tuple(rule.get("latest_python"))
        if latest and lo and latest < lo:
            problems.append("%s latest_python %s is below min_python %s"
                            % (where, rule["latest_python"], rule["min_python"]))
        if latest and hi and latest > hi:
            problems.append("%s latest_python %s is above max_python %s"
                            % (where, rule["latest_python"], rule["max_python"]))

        # The note is prose and prose drifts. A note that says "3.13+" while
        # max_python is 3.12 is the exact shape of the TensorFlow rule that
        # went stale: the number in the sentence and the number in the field
        # must agree, or the dialog tells the user two different things.
        # Only claims ABOUT WHEEL AVAILABILITY are compared with the field.
        # A note may mention a Python version for other reasons -- pygame's
        # says distutils was removed in 3.12 -- and that is not a ceiling.
        note = rule.get("note") or ""
        wheel_claim = re.compile(
            r"(?:wheels are not available for|not available for|"
            r"no wheels for|does not (?:yet )?provide wheels for|"
            r"does not support) Python (\d+\.\d+)\+")
        for claim in wheel_claim.findall(note):
            if hi and py_tuple(claim) and py_tuple(claim) <= hi:
                problems.append(
                    "%s note says wheels stop before Python %s+ but "
                    "max_python is %s -- they disagree"
                    % (where, claim, rule["max_python"]))
        for claim in re.findall(r"[Rr]equires Python (\d+\.\d+)\+", note):
            if lo and py_tuple(claim) and py_tuple(claim) != lo:
                problems.append(
                    "%s note requires Python %s+ but min_python is %s"
                    % (where, claim, rule["min_python"]))

        if not note.strip():
            problems.append("%s has no note -- the dialog would show a bare "
                            "package name" % where)

    for alias, target in sorted(aliases.items()):
        if target not in rules:
            problems.append("CONFLICT_RULES_ALIASES[%r] points at %r, which "
                            "is not a rule" % (alias, target))

    return problems


# ── the data files themselves ──────────────────────────────────────────────

def audit_data_files():
    """B275. Check the JSON as written, not as the loaders hand it over.

    The loaders drop every key beginning with an underscore, so a typo in
    one -- `_histroy`, say -- disappears silently and the paragraph
    explaining why a rule reads the way it does is simply gone. Nothing
    would ever say so. This is the check that says so.
    """
    from src.utils import data_files as df

    problems = []

    def need(payload, key, kind, where):
        value = payload.get(key)
        if not isinstance(value, kind) or not value:
            problems.append("%s has no usable %r" % (where, key))
            return None
        return value

    # conflict_rules.json
    where = df.CONFLICT_RULES_FILE
    try:
        payload = df.raw(df.CONFLICT_RULES_FILE)
    except df.DataFileError as exc:
        return ["%s" % exc]
    rules = need(payload, "rules", dict, where)
    need(payload, "aliases", dict, where)
    need(payload, "_about", list, where)
    for name, rule in sorted((rules or {}).items()):
        if not isinstance(rule, dict):
            continue
        strays = {k for k in rule if k.startswith("_")} - EDITOR_KEYS
        if strays:
            problems.append("%s[%r] has unknown editor field(s): %s -- the "
                            "loader drops these, so whatever was written "
                            "there is not being read"
                            % (where, name, ", ".join(sorted(strays))))
        section = rule.get("_section")
        if "_section" in rule and not (isinstance(section, str) and section.strip()):
            problems.append("%s[%r] has an empty _section" % (where, name))
        history = rule.get("_history")
        if "_history" in rule:
            if not isinstance(history, list) or not history:
                problems.append("%s[%r] has an empty _history" % (where, name))
            elif not all(isinstance(p, str) and p.strip() for p in history):
                problems.append("%s[%r] _history should be paragraphs of text"
                                % (where, name))

    # package_catalog.json
    where = df.PACKAGE_CATALOG_FILE
    cats = need(df.raw(df.PACKAGE_CATALOG_FILE), "categories", dict, where)
    for cat, entry in sorted((cats or {}).items()):
        if not isinstance(entry, dict):
            problems.append("%s[%r] is not an object" % (where, cat))
            continue
        if not entry.get("icon"):
            problems.append("%s[%r] has no icon" % (where, cat))
        packages = entry.get("packages")
        if not isinstance(packages, list) or not packages:
            problems.append("%s[%r] has no packages" % (where, cat))
            continue
        for pkg in packages:
            if not isinstance(pkg, dict) or not pkg.get("name"):
                problems.append("%s[%r] has a package with no name"
                                % (where, cat))
            elif not pkg.get("desc"):
                problems.append("%s[%r] package %r has no description"
                                % (where, cat, pkg["name"]))

    # applications.json
    where = df.APPLICATIONS_FILE
    apps = need(df.raw(df.APPLICATIONS_FILE), "applications", list, where)
    seen = set()
    for app in apps or []:
        if not isinstance(app, dict):
            problems.append("%s has an entry that is not an object" % where)
            continue
        name = app.get("name")
        if not name:
            problems.append("%s has an application with no name" % where)
            continue
        if name in seen:
            problems.append("%s has two applications called %r -- the "
                            "launcher would draw two identical cards"
                            % (where, name))
        seen.add(name)
        strays = ({k for k in app if k.startswith("_")} - {"_history"})
        if strays:
            problems.append("%s[%r] has unknown editor field(s): %s"
                            % (where, name, ", ".join(sorted(strays))))
        unknown = set(app) - set(df.APP_FIELDS) - {"_history"}
        if unknown:
            problems.append("%s[%r] has unknown field(s): %s -- the loader "
                            "drops these" % (where, name, ", ".join(sorted(unknown))))
        for field in ("icon_key", "desc", "env_types", "package"):
            if not app.get(field):
                problems.append("%s[%r] has no %s" % (where, name, field))
        lo, hi = py_tuple(app.get("min_python")), py_tuple(app.get("max_python"))
        if lo and hi and lo > hi:
            problems.append("%s[%r] asks for Python %s+ but blocks above %s"
                            % (where, name, app["min_python"], app["max_python"]))
        workdir = app.get("workdir")
        if workdir is not None and workdir not in ("flag", "cwd", "none"):
            problems.append("%s[%r] has workdir %r, which the run path does "
                            "not understand" % (where, name, workdir))

    return problems


# ── the online audit ───────────────────────────────────────────────────────

def fetch(name):
    """(version, requires_python, wheel python minors, unbounded, error).

    `unbounded` is True when the wheels carry no upper limit of their own:
    a pure-Python wheel (`-none-any.whl`) runs anywhere, and a stable-ABI
    wheel (`cp38-abi3`) runs on its own minor AND EVERY LATER ONE. Reading
    an abi3 tag as "supports 3.8 only" is how the PyQt5 rule came to say
    3.12: the newest tag in its filename list is cp38, which looks like an
    old package and is in fact a forward-compatible one.
    """
    import urllib.request

    try:
        req = urllib.request.Request(
            PYPI % name, headers={"User-Agent": "venvstudio-conflict-audit"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as fh:
            data = json.load(fh)
    except Exception as exc:                     # network, 404, bad JSON
        return None, "", [], False, "%s: %s" % (type(exc).__name__, exc)

    info = data.get("info") or {}
    minors, unbounded = set(), False
    for f in data.get("urls") or []:
        fn = f.get("filename") or ""
        for tag in re.findall(r"cp3(\d\d?)", fn):
            minors.add(int(tag))
        if fn.endswith("-none-any.whl") or "abi3" in fn:
            unbounded = True
    return (info.get("version"), info.get("requires_python") or "",
            sorted(minors), unbounded, "")


def upper_bound(requires_python):
    """The highest minor requires_python still allows, or None.

    "<3.15" bars 3.15, so the answer is 3.14. "<3.14.0" bars 3.14 itself.
    """
    best = None
    for op, ver in re.findall(r"(<=|<)\s*3\.(\d+)(?:\.\d+)?", requires_python or ""):
        minor = int(ver)
        if op == "<":
            # "<3.14" allows 3.13; "<3.14.0" also allows only 3.13.
            cand = minor - 1
        else:
            cand = minor
        best = cand if best is None else min(best, cand)
    return best


def lower_bound(requires_python):
    for ver in re.findall(r">=\s*3\.(\d+)", requires_python or ""):
        return int(ver)
    return None


def audit_online(rules, want_json="", _fetch=None):
    """Compare every rule with PyPI. Returns (findings, snapshot).

    `_fetch` replaces the PyPI lookup so that the comparison itself can be
    tested without a network -- which matters, because the comparison is
    where both reading errors were: an abi3 wheel taken for "3.8 only",
    and a declared upper bound ignored.
    """
    import concurrent.futures as cf

    names = sorted(rules)
    snapshot, findings = {}, []
    getter = _fetch or fetch

    if _fetch is not None:
        for name in names:
            snapshot[name] = getter(name)
    else:
        with cf.ThreadPoolExecutor(12) as pool:
            for name, result in zip(names, pool.map(getter, names)):
                snapshot[name] = result

    for name in names:
        rule = rules[name]
        version, requires, minors, unbounded, error = snapshot[name]

        if error:
            if name not in NOT_ON_PYPI:
                findings.append((name, "could not be checked: %s" % error))
            continue

        rule_max = py_tuple(rule.get("max_python"))
        rule_min = py_tuple(rule.get("min_python"))
        rule_latest = py_tuple(rule.get("latest_python"))

        hard_max = upper_bound(requires)
        built = max(minors) if minors else None
        real_floor = lower_bound(requires)

        # ── max_python ──
        # What upstream actually serves: an explicit upper bound in
        # requires_python if there is one, else the newest wheel that was
        # built, else no limit at all for a pure-Python wheel.
        if hard_max is not None:
            real_max = hard_max
        elif unbounded:
            real_max = None
        else:
            real_max = built

        if rule_max and real_max is not None and rule_max[1] < real_max:
            findings.append((name,
                             "max_python %s blocks everything above %s, but "
                             "%s %s is published for 3.%d"
                             % (rule["max_python"], rule["max_python"],
                                name, version, real_max)))
        elif rule_max and real_max is None:
            findings.append((name,
                             "max_python %s has no basis: %s %s ships wheels "
                             "with no upper bound (%s)"
                             % (rule["max_python"], name, version,
                                requires or "no requires-python")))
        elif rule_max is None and hard_max is not None:
            findings.append((name,
                             "no max_python, but %s %s declares %s"
                             % (name, version, requires)))

        # ── min_python ──
        # Raising this to the current release's floor would be wrong: on an
        # older Python pip resolves to an older release and the install
        # succeeds. That is what latest_python records instead.
        if rule_min and real_floor is not None and rule_min[1] > real_floor:
            findings.append((name,
                             "min_python %s is above what %s %s needs (%s)"
                             % (rule["min_python"], name, version, requires)))

        if real_floor is not None and rule_min and real_floor > rule_min[1]:
            want = "3.%d" % real_floor
            if not rule_latest or rule_latest[1] != real_floor:
                findings.append((name,
                                 "latest_python should be %s: %s %s needs it, "
                                 "min_python says %s, so an older Python "
                                 "silently gets an older release"
                                 % (want, name, version, rule["min_python"])))

    kept = [(n, w) for n, w in findings if n not in DELIBERATE]
    for name in sorted({n for n, _ in findings} & set(DELIBERATE)):
        print("  (on purpose) %-20s %s" % (name, DELIBERATE[name]))
    findings = kept

    if want_json:
        with open(want_json, "w", encoding="utf-8") as fh:
            json.dump({k: list(v) for k, v in snapshot.items()}, fh, indent=1)

    return findings, snapshot


# ── entry point ────────────────────────────────────────────────────────────

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--online", action="store_true",
                    help="also compare every rule with PyPI (needs network)")
    ap.add_argument("--json", default="",
                    help="write the PyPI snapshot to this file (--online)")
    args = ap.parse_args(argv)

    rules, aliases = load_rules()
    print("CONFLICT_RULES: %d rules, %d aliases" % (len(rules), len(aliases)))

    problems = audit_offline(rules, aliases) + audit_data_files()
    if problems:
        print("\n%d internal problem(s):" % len(problems))
        for p in problems:
            print("  -", p)
    else:
        print("internal consistency: ok")

    findings = []
    if args.online:
        findings, _ = audit_online(rules, args.json)
        if findings:
            print("\n%d rule(s) no longer match PyPI:" % len(findings))
            for name, why in findings:
                print("  - %-22s %s" % (name, why))
        else:
            print("against PyPI: ok")

    return 1 if (problems or findings) else 0


if __name__ == "__main__":
    sys.exit(main())
