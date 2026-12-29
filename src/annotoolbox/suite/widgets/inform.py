"""A state that doesn't block, told as an InfoBar of the Toolbox window an app sits in (docs/ux-design.md,
"Notifications"): a file that isn't there, a check that finished, a job that failed. A question the person must answer
stays a dialog (``dialogs``); a game folder that is missing has its own action (``gamefolder``).

``tell(window, key, severity, text, detail)`` posts the note (a later note of the same ``key`` replaces it) and keeps it in
the Output; ``detail`` is the long text behind the bar's Details button. Without a Toolbox window around (an app run
on its own, a test) the text goes to the window's status bar.
"""

from __future__ import annotations

from collections.abc import Callable

from . import notify
from .gamefolder import toolbox_of


def tell(
    window,
    key: str,
    severity: str,
    text: str,
    detail: str = "",
    action: str = "",
    on_action: Callable[[], None] | None = None,
) -> None:
    """Post ``text`` as an InfoBar of ``severity`` (``notify.SEVERITIES``) under ``key``."""
    toolbox = toolbox_of(window)
    if toolbox is not None:
        toolbox.m_notices.post(notify.SNote(key, severity, text, detail, action, on_action))
    elif hasattr(window, "statusBar"):
        window.statusBar().showMessage(text)
