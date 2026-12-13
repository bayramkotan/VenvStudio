"""B280 — what the CLI writes is UTF-8, whatever the console is set to.

The Windows rust-core job went red on the v1.6.133 tag, and the traceback
was not about Rust at all:

    File "src/cli.py", line 1382, in _print_json
      print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    UnicodeEncodeError: 'charmap' codec can't encode character
    '\\U0001f52c' in position 25: character maps to <undefined>

Python encodes stdout with the console code page, which is cp1252 on the
GitHub Windows runners and on most machines in Turkey and western Europe.
The catalogue's 39 category names are emoji and 21 application descriptions
are non-ASCII, so six ordinary commands did not print badly -- they died,
for every Windows user, halfway through valid JSON.

It never showed on Linux or macOS, where the same path is UTF-8. It never
showed in the Windows job either, because until B277 that job compared only
`vs check`, whose output is ASCII. The red job was the messenger, not the
fault.

These tests set PYTHONIOENCODING=cp1252 in the child process, which is
exactly what a Windows console hands Python, and run the real commands.
Every one of them fails without the fix in run_cli.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))

#: The six commands that died. Each one reaches non-ASCII text from a
#: different direction: the catalogue records, the category names, the
#: search results and the per-package entry.
COMMANDS = (
    ("catalog", "--json"),
    ("catalog", "--categories"),
    ("search", "jupyter"),
    ("search", "jupyter", "--json"),
    ("show", "pandas"),
    ("show", "pandas", "--json"),
)

#: U+1F52C MICROSCOPE, the character named in the CI traceback.
MICROSCOPE = "\U0001f52c"


def run(args, encoding="cp1252"):
    """Run `vs ...` with the child's stdout encoding forced, as Windows does.

    The output is captured as BYTES on purpose. Decoding it here would
    hide the very thing being tested, which is which bytes come out.
    """
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = encoding
    env["PYTHONPATH"] = str(_ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-m", "src.main", *args],
        cwd=str(_ROOT), env=env, capture_output=True, timeout=180)


# ── the fault itself ───────────────────────────────────────────────────────

class TestTheSixCommands:

    @pytest.mark.parametrize("args", COMMANDS, ids=lambda a: " ".join(a))
    def test_it_does_not_die_on_a_cp1252_console(self, args):
        done = run(args)
        assert b"UnicodeEncodeError" not in done.stderr, \
            done.stderr.decode("utf-8", "replace")[-800:]
        assert done.returncode == 0, done.stderr.decode("utf-8", "replace")

    @pytest.mark.parametrize("args", COMMANDS, ids=lambda a: " ".join(a))
    def test_what_comes_out_is_utf8(self, args):
        """Not merely 'did not crash'. The bytes decode as UTF-8 and the
        non-ASCII survives -- a fix that dropped or replaced characters
        would pass the test above and fail this one."""
        done = run(args)
        text = done.stdout.decode("utf-8")      # raises if it is not UTF-8
        assert text.strip()
        assert any(ord(ch) > 127 for ch in text), \
            "cikti tamamen ASCII -- bu komut artik non-ASCII tasimiyorsa " \
            "test anlamini yitirmis demektir"


class TestTheBytesAreRight:

    def test_the_microscope_survives_as_utf8(self):
        """The exact character from the CI traceback, as UTF-8 bytes."""
        done = run(("catalog", "--json"))
        assert done.returncode == 0
        assert MICROSCOPE.encode("utf-8") in done.stdout

    def test_the_json_still_parses_and_is_whole(self):
        done = run(("catalog", "--json"))
        rows = json.loads(done.stdout.decode("utf-8"))
        assert len(rows) == 535, len(rows)
        assert len({r["category"] for r in rows}) == 39

    def test_an_ascii_console_gets_the_same_bytes_as_a_utf8_one(self):
        """The console setting must not change the output at all."""
        a = run(("catalog", "--json"), encoding="cp1252")
        b = run(("catalog", "--json"), encoding="utf-8")
        c = run(("catalog", "--json"), encoding="ascii")
        assert a.returncode == b.returncode == c.returncode == 0
        assert a.stdout == b.stdout == c.stdout


# ── the test has to be able to fail ────────────────────────────────────────

class TestTheTestIsMeaningful:

    def test_the_catalogue_really_does_carry_non_ascii(self):
        """If the emoji ever leave the catalogue these tests go quiet
        rather than red, so the premise is asserted outright."""
        from src.utils.data_files import load_package_catalog
        cats = list(load_package_catalog())
        emoji = [c for c in cats if any(ord(ch) > 127 for ch in c)]
        assert len(emoji) == len(cats) == 39, (len(emoji), len(cats))

    def test_cp1252_cannot_encode_it(self):
        """The premise of the whole file: this is what Windows was doing."""
        with pytest.raises(UnicodeEncodeError):
            MICROSCOPE.encode("cp1252")


# ── the fix is where it belongs ────────────────────────────────────────────

class TestTheFix:

    def test_run_cli_reconfigures_both_streams(self):
        source = (_ROOT / "src" / "cli.py").read_text(encoding="utf-8")
        body = source[source.index("def run_cli("):]
        head = body[:body.index("from src.utils.constants import APP_VERSION")]
        assert "sys.stdout" in head and "sys.stderr" in head, \
            "akislar run_cli'nin basinda ayarlanmali, cikti yazilmadan once"
        assert 'reconfigure(encoding="utf-8")' in head

    def test_it_is_strict_rather_than_replacing(self):
        """errors='replace' would turn this crash into silent data loss,
        which is worse: the JSON would parse and be wrong."""
        source = (_ROOT / "src" / "cli.py").read_text(encoding="utf-8")
        body = source[source.index("def run_cli("):]
        head = body[:body.index("from src.utils.constants import APP_VERSION")]
        assert "errors=" not in head, head[-400:]
