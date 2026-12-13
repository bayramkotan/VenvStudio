# VenvStudio core, in Rust

Step one. Everything here can be answered from the data tables alone: the
conflict check, the package catalogue and the launcher's application
table. It discovers no environments, runs no pip and touches no network.

```
cd core-rs
cargo build
./target/debug/vs-core check pyside2 --python 3.12     # exits 3
./target/debug/vs-core apps --env-type venv
./target/debug/vs-core search dataframe
./target/debug/vs-core data
```

## Why this exists

VenvStudio manages Pythons but needs a Python to run, so it cannot be the
first thing installed on a clean machine. This binary can. Measured on
one Linux x86-64 box, release build:

| | Python CLI | this |
|---|---|---|
| `--help` | 36 ms | 1.4 ms |
| size | needs an interpreter + 5.2 MB of translations | 876 KB |
| needs | Python 3.10+ | libc |

It is **not** faster at the real work. Everything slow in VenvStudio is a
pip subprocess and the network, and no amount of Rust makes `pip install
torch` finish sooner. Anyone expecting that should be told so rather than
left to find out.

It is also not a static binary yet: it links against glibc, which every
Linux has. A genuinely static one is `--target
x86_64-unknown-linux-musl`, and that is a decision for the day it ships.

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

`show`'s `rule` is the stored record passed straight through, so it
carries the six or eight keys that rule actually has — only some rules
have an `alternative` or a `latest_python`, and rebuilding the object from
typed fields gave every rule the same eight.

`show`'s `installed` is **null** here, where the Python side lists the
environments holding the package. Null means not known; `[]` would claim
it is installed nowhere, which this binary has not checked and cannot.
The harness skips that one key and asserts it is the only key skipped.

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

Creating environments, installing, listing what is installed, reading
interpreters off disk — all of that is environment discovery and it is
the next piece of work. Until then the Python `vs` command does it, and
this binary answers the questions that need no environment.

`show` therefore reports the catalogue entry, the rule and which launcher
application installs the package, but not which of your environments it
is installed in: that needs discovery. The Python `vs show` does include
it. Different answers from the same command name would be worse than a
missing line, so the line is missing and says so.

## Layout

```
src/data.rs       the three JSON files, deserialised, in file order
src/conflict.rs   check_static, ported; the one piece that had to be exact
src/main.rs       the CLI
tests/behaviour.rs  22 tests, against the real tables
```

`src/lib.rs` exists so the tests and the harness call the same code the
binary does, rather than a copy of it.
