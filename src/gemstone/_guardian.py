"""Guardian process: writes safe values to sysfs files when this program ends in any way.

The program keeps the write end of a pipe; a forked guardian keeps only the read end. Each
registration is a line ``path<TAB>value``. When the pipe reaches end of file (normal exit,
exception, Ctrl-C, ``kill -9``, crash) the guardian writes every registered value and exits.
The guardian ignores SIGINT, SIGTERM, SIGHUP and SIGQUIT so that Ctrl-C in the terminal does not
take it down before the program itself has gone.
"""
from __future__ import annotations

import os
import signal

_wfd: int | None = None


def _guardian_main(rfd: int) -> None:
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT):
        signal.signal(s, signal.SIG_IGN)
    entries: dict[str, str] = {}
    buf = b""
    while True:
        chunk = os.read(rfd, 4096)
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            path, _, value = line.decode().partition("\t")
            if value == "":
                entries.pop(path, None)
            else:
                entries[path] = value
    for path, value in entries.items():
        try:
            with open(path, "w") as f:
                f.write(value)
        except OSError:
            pass


def _ensure() -> int:
    global _wfd
    if _wfd is not None:
        return _wfd
    rfd, wfd = os.pipe()
    pid = os.fork()
    if pid == 0:  # guardian
        try:
            os.close(wfd)
            os.setsid()  # leave the terminal's process group
            _guardian_main(rfd)
        finally:
            os._exit(0)
    os.close(rfd)
    os.set_inheritable(wfd, False)
    _wfd = wfd
    return wfd


def register(path: str, safe_value: str) -> None:
    """Write `safe_value` to `path` when this program ends."""
    os.write(_ensure(), f"{path}\t{safe_value}\n".encode())


def unregister(path: str) -> None:
    if _wfd is not None:
        os.write(_wfd, f"{path}\t\n".encode())
