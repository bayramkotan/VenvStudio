"""B277 -- what the red Windows job actually exposed.

The job failed on one character: winreg's em dash. The cause was one line
in the harness, `subprocess.run(..., text=True)`, which decodes the
child's output with the platform's locale encoding while vs-core writes
UTF-8. Linux decoded it correctly and Windows did not.

Three things came out of looking at it properly, and all four are pinned
here:

1. The harness decodes UTF-8 explicitly, and prints differences escaped.
   The log had pointed at the wrong side for an entire debugging session:
   Python's stdout was cp1252 too, so the CORRECT em dash went out as the
   single byte 0x97 and the UTF-8 log viewer showed a replacement
   character, while the three-character mojibake went out as E2 80 94 and
   showed as a perfect em dash.
2. The harness compared `check` and nothing else -- one command of six.
   All 39 catalogue categories are emoji and 21 application descriptions
   are non-ASCII, and none of it was ever compared.
3. Those five commands did not agree at all. `vs catalog --json` emits a
   bare list against vs-core's {count, packages}; `search` a bare list
   against {count, query, results}; `show` a different key set, and its
   `rule` is a pass-through of the stored record rather than a fixed set
   of keys.
4. Both implementations spewed when piped to head.
"""

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
_CORE = _ROOT / "core-rs"
_HARNESS = _ROOT / "tools" / "check_rust_parity.py"

sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "tools"))

#: The one rule in the table whose note is not pure ASCII. It is the
#: reason the Windows job went red, and the reason this file exists.
WINREG_NOTE = "winreg is a Windows built-in module — not installable via pip."


def _read(path):
    return path.read_text(encoding="utf-8")


def _binary():
    """A built vs-core that is NOT older than the sources it came from.

    B277. A stale binary is worse than none. This delivery changed the
    Rust side, and on a machine with no cargo the binary left over from
    the previous one is still sitting in target/ -- so the tests ran
    happily against last week's build and reported fifteen failures that
    were really one missing rebuild. Skipping is the honest answer; a red
    suite that means "you have not rebuilt" teaches people to ignore red
    suites.
    """
    newest_source = max(
        (p.stat().st_mtime for p in _CORE.rglob("*.rs")
         if "target" not in p.parts),
        default=0)
    for profile in ("debug", "release"):
        for name in ("vs-core", "vs-core.exe"):
            candidate = _CORE / "target" / profile / name
            if candidate.exists() and candidate.stat().st_mtime >= newest_source:
                return str(candidate)
    return ""


def _stale_binary():
    """A binary exists but predates the sources."""
    if _binary():
        return False
    return any((_CORE / "target" / p / n).exists()
               for p in ("debug", "release")
               for n in ("vs-core", "vs-core.exe"))


needs_binary = pytest.mark.skipif(
    not _binary(),
    reason=("vs-core is older than core-rs/src -- rebuild it: "
            "cd core-rs && cargo build")
    if _stale_binary() else
    "vs-core is not built (cd core-rs && cargo build)")


# ── the data still carries the character that started this ─────────────────

class TestTheAwkwardText:

    def test_winregs_note_is_still_the_non_ascii_one(self):
        """If this note ever becomes plain ASCII, the parity grid stops
        exercising non-ASCII at all and the encoding bug comes back
        invisible. The command comparison below is what keeps that from
        mattering, and this test is what says so out loud."""
        from src.utils.data_files import load_conflict_rules
        rules, _ = load_conflict_rules()
        assert rules["winreg"]["note"] == WINREG_NOTE
        assert any(ord(c) > 127 for c in rules["winreg"]["note"])

    def test_the_catalogue_is_full_of_non_ascii(self):
        """39 emoji category names, and until B277 not one of them was
        ever compared between the two implementations."""
        from src.utils.data_files import load_package_catalog
        cats = load_package_catalog()
        emoji = [c for c in cats if any(ord(ch) > 127 for ch in c)]
        assert len(emoji) == len(cats) == 39


# ── the harness decodes and prints honestly ────────────────────────────────

