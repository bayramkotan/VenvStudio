#!/usr/bin/env python3
"""Generate PROJECT_MAP.md - an index of every class and function in src/.

Why this exists
---------------
Finding "which file holds this function" used to mean a round of grep for
every question, and a hand-written table in the handoff went stale fast: it
listed _update_quick_sidebar as the sidebar refresh long after that function
had become dead code. This script reads the actual source with ast, so the
map cannot drift from reality - regenerate it and it is correct again.

It also flags likely dead code: definitions whose name never appears anywhere
else in src/. That is a heuristic, not proof - a name reached only through
getattr(), a Qt signal connection built from a string, or an entry point
declared in pyproject.toml will look unused here. Treat a flag as "worth
checking", never as "safe to delete".

Usage
-----
    python tools/gen_project_map.py            # writes PROJECT_MAP.md
    python tools/gen_project_map.py --check    # exit 1 if the file is stale
"""
from __future__ import annotations

import argparse
import ast
import json
import os

import re
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
OUT_FILE = REPO_ROOT / "PROJECT_MAP.md"

# Dunder methods and Qt overrides are noise in an index like this: every
# widget has them and nobody greps for "__init__".
SKIP_NAMES = {
    "__init__", "__repr__", "__str__", "__enter__", "__exit__",
    "__eq__", "__hash__", "__len__", "__iter__", "__next__",
}


