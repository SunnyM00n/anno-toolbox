"""A test that hangs fails fast: after ``seconds`` the guard prints the stacks of every thread to the real stderr and
ends the process (exit code 3), where a plain run would block until somebody notices. ``arm`` returns the function that
disarms it. ``ANNO_TEST_TIMEOUT`` (seconds, default 300) sets the limit of one test; the guard is armed for every test
by ``conftest.py``, and a test marked ``time_limit(seconds)`` gets that limit when it is longer.
``limit`` is the limit of the test being watched (``run_child`` stays below it)."""

from __future__ import annotations

import faulthandler
import math
import os
import sys
import threading
import time
from collections.abc import Callable

DEFAULT_SECONDS = 300
EXIT_CODE = 3
_armed: list[float] = []  # the limits of the tests being watched, the current one last
_entries: dict[object, tuple[float, str, float, Callable[[], None] | None]] = {}  # deadline, name, limit, before_exit
_cond = threading.Condition()
_thread: threading.Thread | None = None
_wake_at = math.inf  # the deadline the watcher sleeps until


def seconds() -> float:
    try:
        return float(os.environ.get("ANNO_TEST_TIMEOUT", DEFAULT_SECONDS))
    except ValueError:
        return float(DEFAULT_SECONDS)


def limit() -> float:
    """The limit of the test being watched (``seconds`` outside a test)."""
    return _armed[-1] if _armed else seconds()


def arm(name: str, limit: float, before_exit: Callable[[], None] | None = None) -> Callable[[], None]:
    """Watch the test ``name``: past ``limit`` seconds, ``before_exit`` (say, give the terminal back from the output
    capture) runs, the stacks are printed and the process ends. One watcher thread a process serves every test."""
    global _thread
    token = object()
    deadline = time.monotonic() + limit
    with _cond:
        _entries[token] = (deadline, name, limit, before_exit)
        if _thread is None:
            _thread = threading.Thread(target=_watch, name="hang-guard", daemon=True)
            _thread.start()
        elif deadline < _wake_at:
            _cond.notify()
        _armed.append(limit)

    def disarm() -> None:
        with _cond:
            _entries.pop(token, None)
            if _armed:
                _armed.pop()

    return disarm


def _watch() -> None:
    """Sleep until the earliest deadline; a test past it ends the process."""
    global _wake_at
    while True:  # it loops only when a test replaced the exit
        with _cond:
            while True:
                now = time.monotonic()
                late = [entry for entry in _entries.values() if entry[0] <= now]
                if late:
                    _, name, limit, before_exit = min(late, key=lambda entry: entry[0])
                    _entries.clear()
                    break
                _wake_at = min((entry[0] for entry in _entries.values()), default=math.inf)
                _cond.wait(None if _wake_at == math.inf else _wake_at - now)
        _hang(name, limit, before_exit)


def _hang(name: str, limit: float, before_exit: Callable[[], None] | None) -> None:
    if before_exit is not None:
        before_exit()
    out = sys.stderr  # after before_exit: the real one; an xdist worker on Windows points fd 2 (__stderr__) at NUL
    out.write(f"\n\nHANG: {name} ran over {limit:g} s (ANNO_TEST_TIMEOUT); the stacks of every thread:\n")
    out.flush()
    try:
        faulthandler.dump_traceback(file=out, all_threads=True)
    except (OSError, ValueError, AttributeError):  # a stream without a file descriptor
        faulthandler.dump_traceback(file=sys.__stderr__, all_threads=True)
    out.flush()
    os._exit(EXIT_CODE)