class TestTheHarnessEncoding:

    def test_it_never_relies_on_the_platform_locale(self):
        """text=True is the bug. Every subprocess call in the harness has
        to name its encoding."""
        tree = ast.parse(_read(_HARNESS))
        calls = 0
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = ast.unparse(node.func)
            if not name.endswith("subprocess.run") and name != "run":
                continue
            calls += 1
            kwargs = {k.arg for k in node.keywords}
            assert "encoding" in kwargs, (
                "a subprocess call without an explicit encoding at line %d"
                % node.lineno)
            assert "text" not in kwargs, (
                "text=True at line %d decodes with the locale encoding"
                % node.lineno)
        assert calls >= 2, calls

    def test_it_prints_differences_escaped(self):
        """A console that cannot encode the character being argued about
        mangles the diagnostic, and a mangled diagnostic pointed at the
        innocent side for a whole session."""
        source = _read(_HARNESS)
        printed = [l for l in source.splitlines()
                   if "json.dumps" in l and "print" in l]
        assert printed, "nothing prints a difference any more"
        for line in printed:
            assert "ensure_ascii=True" in line, line

    def test_the_mojibake_is_what_a_locale_decode_produces(self):
        """The mechanism, pinned so the comment above cannot rot: a UTF-8
        em dash read as cp1252 is three characters, and that is what the
        Windows job was really comparing against."""
        utf8 = WINREG_NOTE.encode("utf-8")
        assert utf8.decode("utf-8") == WINREG_NOTE
        assert utf8.decode("cp1252") != WINREG_NOTE
        assert "â€”" in utf8.decode("cp1252")

    def test_why_the_log_read_backwards(self):
        """Correct text written to a cp1252 console and read back as UTF-8
        looks broken; broken text looks correct. Both directions, so the
        next person to read such a log knows not to trust it."""
        dash = "—"
        broken = dash.encode("utf-8").decode("cp1252")
        as_logged = lambda s: s.encode("cp1252", "replace").decode("utf-8",
                                                                   "replace")
        assert as_logged(dash) == "�"        # correct -> looks broken
        assert as_logged(broken) == dash          # broken  -> looks correct


# ── the harness compares more than one command ─────────────────────────────

class TestTheHarnessCoverage:

    def test_it_compares_the_other_commands_too(self):
        import check_rust_parity as harness
        assert hasattr(harness, "compare_commands")

    def test_it_declares_the_one_key_it_cannot_compare(self):
        """`installed` needs environment discovery. A declared gap that is
        asserted beats an accidental one that is not."""
        import check_rust_parity as harness
        assert harness.SHOW_UNFILLED == ("installed",)

    def test_it_reports_a_shape_difference_rather_than_crashing(self):
        import check_rust_parity as harness
        out = harness._describe("x", [1, 2], {"a": 1})
        assert out["what"] == "different JSON shape"
        assert out["in_python"] == "list" and out["in_rust"] == "dict"

    def test_it_reports_a_missing_key(self):
        import check_rust_parity as harness
        out = harness._describe("x", {"a": 1, "b": 2}, {"a": 1})
        assert out["only_in_python"] == ["b"]

    def test_it_reports_an_extra_key(self):
        """An extra key is drift too: the contract is Python's shape, not
        Python's shape plus whatever else the Rust side knows."""
        import check_rust_parity as harness
        out = harness._describe("x", {"a": 1}, {"a": 1, "z": 2})
        assert out["only_in_rust"] == ["z"]

    def test_it_reports_the_first_differing_list_entry(self):
        import check_rust_parity as harness
        out = harness._describe("x", [{"a": 1}, {"b": 2}], [{"a": 1}, {"b": 3}])
        assert out["first_difference_at"] == 1


# ── a closed pipe is not a crash ───────────────────────────────────────────