def iter_source_files():
    for path in sorted(SRC_DIR.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        yield path


def iter_data_files():
    """The JSON the program reads at runtime.

    B275. The map walked *.py only, so when the conflict rules, the
    package catalogue and the launcher's application table stopped being
    Python literals the map stopped mentioning them at all -- a map of
    the code that leaves out where the data lives is the kind of lie
    PROJECT_MAP exists to prevent.
    """
    for path in sorted(SRC_DIR.rglob("*.json")):
        if "__pycache__" in path.parts:
            continue
        yield path


def iter_rust_files():
    """The Rust core's own sources.

    B276. The map walks src/*.py, so a whole crate sitting beside it in
    core-rs/ was absent from the map of the codebase. Not parsed the way
    the Python files are -- that would mean an AST for a second language
    in here -- but listed, because a map that omits a crate is the kind
    of lie PROJECT_MAP exists to prevent.
    """
    crate = REPO_ROOT / "core-rs"
    if not crate.is_dir():
        return
    for path in sorted(crate.rglob("*.rs")):
        if "target" in path.parts:
            continue
        yield path


def rust_summary(path: Path):
    """The first line of a Rust file's //! module comment."""
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith("//!"):
                text = line[3:].strip()
                if text:
                    return text
            elif line and not line.startswith("//"):
                break
    except OSError:
        pass
    return "-"


def data_file_summary(path: Path):
    """(records, what it is) for one data file.

    Read from the file's own "_about" block rather than written out here,
    so the description cannot contradict the file it describes.
    """
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "", "unreadable"
    if not isinstance(payload, dict):
        return "", "-"
    about = payload.get("_about")
    note = ""
    if isinstance(about, list) and about:
        note = str(about[0])
    elif isinstance(about, str):
        note = about
    keys = [k for k in payload if not k.startswith("_")]
    # A file shaped {name: [...]} -- launcher_links.json -- has one key per
    # record, and enumerating those fills the column with noise. Only a
    # file whose top level is a handful of named tables gets counted out.
    if len(keys) > 6:
        return "%d entries" % len(keys), note or "-"
    counts = ["%d %s" % (len(payload[k]), k)
              for k in keys if isinstance(payload[k], (dict, list))]
    return ", ".join(counts), note or "-"


def collect_definitions(path: Path):
    """Return (classes, functions) for one file.

    classes:   [(name, lineno, [(method, lineno, doc), ...]), ...]
    functions: [(name, lineno, doc), ...]   - module level only
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError as exc:
        print(f"  ! skipped {path.name}: {exc}", file=sys.stderr)
        return [], []

    classes, functions = [], []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            methods = []
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if sub.name in SKIP_NAMES:
                        continue
                    methods.append((sub.name, sub.lineno, first_doc_line(sub)))
            classes.append((node.name, node.lineno, methods))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name in SKIP_NAMES:
                continue
            functions.append((node.name, node.lineno, first_doc_line(node)))
    return classes, functions


def first_doc_line(node) -> str:
    doc = ast.get_docstring(node) or ""
    line = doc.strip().split("\n", 1)[0].strip()
    return line[:100]


def iter_reference_files():
    """Every file that could reference a definition in src/.

    Wider than iter_source_files on purpose: main.py, tools/ and tests/ call
    into src/ too, and counting only src/ would report those entry points as
    dead code.
    """
    seen = set()
    for path in iter_source_files():
        seen.add(path)
        yield path
    for extra in ("main.py", "setup.py", "pyproject.toml"):
        p = REPO_ROOT / extra
        if p.is_file() and p not in seen:
            yield p
    for folder in ("tools", "tests", "scripts"):
        d = REPO_ROOT / folder
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*.py")):
            if "__pycache__" not in p.parts and p not in seen:
                yield p


def build_reference_index():
    """Count how often each identifier is used, per file.

    A plain text scan on purpose: it catches self.foo(), names used inside
    Qt signal strings, and connect(self.foo) alike, which an ast-only pass
    would miss and would then report as dead code.

    Counts rather than a set of files, because most methods here live in
    mixins and are called from the very file that defines them. Ignoring
    same-file usage flagged working code (_ask_pipx_python, _readd_empty_
    pipx_row) as dead; counting lets us subtract the one occurrence that is
    the definition itself and keep the rest.
    """
    refs = defaultdict(lambda: defaultdict(int))
    word = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    for path in iter_reference_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(REPO_ROOT).as_posix()
        for name in word.findall(text):
            refs[name][rel] += 1
    return refs


def is_referenced(refs, name, own_file) -> bool:
    """True if `name` is used anywhere beyond its own definition line."""
    per_file = refs.get(name)
    if not per_file:
        return False
    for rel, count in per_file.items():
        if rel != own_file and count > 0:
            return True          # used by another file
        if rel == own_file and count > 1:
            return True          # used again in its own file
    return False


def module_summary(path: Path) -> str:
    """First line of the module docstring, or empty."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return ""
    doc = ast.get_docstring(tree) or ""
    for line in doc.strip().split("\n"):
        line = line.strip()
        if line:
            return line[:120]
    return ""


def render() -> str:
    refs = build_reference_index()
    out = []
    add = out.append

    add("# VenvStudio Project Map")
    add("")
    add("Generated by `tools/gen_project_map.py` - do not edit by hand.")
    add("Regenerate after moving or renaming things:")
    add("")
    add("```")
    add("python tools/gen_project_map.py")
    add("```")
    add("")
    add("Line numbers drift as files change; treat them as a starting point, "
        "not an address.")
    add("")

    files = list(iter_source_files())
    total_classes = total_funcs = 0
    unused = []

    # ---- overview table -------------------------------------------------
    add("## Files")
    add("")
    add("| File | Lines | What it holds |")
    add("|---|---|---|")
    for path in files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        line_count = path.read_text(encoding="utf-8", errors="replace").count("\n") + 1
        summary = module_summary(path) or "-"
        add(f"| `{rel}` | {line_count} | {summary} |")
    add("")

    # ---- the data the program reads -------------------------------------
    data = list(iter_data_files())
    if data:
        add("## Data")
        add("")
        add("Read at runtime, not compiled in. Hand-edited; "
            "`tools/audit_conflict_rules.py` checks them.")
        add("")
        add("| File | Holds | What it is |")
        add("|---|---|---|")
        for path in data:
            rel = path.relative_to(REPO_ROOT).as_posix()
            counts, note = data_file_summary(path)
            add(f"| `{rel}` | {counts or '-'} | {note} |")
        add("")

    # ---- the Rust core ---------------------------------------------------
    rust = list(iter_rust_files())
    if rust:
        add("## Rust core")
        add("")
        add("`core-rs/` -- the conflict check and the catalogue as a binary "
            "that needs no Python. Reads the same data files as the Python "
            "side; `tools/check_rust_parity.py` checks the two agree.")
        add("")
        add("| File | Lines | What it holds |")
        add("|---|---|---|")
        for path in rust:
            rel = path.relative_to(REPO_ROOT).as_posix()
            line_count = path.read_text(
                encoding="utf-8", errors="replace").count("\n") + 1
            add(f"| `{rel}` | {line_count} | {rust_summary(path)} |")
        add("")

    # ---- per-file detail ------------------------------------------------
    add("## Definitions")
    add("")
    for path in files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        classes, functions = collect_definitions(path)
        if not classes and not functions:
            continue
        add(f"### `{rel}`")
        add("")
        for name, lineno, methods in classes:
            total_classes += 1
            add(f"**class {name}** (line {lineno})")
            add("")
            if methods:
                add("| Method | Line | Doc |")
                add("|---|---|---|")
                for mname, mline, mdoc in methods:
                    total_funcs += 1
                    used = is_referenced(refs, mname, rel)
                    flag = "" if used else " ⚠"
                    if not used:
                        unused.append((rel, f"{name}.{mname}", mline))
                    add(f"| `{mname}`{flag} | {mline} | {mdoc or '-'} |")
                add("")
        if functions:
            add("**module-level functions**")
            add("")
            add("| Function | Line | Doc |")
            add("|---|---|---|")
            for fname, fline, fdoc in functions:
                total_funcs += 1
                used = is_referenced(refs, fname, rel)
                flag = "" if used else " ⚠"
                if not used:
                    unused.append((rel, fname, fline))
                add(f"| `{fname}`{flag} | {fline} | {fdoc or '-'} |")
            add("")

    # ---- possibly-dead list ---------------------------------------------
    add("## Referenced nowhere else (⚠)")
    add("")
    add("Names used nowhere beyond their own definition, across `src/`, "
        "`main.py`, `tools/` and `tests/`. Some are genuinely unused - this "
        "is how `_update_quick_sidebar` turned out to be dead code. Others "
        "are reached through Qt signal strings, `getattr`, or an entry point "
        "outside these folders. **Check before deleting.**")
    add("")
    if unused:
        add("| File | Name | Line |")
        add("|---|---|---|")
        for rel, name, line in unused:
            add(f"| `{rel}` | `{name}` | {line} |")
    else:
        add("None.")
    add("")

    add("---")
    add("")
    add(f"{len(files)} files, {total_classes} classes, {total_funcs} "
        f"functions/methods, {len(unused)} flagged.")
    add("")
    return "\n".join(out)


# ── README code-structure section (B6) ─────────────────────────────────────
#
# Bayram, 2026-08-27: "README'ye kod yapisi (code structure) bolumu".
#
# Generated rather than written, for the reason the third product pillar
# gives: a hand-written map starts lying at the first change, and this one
# would be read by people deciding whether to contribute. The numbers come
# from the same ast pass that builds PROJECT_MAP.md, so the two cannot
# disagree. The README keeps a pair of markers and everything between them
# is replaced.

README_FILE = REPO_ROOT / "README.md"
README_BEGIN = "<!-- CODE-STRUCTURE:BEGIN -->"
README_END = "<!-- CODE-STRUCTURE:END -->"

# One line per package, written once because it describes intent, which no
# amount of ast can read. The FILES under each are counted and listed from
# the source tree.
PACKAGE_BLURB = {
    "src": "application entry point and package root",
    "src/core": "everything that works without a window: environments, "
                "pip/uv/poetry/pdm/hatch/pixi/conda drivers, the conflict "
                "resolver, the Python downloader, config",
    "src/gui": "the interface: pages, dialogs, the launcher, settings "
               "mixins, themes",
    "src/utils": "constants, the i18n tables, platform helpers, logging",
    "src/utils/i18n_data": "one dictionary per language",
}


def readme_section() -> str:
    """The code-structure block, as Markdown."""
    by_dir = defaultdict(list)
    for path in iter_source_files():
        rel = path.relative_to(REPO_ROOT)
        by_dir[str(rel.parent).replace(os.sep, "/")].append(rel)

    total_files = sum(len(v) for v in by_dir.values())
    total_lines = 0
    biggest = []
    for path in iter_source_files():
        try:
            n = len(path.read_text(encoding="utf-8",
                                   errors="replace").splitlines())
        except OSError:
            continue
        total_lines += n
        biggest.append((n, str(path.relative_to(REPO_ROOT)).replace(os.sep, "/")))
    biggest.sort(reverse=True)

    out = [README_BEGIN, ""]
    out.append("%d Python files under `src/`, %s lines in all."
               % (total_files, "{:,}".format(total_lines)))
    out.append("")
    out.append("| Package | Files | What is in it |")
    out.append("|---|---|---|")
    for name in sorted(by_dir):
        if not name.startswith("src"):
            continue
        out.append("| `%s/` | %d | %s |"
                   % (name, len(by_dir[name]),
                      PACKAGE_BLURB.get(name, "")))
    out.append("")
    out.append("The ten longest modules, which is also the queue for "
               "splitting them up:")
    out.append("")
    for n, name in biggest[:10]:
        out.append("- `%s` — %s lines" % (name, "{:,}".format(n)))
    out.append("")
    out.append("Every class and function, with the file and line it is "
               "defined on, is in "
               "[PROJECT_MAP.md](PROJECT_MAP.md) — generated by "
               "`tools/gen_project_map.py`, so it cannot drift from the "
               "source. This section is generated by the same script.")
    out.append("")
    out.append(README_END)
    return "\n".join(out)


def write_readme_section(check: bool = False) -> int:
    if not README_FILE.exists():
        print("README.md not found", file=sys.stderr)
        return 2
    text = README_FILE.read_text(encoding="utf-8")
    if README_BEGIN not in text or README_END not in text:
        print("README.md has no %s / %s markers -- add them where the "
              "section should go" % (README_BEGIN, README_END),
              file=sys.stderr)
        return 2
    head, rest = text.split(README_BEGIN, 1)
    _old, tail = rest.split(README_END, 1)
    new = head + readme_section() + tail
    if check:
        if new != text:
            print("README.md code-structure section is out of date - run "
                  "tools/gen_project_map.py --readme", file=sys.stderr)
            return 1
        print("README.md code-structure section is up to date.")
        return 0
    README_FILE.write_text(new, encoding="utf-8")
    print("Updated the code-structure section in README.md")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if PROJECT_MAP.md is out of date")
    parser.add_argument("--readme", action="store_true",
                        help="also refresh the code-structure section in "
                             "README.md (B6)")
    args = parser.parse_args()

    if args.readme:
        rc = write_readme_section(check=args.check)
        if rc:
            return rc

    if not SRC_DIR.is_dir():
        print(f"src/ not found at {SRC_DIR}", file=sys.stderr)
        return 2

    content = render()

    if args.check:
        current = OUT_FILE.read_text(encoding="utf-8") if OUT_FILE.exists() else ""
        if current != content:
            print("PROJECT_MAP.md is out of date - run "
                  "tools/gen_project_map.py", file=sys.stderr)
            return 1
        print("PROJECT_MAP.md is up to date.")
        return 0

    OUT_FILE.write_text(content, encoding="utf-8")
    print(f"Wrote {OUT_FILE.relative_to(REPO_ROOT)} "
          f"({content.count(chr(10)) + 1} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
