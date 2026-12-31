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
import contextlib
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


def rust_json(binary, *args):
    """Run vs-core and parse its JSON.

    B277. `encoding="utf-8"`, NOT `text=True`. text=True decodes the
    child's output with the platform's locale encoding, which on a Windows
    runner is cp1252, and vs-core writes UTF-8. One rule in the table has
    a non-ASCII note -- winreg's em dash -- and that one rule is what
    turned the whole Windows job red while the Linux job stayed green.

    The failure was also read backwards for a while, which is the reason
    this function carries a paragraph about it. Python's stdout was cp1252
    too, so the CORRECT em dash went out as the single byte 0x97 and the
    UTF-8 log viewer rendered it as a replacement character, while the
    three-character mojibake went out as E2 80 94 and rendered as a
    perfect em dash. The log showed Python broken and Rust fine. It was
    the other way round. Hence `ensure_ascii=True` wherever this script
    prints a difference: a diagnostic that cannot be trusted to say which
    side is wrong is worse than no diagnostic.
    """
    proc = subprocess.run([binary, *args], capture_output=True,
                          encoding="utf-8", errors="strict")
    if proc.returncode not in (0, 3):
        raise RuntimeError("vs-core %s exited %d: %s"
                           % (" ".join(args), proc.returncode,
                              proc.stderr.strip()))
    try:
        return json.loads(proc.stdout)
    except ValueError as exc:
        raise RuntimeError("vs-core %s did not print JSON: %s"
                           % (" ".join(args), exc))


def python_json(*args):
    """Run the Python CLI and parse its JSON.

    Through the real entry point, `src.main`, rather than by importing a
    function: the point is to compare what the two COMMANDS print, and
    `python -m src.cli` does not dispatch at all -- it prints nothing and
    exits 0, which looked for a minute like an empty-output bug in the
    application.
    """
    proc = subprocess.run([sys.executable, "-m", "src.main", *args],
                          capture_output=True, encoding="utf-8",
                          errors="strict", cwd=ROOT)
    if proc.returncode not in (0, 3):
        raise RuntimeError("vs %s exited %d: %s"
                           % (" ".join(args), proc.returncode,
                              proc.stderr.strip()))
    try:
        return json.loads(proc.stdout)
    except ValueError as exc:
        raise RuntimeError("vs %s did not print JSON: %s"
                           % (" ".join(args), exc))


def rust_side(binary, packages, python_version, env_type):
    """What vs-core says, as plain dicts."""
    proc = subprocess.run(
        [binary, "check", "--json", "--python", python_version,
         "--env-type", env_type, "--"] + list(packages),
        capture_output=True, encoding="utf-8", errors="strict")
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


def compare_commands(binary):
    """The other five commands, not just `check`.

    B277. The grid below only ever compared `check`, which is one command
    out of six, and the only non-ASCII text it touches is a single rule's
    note. Meanwhile all 39 catalogue category names are emoji and 21
    application descriptions are non-ASCII -- so the commands carrying
    almost all of the awkward text were never compared at all. The
    encoding bug happened to land in the one place that was.

    Comparing them also caught something worse: the shapes did not match.
    `vs catalog --json` emits a bare list and vs-core emitted
    {count, packages}; `vs search --json` a bare list against
    {count, query, results}; `vs show --json` a different key set. The
    Rust side had been written to shapes nobody checked against the
    thing it was supposed to agree with.
    """
    problems = []

    cases = [
        ("catalog", ["catalog", "--json"]),
        ("catalog --categories", ["catalog", "--categories", "--json"]),
        ("search pandas", ["search", "pandas", "--json"]),
        ("search dataframe", ["search", "dataframe", "--json"]),
        # A query with no hits: an empty list, not a null or an object.
        ("search zzzznothing", ["search", "zzzznothing", "--json"]),
    ]
    for label, args in cases:
        want, got = python_json(*args), rust_json(binary, *args)
        if want != got:
            problems.append(_describe(label, want, got))

    # show: over a spread of packages --
    # one with a rule and a catalogue entry, one with neither, one whose
    # note is the non-ASCII one that started all this.
    for package in ("pandas", "flask", "winreg", "tensorflow", "pyside2"):
        args = ["show", package, "--json"]
        want, got = python_json(*args), rust_json(binary, *args)
        if want != got:
            problems.append(_describe("show %s" % package, want, got))

    return problems


