"""No test run opens a window or takes the focus. A process without a console (an agent's shell, a background run, the
landing tool) gives every console program it starts a console window of its own, which flashes on screen: ``install``
makes every ``subprocess`` start of the run (the tests' own, and the ones of the scripts they call in process) carry
``CREATE_NO_WINDOW``. Code under test passes the flag itself (``processes.NO_WINDOW``, ``scripts/nowindow.py``,
``tests/test_no_console_windows.py`` checks it); this is the net for the tests' own calls and the fakes they start.
A start that sets ``creationflags`` or ``startupinfo`` itself is left alone.
"""

from __future__ import annotations

import os
import subprocess

_installed = False


def _is_open(fd: int) -> bool:
    try:
        os.fstat(fd)
    except OSError:
        return False
    return True


def install() -> None:
    """Patch ``subprocess.Popen`` once per process (``pytest_configure`` runs it in every xdist worker too)."""
    global _installed
    if _installed or os.name != "nt":
        return
    _installed = True
    original = subprocess.Popen.__init__

    def hidden(self, *args, **kwargs):
        if not kwargs.get("creationflags") and kwargs.get("startupinfo") is None:
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
            if len(args) < 4 and not {"stdin", "stdout", "stderr"} & kwargs.keys():
                # a hidden console would take the child's output: hand it the handles it inherits from the test
                kwargs.update({name: fd for name, fd in (("stdout", 1), ("stderr", 2)) if _is_open(fd)})
        original(self, *args, **kwargs)

    subprocess.Popen.__init__ = hidden  # type: ignore[method-assign]
