"""Asking other programs without freezing the window (B319).

A program that answers in 20 ms here answers in five seconds on a machine
with a virus scanner, or never. Asked from the window's own thread, all that
time nothing is painted, no click is answered, and the system offers to close
the application.

`off_ui(fn, ...)` runs `fn` on a thread and returns its result, so the caller
reads as before. While it waits the window goes on painting and its timers go
on running; clicks are held back until the answer is there. Called from
another thread, or without a window, it is a plain call.

`fn` must not touch a widget.
"""
from __future__ import annotations

import logging
import sys
import threading
import time
import traceback

_log = logging.getLogger("venvstudio.gui.stall")


def _on_ui_thread() -> bool:
    try:
        from PySide6.QtCore import QCoreApplication, QThread
        app = QCoreApplication.instance()
        return app is not None and QThread.currentThread() == app.thread()
    except Exception:
        return False


def off_ui(fn, *args, **kwargs):
    """`fn(*args, **kwargs)` on a thread; its result, or its exception."""
    if not _on_ui_thread():
        return fn(*args, **kwargs)
    from PySide6.QtCore import QEventLoop, Qt, QTimer
    from PySide6.QtWidgets import QApplication

    box = {}

    def work():
        try:
            box["value"] = fn(*args, **kwargs)
        except BaseException as why:      # handed on below
            box["error"] = why

    thread = threading.Thread(target=work, name="off_ui", daemon=True)
    thread.start()
    # Most answers are there before a loop is worth starting.
    thread.join(0.03)
    if thread.is_alive():
        loop, poll, busy = QEventLoop(), QTimer(), [False]
        started = time.monotonic()

        def look():
            if not thread.is_alive():
                loop.quit()
            elif not busy[0] and time.monotonic() - started > 0.3:
                busy[0] = True
                QApplication.setOverrideCursor(Qt.BusyCursor)
        poll.timeout.connect(look)
        poll.start(10)
        try:
            loop.exec(QEventLoop.ExcludeUserInputEvents)
            while thread.is_alive():      # the loop also ends when the app does
                QApplication.processEvents(QEventLoop.ExcludeUserInputEvents, 20)
                thread.join(0.01)
        finally:
            poll.stop()
            if busy[0]:
                QApplication.restoreOverrideCursor()
    if "error" in box:
        raise box["error"]
    return box.get("value")


class StallWatch:
    """Writes to the log where the window was when it stopped answering.

    "It hangs" from a user says nothing about where. This names the line.
    """

    LIMIT = 2.0

    def __init__(self, parent=None):
        from PySide6.QtCore import QCoreApplication, QTimer
        self._beat = time.monotonic()
        self._main = threading.get_ident()
        self._timer = QTimer(parent)
        self._timer.timeout.connect(self._tick)
        self._timer.start(500)
        # A window that is closing is not one that hangs.
        self._over = threading.Event()
        self._timer.destroyed.connect(self._over.set)
        QCoreApplication.instance().aboutToQuit.connect(self._over.set)
        threading.Thread(target=self._watch, name="stall-watch", daemon=True).start()

    def _tick(self):
        self._beat = time.monotonic()

    def _watch(self):
        told = 0.0
        import atexit
        atexit.register(self._over.set)
        while not self._over.wait(0.5):
            beat = self._beat
            if time.monotonic() - beat > self.LIMIT and beat != told:
                told = beat
                frame = sys._current_frames().get(self._main)
                stack = "".join(traceback.format_stack(frame)[-8:]) if frame else ""
                _log.warning(f"[Stall] the window has not answered for "
                             f"{self.LIMIT:.0f} s. It is here:\n{stack}")
