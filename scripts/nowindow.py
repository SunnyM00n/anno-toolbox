"""``NO_WINDOW``: keyword arguments for ``subprocess`` calls so that a console program the script starts opens no
console window when the script itself has no console (a background run, a service, a build server). Windows
gives such a child a console window of its own, which flashes on screen and takes the focus. With a console the
child shares it, so its output stays visible. Stdlib only: the scripts run before the package is importable.

Use ``subprocess.run([...], **NO_WINDOW)`` for a call that captures the output (``capture_output``, ``stdout=``) and
``**NO_WINDOW_ECHO`` for one that prints where the script's own output goes: a hidden console would swallow that
output, so the script's output handles are passed on. ``tests/test_no_console_windows.py`` fails a call without one.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from typing import Any


def _has_console() -> bool:
    return bool(ctypes.windll.kernel32.GetConsoleWindow())  # type: ignore[attr-defined]  # Windows only


NO_WINDOW: dict[str, Any] = (
    {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" and not _has_console() else {}
)


def _echo() -> dict[str, Any]:
    """``NO_WINDOW`` plus the script's own output handles, so that a hidden child still prints where the script does."""
    if not NO_WINDOW:
        return {}
    handles: dict[str, Any] = {}
    for name, stream in (("stdout", sys.__stdout__), ("stderr", sys.__stderr__)):
        try:
            handles[name] = stream.fileno()  # type: ignore[union-attr]  # None when there is no stream: caught below
        except (AttributeError, OSError, ValueError):
            handles[name] = subprocess.DEVNULL
    return {**NO_WINDOW, **handles}


NO_WINDOW_ECHO: dict[str, Any] = _echo()
