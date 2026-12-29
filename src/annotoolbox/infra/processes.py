"""Processes and the machine they run on: starting them without a console window, listing and ending them, and the
memory that is free. ``tools`` (finding and running the external programs) and ``memory`` (the peak of a job) build on it.
"""

from __future__ import annotations

import csv
import io
import os
import subprocess
from pathlib import Path
from typing import Any

KILL_TIMEOUT_S = 30.0  # [I] taskkill or pkill that hangs this long is given up: the stop must not hang with it
# a windowed program (the packaged editor) would open a console window for every tool it starts
NO_WINDOW: dict[str, Any] = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


class _HiddenWinapi:
    """``_winapi`` as ``multiprocessing``'s spawn start sees it, with ``CreateProcess`` adding ``CREATE_NO_WINDOW``."""

    def __init__(self, real: Any) -> None:
        self._real = real

    def __getattr__(self, name: str) -> Any:
        return getattr(self._real, name)

    def CreateProcess(self, *args: Any) -> Any:  # the name of the call it stands in for
        flags = args[5] | subprocess.CREATE_NO_WINDOW
        return self._real.CreateProcess(*args[:5], flags, *args[6:])


def spawn_context():
    """The ``spawn`` context of ``multiprocessing`` whose workers start without a console window: a parent with no
    console (the packaged program, an agent's shell) gives each worker one of its own otherwise. Use it for every pool."""
    import multiprocessing

    if os.name == "nt":
        from multiprocessing import popen_spawn_win32

        if not isinstance(popen_spawn_win32._winapi, _HiddenWinapi):  # type: ignore[attr-defined]
            popen_spawn_win32._winapi = _HiddenWinapi(popen_spawn_win32._winapi)  # type: ignore[attr-defined]
    return multiprocessing.get_context("spawn")


def free_memory_gb() -> float | None:
    """The memory free right now in GB: the less of the physical memory and the commit limit left (None: unknown)."""
    try:
        import ctypes

        class SStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (field_name, ctypes.c_ulonglong)
                for field_name in ("total", "avail", "ptotal", "pavail", "vtotal", "vavail", "ext")
            ]

        status = SStatus()
        status.length = ctypes.sizeof(SStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return min(status.avail, status.pavail) / 2**30  # the commit limit ends a worker too
    except (AttributeError, OSError):
        pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 2**20
    except (OSError, ValueError):
        pass
    return None


def process_names() -> set[str]:
    """The image names of the running processes, in lower case; empty when the system cannot say."""
    try:
        if os.name == "nt":
            out = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=15, **NO_WINDOW
            ).stdout
            return {row[0].lower() for row in csv.reader(io.StringIO(out)) if row}
        out = subprocess.run(
            ["ps", "-A", "-o", "comm="], capture_output=True, text=True, timeout=15, **NO_WINDOW
        ).stdout
        return {line.strip().rsplit("/", 1)[-1].lower() for line in out.splitlines() if line.strip()}
    except (OSError, subprocess.SubprocessError):
        return set()


def running(exe: str) -> bool:
    """Whether a process of that program runs now (``exe``: its name or a path to it, any case)."""
    return Path(exe).name.lower() in process_names()


def run_kill(command: list[str]) -> bool:
    """Run a command that ends processes (taskkill, pkill) quietly; False when it failed, is not there or hung past
    ``KILL_TIMEOUT_S``."""
    try:
        done = subprocess.run(command, capture_output=True, check=False, timeout=KILL_TIMEOUT_S, **NO_WINDOW)
    except (subprocess.TimeoutExpired, OSError):
        return False
    return done.returncode == 0
