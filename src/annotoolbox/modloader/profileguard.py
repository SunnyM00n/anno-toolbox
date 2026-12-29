"""The two decisions behind the mod manager's profile changes, Qt-free: what a finished look for the running game
changes in the banner (``guard_text``) and the run of one change with its refusals (``run_change``)."""

from __future__ import annotations

from collections.abc import Callable

from .profiles import CProfileError


def guard_text(is_current: bool, answer: object) -> str | None:
    """The banner text a finished look sets, or None when it is to be dropped: another game was opened meanwhile
    (``is_current`` False) or the look failed (``answer`` is an exception); the next tick looks again."""
    if not is_current or isinstance(answer, Exception):
        return None
    return str(answer or "")


def run_change(change: Callable[[str], str], profile: str) -> tuple[str, Exception | None]:
    """Run ``change(profile)``, a manager call that writes the open profile: its notice and the error. A profile
    file the game holds open cannot be written (``OSError``); a refused name is a ``CProfileError``."""
    try:
        return change(profile) or "", None
    except (CProfileError, OSError) as error:
        return "", error
