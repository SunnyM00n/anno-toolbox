"""Two guards for a long job of any app, with no Qt in them.

``wait_for_memory`` holds a heavy step back until the machine has commit to spare: on Windows a read, a file write or a
graphics driver that cannot get memory fails as ``[Errno 22]``, so a job that waits a little is better than one that
fails. ``watch_hang(name, seconds, folder)`` writes the stacks of every thread to a file in ``folder`` when the job is
still running after ``seconds``; the job itself is left alone, so a slow job that ends later is not harmed.
``guarded(work, name)`` wraps a job's work in both (``CBackground.run_heavy`` uses it).
"""

from __future__ import annotations

import ctypes
import sys
import threading
import time
import traceback
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path

MIN_FREE_MB = 2000.0  # [I] free commit a heavy step starts above
MEMORY_WAIT_S = 120.0  # [I] the longest a job waits for it, then it starts anyway (and may fail as before)
HANG_AFTER_S = 600.0  # [I] a job still running after this long gets a stack report


class _Status(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_ulong),
        ("load", ctypes.c_ulong),
        ("total_phys", ctypes.c_ulonglong),
        ("avail_phys", ctypes.c_ulonglong),
        ("total_commit", ctypes.c_ulonglong),
        ("avail_commit", ctypes.c_ulonglong),
        ("total_virtual", ctypes.c_ulonglong),
        ("avail_virtual", ctypes.c_ulonglong),
        ("avail_extended", ctypes.c_ulonglong),
    ]


def free_commit_mb() -> float | None:
    """The machine's free commit in MB (what new allocations can still take); None where it is not known (not
    Windows). A single place, so it can move onto the process helpers."""
    if sys.platform != "win32":
        return None
    status = _Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return status.avail_commit / 2**20


def wait_for_memory(
    min_free_mb: float = MIN_FREE_MB,
    limit_s: float = MEMORY_WAIT_S,
    free: Callable[[], float | None] = free_commit_mb,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> float:
    """Wait until the free commit reaches ``min_free_mb`` or ``limit_s`` runs out; returns the seconds waited. Where
    the free commit is unknown the answer is at once."""
    start = clock()
    while (mb := free()) is not None and mb < min_free_mb and clock() - start < limit_s:
        sleep(1.0)
    return clock() - start


def thread_stacks() -> str:
    """The stack of every thread of the process, as text."""
    names = {thread.ident: thread.name for thread in threading.enumerate()}
    parts = []
    for ident, frame in sys._current_frames().items():
        parts.append(f"Thread {ident} ({names.get(ident, '?')}):\n" + "".join(traceback.format_stack(frame)))
    return "\n".join(parts)


def write_hang_report(name: str, seconds: float, folder: Path) -> Path | None:
    """The stack report of a job that ran over ``seconds``, written into ``folder``; None when it cannot be written
    (a report must never raise on the watcher's thread)."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in name) or "job"
    path = Path(folder) / f"hang-{safe}-{stamp}.txt"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"{name} ran over {seconds:g} s; the stacks of every thread:\n\n{thread_stacks()}",
            encoding="utf-8",
            newline="\n",
        )
    except OSError:
        return None
    return path


@contextmanager
def watch_hang(name: str, seconds: float = HANG_AFTER_S, folder: Path | None = None, write=write_hang_report):
    """While the block runs, a timer writes the stack report once ``seconds`` have passed; the block ending first
    cancels it. ``folder`` defaults to the logs folder of the data folder."""
    if folder is None:
        from ..paths import local_data_dir

        folder = local_data_dir() / "logs"
    timer = threading.Timer(seconds, write, (name, seconds, folder))
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


def guarded(work: Callable[[], object], name: str, folder: Path | None = None) -> Callable[[], object]:
    """``work`` that waits for free memory first and is watched for a hang while it runs."""

    def run() -> object:
        wait_for_memory()
        with watch_hang(name, folder=folder):
            return work()

    return run