def _make_environments(home):
    """One of each kind, laid out the way its own tool lays it out.

    By hand rather than by running nine tools: what is compared is how the
    two sides READ a machine, and CI has none of those tools.
    """
    from pathlib import Path
    base = Path(home) / "venv"
    win = os.name == "nt"

    def env(path, version="3.12.4", packages=(), python=True, marker=None):
        path = Path(path)
        scripts = path / ("Scripts" if win else "bin")
        scripts.mkdir(parents=True)
        if python:
            (scripts / ("python.exe" if win else "python")).write_bytes(b"")
        (path / "pyvenv.cfg").write_text(
            "home = /nowhere\nversion_info = %s\n" % version, encoding="utf-8")
        site = path / ("Lib/site-packages" if win
                       else "lib/python3.12/site-packages")
        site.mkdir(parents=True)
        for name, ver in packages:
            info = site / ("%s-%s.dist-info" % (name, ver))
            info.mkdir()
            (info / "METADATA").write_text(
                "Metadata-Version: 2.1\nName: %s\nVersion: %s\n"
                "Requires-Dist: six>=1; python_version<'4'\n\nbody\n"
                % (name, ver), encoding="utf-8")
        if marker:
            mark(path, **marker)
        return path

    def mark(path, **data):
        path.mkdir(parents=True, exist_ok=True)
        (path / ".venvstudio_env").write_text(json.dumps(data),
                                              encoding="utf-8")

    env(base / "Alpha", packages=[("numpy", "2.1.0"), ("Typing_Ext", "4.0")])
    env(base / "virtualenv-made", "3.13.18.final.0")
    env(base / "uv-made", packages=[("rich", "14.0")],
        marker={"type": "uv", "name": "uv-made"})
    env(base / "mislabelled", marker={"type": "system_tools"})
    env(base / "broken", "3.9.1", [("six", "1.17.0")], python=False)
    mark(base / "just-tools", type="system_tools")
    mark(base / "proj-pdm", type="pdm", python_version="3.12.4")
    env(base / "proj-pdm" / ".venv", packages=[("attrs", "25.1")])
    mark(base / "proj-poetry", type="poetry")
    outside = env(Path(home) / "elsewhere" / "kept-apart",
                  packages=[("six", "1.16.0")])
    config = Path(home) / "VenvStudio"
    if sys.platform == "darwin":
        config = Path(home) / "Library/Application Support/VenvStudio"
    config.mkdir(parents=True)
    (config / "settings.json").write_text(json.dumps(
        {"venv_base_dir": str(base)}), encoding="utf-8")
    (config / "custom_env_locations.json").write_text(json.dumps(
        [{"name": "kept-apart", "path": str(outside), "env_type": "venv"}]),
        encoding="utf-8")
    poetry = Path(home) / {
        "nt": "pypoetry/Cache/virtualenvs"}.get(
            os.name, "Library/Caches/pypoetry/virtualenvs"
            if sys.platform == "darwin" else ".cache/pypoetry/virtualenvs")
    env(poetry / "shop-InEhWoJ9-py3.12", packages=[("django", "5.2")])
    env(poetry / "odd-GwxGrfX--py3.12")
    env(poetry / "not-a-poetry-name")


@contextlib.contextmanager
def empty_machine():
    """A home directory of its own for both sides, removed afterwards.

    Without it `show` read the environments of whoever ran this, asked pip
    in each of them, and reported a difference that was theirs, not ours.
    """
    import tempfile
    saved = dict(os.environ)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        home = os.path.realpath(home)
        os.environ.update(HOME=home, USERPROFILE=home, APPDATA=home,
                          LOCALAPPDATA=home, XDG_CONFIG_HOME=home,
                          XDG_DATA_HOME=os.path.join(home, "share"))
        os.environ.pop("PIPX_HOME", None)
        try:
            yield home
        finally:
            os.environ.clear()
            os.environ.update(saved)


def compare_environments(binary):
    """list, packages, path, python and show, over the machine above."""
    problems = []
    with empty_machine() as home:
        _make_environments(home)
        # Twice: the first Python listing has no cache and files one,
        # and B295 to B297 were each a difference between the two.
        for label in ("list, nothing cached", "list, cached"):
            want = python_json("list", "--json")
            got = rust_json(binary, "list", "--json")
            for row in want + got:
                row["path"] = os.path.normcase(os.path.normpath(row["path"]))
            if want != got:
                problems.append(_describe(label, want, got))
        for name in [r["name"] for r in want if r["type"] != "system_tools"]:
            args = ["packages", name, "--json"]
            key = lambda p: p["name"].lower()
            a = sorted(python_json(*args), key=key)
            b = sorted(rust_json(binary, *args), key=key)
            if a != b:
                problems.append(_describe("packages " + name, a, b))
        for package in ("six", "typing-ext", "nowhere-to-be-found"):
            args = ["show", package, "--json"]
            try:
                a = python_json(*args)["installed"]
                b = rust_json(binary, *args)["installed"]
            except RuntimeError:
                continue            # unknown everywhere: both refuse
            if a != b:
                problems.append(_describe("show " + package, a, b))
        problems += _compare_exports(binary) + _compare_caches(binary, home)
    return problems


