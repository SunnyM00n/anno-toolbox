"""The Toolbox's checked file write: ``write_checked(path, data)`` is ``buildcache.write_atomic`` (whole or not at all),
and a failure that Windows reports as the bare ``[Errno 22] Invalid argument`` says what usually causes it. A virus
scanner reading the file just written makes the truncate of an ``open(..., "w")`` fail with it, and so does a machine
out of memory; neither is a bad path. ``explain`` is the same sentence for an error a caller caught itself.
"""

from __future__ import annotations

import errno
from pathlib import Path

from ..infra.buildcache import write_atomic

HINT = (
    "Windows refused the write (error 22). A virus scanner holding the file or a machine short of memory is the usual "
    "cause, not the path: try again, or exclude the folder from the scanner."
)


def explain(exc: OSError) -> str:
    """The message of ``exc``; an ``EINVAL`` gets the likely cause appended."""
    if exc.errno == errno.EINVAL:
        return f"{exc} - {HINT}"
    return str(exc)


def write_checked(path: Path, data: bytes, is_synchronous: bool = True) -> None:
    """``write_atomic(path, data)``; an ``EINVAL`` is raised again as an ``OSError`` whose message names the cause."""
    try:
        write_atomic(Path(path), data, is_synchronous)
    except OSError as exc:
        if exc.errno != errno.EINVAL:
            raise
        raise OSError(exc.errno, explain(exc), str(path)) from exc
