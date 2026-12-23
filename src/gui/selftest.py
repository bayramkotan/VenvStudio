"""Open the window, visit every page, and say whether that worked (B294).

A packaged build is not the source tree. v1.6.133 and v1.6.134 were released
with a Windows .exe, an AppImage and a macOS binary that stopped at import,
because the data files were not in them, and nothing noticed: the wheel was
checked, the binaries were only ever compiled.

Set VENVSTUDIO_SELFTEST to a file name and start VenvStudio. It writes one
line per page and exits, 0 when every page was built. tools/check_frozen.py
does this to each build before it can be uploaded.
"""

import os
import sys


def requested() -> str:
    return os.environ.get("VENVSTUDIO_SELFTEST", "")


def run(app, window) -> None:
    report, failures = [], []
    seen = []
    previous = sys.excepthook
    # Qt swallows an exception raised in a slot; this is how it is seen.
    sys.excepthook = lambda kind, value, tb: (
        seen.append(f"{kind.__name__}: {value}"), previous(kind, value, tb))

    def _step(name, action):
        before = len(seen)
        try:
            action()
            for _ in range(20):
                app.processEvents()
        except Exception as exc:  # noqa: BLE001 - the point is to report it
            seen.append(f"{type(exc).__name__}: {exc}")
        problems = seen[before:]
        failures.extend(problems)
        report.append(f"{'FAIL' if problems else 'ok  '} {name}"
                      + "".join(f"\n     {p}" for p in problems))

    for index, name in enumerate(
            ("Packages", "Environments", "Settings", "Learn", "Projects")):
        _step(name, lambda i=index: window._switch_page(i))

    def _tabs():
        window._switch_page(0)
        tabs = window.package_panel.tabs
        for i in range(tabs.count()):
            tabs.setCurrentIndex(i)
            app.processEvents()
        rows = window.package_panel.catalog_table.rowCount()
        if rows < 100:
            raise RuntimeError(f"the catalog shows {rows} packages")
    _step("Package tabs", _tabs)

    def _log_line():
        # The one place that builds HTML through the standard library.
        settings = window.settings_page
        settings._cli_log_append("✅ self test")
    _step("Settings log", _log_line)

    sys.excepthook = previous
    text = "\n".join(report) + "\n"
    try:
        with open(requested(), "w", encoding="utf-8") as fh:
            fh.write(text)
    except OSError:
        pass
    # The way a user leaves, which joins the scans the pages started; and
    # then no interpreter teardown, which would only test Qt's patience.
    window.close()
    os._exit(1 if failures else 0)