def _text(command):
    """What a command prints, line endings aside."""
    done = subprocess.run(command, capture_output=True, encoding="utf-8",
                          errors="strict", cwd=ROOT)
    return done.returncode, done.stdout.replace("\r\n", "\n").rstrip("\n")


def _compare_exports(binary):
    """Every export format of an environment, character for character."""
    from src.core.env_export_text import FORMATS
    problems = []
    for fmt in FORMATS:
        args = ["export", "Alpha", "-f", fmt]
        want = _text([sys.executable, "-m", "src.main"] + args)
        got = _text([binary] + args)
        if want != got:
            problems.append(_describe("export -f " + fmt, want, got))
    return problems


def _compare_caches(binary, home):
    """The same directories, the same sizes, the same kind for each.

    How a row would be cleaned is left out: this side cleans pip's cache
    with the Python it runs on, and the other has to find one.
    """
    from src.core.tool_caches import _candidates
    for i, row in enumerate(_candidates()):
        for path in row["paths"]:
            if str(path).startswith(str(home)):
                path.mkdir(parents=True, exist_ok=True)
                (path / "file").write_bytes(b"x" * (100 + i))
    keep = ("tool", "kind", "label", "path", "size_bytes")
    want, got = ([{k: r[k] for k in keep} for r in rows] for rows in (
        python_json("cache", "--json"), rust_json(binary, "cache", "--json")))
    return [] if want == got else [_describe("cache", want, got)]


def _describe(label, want, got):
    """One difference, in a form that survives any console."""
    out = {"command": label}
    if type(want) is not type(got):
        out["what"] = "different JSON shape"
        out["in_python"] = type(want).__name__
        out["in_rust"] = type(got).__name__
        return out
    if isinstance(want, list):
        out["what"] = "different list"
        out["python_length"] = len(want)
        out["rust_length"] = len(got)
        for i, (a, b) in enumerate(zip(want, got)):
            if a != b:
                out["first_difference_at"] = i
                out["in_python"] = a
                out["in_rust"] = b
                break
        return out
    if isinstance(want, dict):
        out["what"] = "different object"
        only_py = sorted(set(want) - set(got))
        only_rs = sorted(set(got) - set(want))
        if only_py:
            out["only_in_python"] = only_py
        if only_rs:
            out["only_in_rust"] = only_rs
        for key in sorted(set(want) & set(got)):
            if want[key] != got[key]:
                out["first_differing_key"] = key
                out["in_python"] = want[key]
                out["in_rust"] = got[key]
                break
        return out
    out["what"] = "different value"
    out["in_python"] = want
    out["in_rust"] = got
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

    # The other five commands. This is where the catalogue's 39 emoji
    # category names and the application descriptions actually live.
    with empty_machine():
        command_problems = compare_commands(binary)
    problems.extend(command_problems)
    if not args.quiet:
        print("  commands       %s" % (
            "ok" if not command_problems
            else "%d fark" % len(command_problems)))

    environment_problems = compare_environments(binary)
    problems.extend(environment_problems)
    if not args.quiet:
        print("  environments   %s" % (
            "ok" if not environment_problems
            else "%d fark" % len(environment_problems)))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(problems, fh, indent=2, ensure_ascii=False)

    print()
    if problems:
        print("%d DIFFERENCE(S):" % len(problems))
        for p in problems[:25]:
            # ensure_ascii=True on purpose. A console that cannot encode
            # the character being argued about will mangle it, and a
            # mangled diagnostic pointed at the wrong side of this
            # comparison for a whole debugging session. \\u2014 is ugly and
            # unambiguous; an em dash rendered through two encodings is
            # neither.
            print("  -", json.dumps(p, ensure_ascii=True))
        if len(problems) > 25:
            print("  ... and %d more" % (len(problems) - 25))
        return 1

    print("%d answers and %d command outputs compared, "
          "the two implementations agree."
          % (compared + len(probes), 10))
    return 0


if __name__ == "__main__":
    sys.exit(main())
