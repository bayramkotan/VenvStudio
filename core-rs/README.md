# vs-core

VenvStudio's command line as one binary that needs no Python. It lists,
inspects, creates, clones, renames, exports and deletes environments, installs into them behind the
same conflict check the application uses, and answers from the same package
catalogue.

```
cargo install venvstudio-core        # installs `vs-core`

vs-core list                         # venv, uv, poetry, hatch, PDM, pixi, conda, pipx
vs-core create ml -t uv -p 3.13      # uv fetches a Python if there is none
vs-core install ml pandas
vs-core run ml python -c "import pandas"
vs-core clone ml ml-copy              # on the same Python; rename and --full too
vs-core export ml -f dockerfile -o .  # requirements, compose, pyproject, conda, json
vs-core cache --clean                 # frees caches, never what you installed
vs-core doctor
vs-core check pyside2 --python 3.12  # exits 3: refused
```

Binaries for Linux (static), Windows and macOS are attached to every
[release](https://github.com/bayramkotan/VenvStudio/releases). The full
application is `pip install venvstudio`; both are at
[venvstudio.com](https://venvstudio.com).

## Why this exists

VenvStudio manages Pythons but needs a Python to run, so it cannot be the
first thing installed on a clean machine. This binary can. Measured on
one Linux x86-64 box, release build:

| | Python CLI | this |
|---|---|---|
| `--help` | 36 ms | 1.4 ms |
| size | needs an interpreter + 5.2 MB of translations | 1.1 MB |
| needs | Python 3.10+ | nothing |

It is **not** faster at the real work. Everything slow in VenvStudio is a
pip subprocess and the network, and no amount of Rust makes `pip install
torch` finish sooner. Anyone expecting that should be told so rather than
left to find out.

The released Linux binary is static (`x86_64-unknown-linux-musl`), so it
runs whatever glibc the distribution has.

## One source of data, and one source of truth

The three JSON files under `src/utils/` are compiled in with
`include_str!`. Python reads them at run time, Rust at build time — the
same bytes, one file each. What must never happen is the data being
written out a second time in Rust. That mistake has a history here:
B235 was one conflict rule written twice so the edited copy never took
effect, B273 a translated word used as an identifier, B274 a version gate
that disagreed with itself, and v1.6.132 six export formats written once
in the window and once in the CLI.

Reading the same file stops the *data* drifting. It does nothing about
the *logic*, and the logic in `conflict.rs` is the layer every install
and every removal goes through. So:

```
python3 tools/check_rust_parity.py
```

runs both implementations over all 218 rules across 10 Python versions and
8 environment types — 17,465 answers — and compares name, note, reasons,
severity, category and alternative on each, **and** compares the output of
`catalog`, `catalog --categories`, `search` and `show` directly. CI runs
it on Linux and Windows. The harness is checked by breaking Rust on
purpose and confirming it fails; it catches, for instance, `latest_python`
being made to block, which is the B263 regression.

For a while it compared only `check`, which is one command out of six, and
the only non-ASCII text that command touches is a single rule's note. All
39 catalogue category names are emoji. That gap is how five of the six
commands came to disagree without anyone noticing — see the contract
below.

## The --json contract

`--json` is read by scripts, so the shape is the Python CLI's shape, not a
nicer one. Getting this wrong is not cosmetic: the same command name
returning a bare list from `vs` and an object from `vs-core` is exactly
the drift this crate exists to avoid, and it happened.

| command | shape |
|---|---|
| `catalog` | `[{category, name, description}]` |
| `catalog --categories` | `{category name: count}` |
| `search Q` | `[{category, name, description}]` |
| `show PKG` | `{name, catalog, rule, installed}` |
| `list` | `[{name, type, python, packages, path, broken}]` |

`show`'s `rule` is the stored record passed straight through, so it
carries the six or eight keys that rule actually has — only some rules
have an `alternative` or a `latest_python`, and rebuilding the object from
typed fields gave every rule the same eight.

`info`, `packages`, `outdated`, `pythons` and `tools` have `--json` too, in
the shapes `vs` uses.

The harness also builds a machine with one environment of each kind,
including a broken one, a mislabelled one and one kept outside the folder,
and compares what the two sides find there.

## Encoding

Everything this binary writes is UTF-8, on every platform. Anything
reading it must say so: `subprocess.run(..., text=True)` decodes with the
platform's locale, which on a Windows runner is cp1252, and that one
detail turned the Windows job red over a single em dash while Linux
stayed green.

The log then read backwards for an entire debugging session, which is
worth knowing about: Python's stdout was cp1252 too, so the *correct* em
dash went out as the single byte `0x97` and the UTF-8 log viewer rendered
it as `�`, while the three-character mojibake went out as `E2 80 94` and
rendered as a perfect `—`. The broken side looked fine and the working
side looked broken. The harness now prints differences `\u`-escaped for
that reason.

## Exit codes

The same four the Python CLI documents, because a script has to tell them
apart:

```
0  done
1  failed
2  bad arguments
3  refused by the conflict check
```

## What is not here

Poetry, PDM, hatch, pixi, conda and pipx environments are listed, inspected,
checked and run here, but not changed: each keeps a manifest or a record of
its own, and editing the environment behind its back leaves that wrong. Use
`vs` for those. The launcher, projects and Learn are in `vs` only.

Listing writes nothing. After a change, the entry the window keeps for that
environment is marked old, so the two never show different counts.

## Building from the repository

```
cd core-rs
cargo build
python3 ../tools/check_rust_parity.py
```

The data tables are `../src/utils/*.json`. A published crate cannot reach
them, so `tools/package_crate.py` stages one that has them inside, with
VenvStudio's own version number; `core-rs/Cargo.toml` itself says 0.1.0 and
is never published.

## Layout

```
src/data.rs       the three JSON files, deserialised, in file order
src/conflict.rs   check_static, ported; the one piece that had to be exact
src/env.rs        which environments exist and what is in them
src/machine.rs    interpreters and tools on this computer
src/commands.rs   the commands that need an environment
src/main.rs       the command line, and the commands that need only data
tests/behaviour.rs  against the real tables
```