class TestBrokenPipe:
    """`vs catalog | head` is ordinary use. Neither side should say a word
    about it on stderr."""

    #: Has to be bigger than the pipe buffer, or nothing breaks and the
    #: test passes for the wrong reason. Measured: `catalog` is 30 KB and
    #: fits, so closing the pipe on it reports nothing even with the fix
    #: removed -- the first version of this test did exactly that and
    #: passed against unfixed code. `catalog --json` is 69 KB.
    BIG = ("catalog", "--json")

    def _close_early(self, argv):
        """Read one line, close the pipe, see what the writer says."""
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, cwd=str(_ROOT))
        proc.stdout.readline()
        proc.stdout.close()
        _, err = proc.communicate()
        return proc.returncode, err.decode("utf-8", "replace")

    def test_the_output_is_big_enough_to_break_the_pipe(self):
        """Guards the guard. If the catalogue ever shrinks below the pipe
        buffer the two tests below stop testing anything."""
        out = subprocess.run([sys.executable, "-m", "src.main", *self.BIG],
                             capture_output=True, cwd=str(_ROOT))
        assert len(out.stdout) > 65536, len(out.stdout)

    def test_the_python_cli_is_silent(self):
        code, err = self._close_early(
            [sys.executable, "-m", "src.main", *self.BIG])
        assert "BrokenPipeError" not in err, err
        assert err.strip() == "", err
        assert code == 0, code

    def test_the_python_cli_flushes_where_it_can_still_catch(self):
        """Catching it around the command is not enough, and this is the
        part the first fix got wrong.

        print() writes into a buffer, so on Python 3.14 the write usually
        succeeds and the closed pipe is only discovered when the
        INTERPRETER flushes stdout during shutdown -- reported as
        "Exception ignored while flushing sys.stdout", from a place no
        except clause can reach. It passed on 3.13 here and failed on
        Bayram's 3.14. So run_cli flushes explicitly, where the failure
        lands somewhere catchable, and points stdout at the void
        afterwards.
        """
        source = _read(_ROOT / "src" / "cli.py")
        assert "except BrokenPipeError:" in source
        assert "os.devnull" in source
        assert "sys.stdout.flush()" in source
        # The explicit flush has to be on the success path too, not only
        # inside the except -- that is the whole point.
        tail = source[source.index("def run_cli"):]
        after_command = tail[tail.index("args.func(args)"):]
        assert "sys.stdout.flush()" in after_command

    @needs_binary
    def test_vs_core_is_silent(self):
        code, err = self._close_early([_binary(), *self.BIG])
        assert "panicked" not in err, err
        assert "Broken pipe" not in err, err
        assert err.strip() == "", err
        assert code == 0, code

    def test_vs_core_writes_through_one_place(self):
        """A stray println! would panic on a closed pipe again."""
        source = _read(_CORE / "src" / "main.rs")
        assert "macro_rules! out" in source
        bare = [l for l in source.splitlines()
                if "println!(" in l and "eprintln!(" not in l
                and "macro_rules" not in l]
        assert not bare, bare


# ── the two commands really do agree now ───────────────────────────────────

@needs_binary
class TestTheCommandsAgree:

    def _rust(self, *args):
        import check_rust_parity as harness
        return harness.rust_json(_binary(), *args)

    def _python(self, *args):
        import check_rust_parity as harness
        return harness.python_json(*args)

    @pytest.mark.parametrize("args", [
        ("catalog", "--json"),
        ("catalog", "--categories", "--json"),
        ("search", "pandas", "--json"),
        ("search", "zzzznothing", "--json"),
    ])
    def test_identical_output(self, args):
        assert self._python(*args) == self._rust(*args)

    def test_the_emoji_categories_survive_the_round_trip(self):
        """The 39 category names go through a JSON encoder, a pipe and a
        decoder on both sides. This is the bug class that was never
        checked before B277."""
        want = self._python("catalog", "--categories", "--json")
        got = self._rust("catalog", "--categories", "--json")
        assert want == got
        assert all(any(ord(c) > 127 for c in k) for k in got)

    @pytest.mark.parametrize("package", [
        "pandas", "flask", "winreg", "tensorflow", "pyside2"])
    def test_show_matches_except_the_declared_key(self, package):
        import check_rust_parity as harness
        want = self._python("show", package, "--json")
        got = self._rust("show", package, "--json")
        for key in harness.SHOW_UNFILLED:
            want.pop(key, None)
            got.pop(key, None)
        assert want == got

    def test_show_passes_the_stored_rule_through(self):
        """Not a fixed key set. pandas carries six fields and tensorflow
        eight, and rebuilding the object gave both the same eight."""
        pandas = self._rust("show", "pandas", "--json")["rule"]
        tensorflow = self._rust("show", "tensorflow", "--json")["rule"]
        assert "alternative" not in pandas
        assert "latest_python" not in pandas
        assert tensorflow["alternative"] == "torch"
        assert tensorflow["latest_python"] == "3.10"

    def test_show_says_it_does_not_know_what_is_installed(self):
        """null, not [] and not absent. [] would claim it is installed
        nowhere, which this binary has not checked."""
        got = self._rust("show", "pandas", "--json")
        assert "installed" in got
        assert got["installed"] is None

    def test_the_winreg_note_survives_intact(self):
        got = self._rust("show", "winreg", "--json")
        assert got["rule"]["note"] == WINREG_NOTE
