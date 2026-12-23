"""Give a windowed Windows build its console back for the command line (B292).

VenvStudio.exe is built without a console, so that no black window opens
behind the interface. Python then has no sys.stdout at all: `VenvStudio.exe
list`, and the `vs` command Settings installs for it, had nowhere to print.
"""

import sys

_STD_INPUT, _STD_OUTPUT, _STD_ERROR = -10, -11, -12
_ATTACH_PARENT = -1


def attach_console() -> bool:
    """Connect stdin, stdout and stderr to where this was started from.

    A pipe or a file given by the caller (`vs list > envs.txt`) is used as it
    is; otherwise the terminal of the parent process. Does nothing outside
    Windows or when there already is a stdout. True when there is somewhere
    to write afterwards.
    """
    if sys.platform != "win32" or sys.stdout is not None:
        return sys.stdout is not None
    import ctypes
    import io
    import os
    kernel = ctypes.windll.kernel32
    kernel.GetStdHandle.restype = ctypes.c_void_p
    kernel.GetFileType.argtypes = [ctypes.c_void_p]

    def _inherited(which, mode):
        """The handle the caller passed, as a text stream, or None."""
        import msvcrt
        handle = kernel.GetStdHandle(which)
        if not handle or handle == ctypes.c_void_p(-1).value \
                or not kernel.GetFileType(handle):
            return None
        flags = os.O_RDONLY if mode == "r" else os.O_WRONLY
        try:
            return io.open(msvcrt.open_osfhandle(handle, flags), mode,
                           encoding="utf-8", errors="replace")
        except OSError:
            return None

    out, err = _inherited(_STD_OUTPUT, "w"), _inherited(_STD_ERROR, "w")
    inp = _inherited(_STD_INPUT, "r")
    if out is None or err is None:
        # Started from a terminal with nothing redirected. Fails harmlessly
        # when there is no parent console, as with a double click.
        kernel.AttachConsole(_ATTACH_PARENT)
        kernel.SetConsoleOutputCP(65001)

        def _device(name, mode):
            try:
                return open(name, mode, encoding="utf-8", errors="replace")
            except OSError:
                return open(os.devnull, mode, encoding="utf-8")
        out = out or _device("CONOUT$", "w")
        err = err or _device("CONOUT$", "w")
        inp = inp or _device("CONIN$", "r")
    sys.stdout, sys.stderr = out, err
    if inp is not None:
        sys.stdin = inp
    return True
