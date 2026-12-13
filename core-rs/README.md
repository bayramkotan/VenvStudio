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

runs both implementations over all 218 rules across 7 Python versions and
8 environment types — 12,233 answers — and compares name, note, reasons,
severity, category and alternative on each. CI runs it on Linux and
Windows. The harness is checked by breaking Rust on purpose and
confirming it fails; it catches, for instance, `latest_python` being made
to block, which is the B263 regression.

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
