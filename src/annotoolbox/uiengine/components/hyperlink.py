"""``Hyperlink`` and ``ContextMenuMarker`` (components.md "Hyperlink", "ContextMenuMarker"). In Anno 117 the handler of
``OpenURL`` is empty: nothing opens, ``URL`` is only data a binding may read. Play mode says so in the status bar. When
the game opens a context menu for a widget it sets the widget's marker flag ``ShowsContextmenu`` (the file's bindings
show the menu from it); a right press does that here for the topmost widget under the pointer with an enabled marker
[I: the ``IsEnabled`` gate], and the next left press resets it [I: the game resets it when the menu is removed].
"""

from __future__ import annotations

from ...infra.i18n import tr
from .interaction import is_true, value

LINK, MARKER = "08c9dedd", "d44e0d11"
URL, OPEN_URL = 0x7EA5F059, 0x7E0B5BE7
ENABLED, SHOWS = 0x7090C8E5, 0x7253D28B


def note(hit, uid: int) -> str:
    """The status line for a fired ``OpenURL``: that nothing opens, with the address."""
    return tr("ui.play_opens_url", url=str(value(hit, uid, URL, "") or "").strip() or "-")


def context_target(markers: list, under: list):
    """The (hit, uid) of the topmost widget under the pointer whose marker is enabled, None where none is."""
    over = {hit.trail for hit in under}
    found = [(hit, uid) for hit, uid in markers if hit.trail in over and is_true(hit, uid, ENABLED, True)]
    return found[-1] if found else None


def shown(markers: list) -> list:
    """The (hit, uid) of the markers whose menu is shown now."""
    return [(hit, uid) for hit, uid in markers if is_true(hit, uid, SHOWS, False)]
