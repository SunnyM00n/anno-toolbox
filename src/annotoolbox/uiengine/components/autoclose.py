"""``AutoClose`` and ``AutoCloseException``: a popup closes when the player presses elsewhere (components.md
"AutoClose"). While the popup's widget is shown, a press fires its ``Close`` event unless the pointer is on the popup
itself or on any widget with an ``AutoCloseException`` whose ``TargetID`` is the popup's ``ID`` (anywhere in the scene),
or inside one of them; the file's binding on ``Close`` then hides the popup. Which mouse button counts is inferred
[I]. The event is held while the press lasts, so a binding reacting to it fires once. Nothing is drawn at rest.
"""

from __future__ import annotations

from .interaction import below, value

GUID, EXCEPTION = "95524c3d", "0cd0eee8"
CLOSE, ID, TARGET = 0x75A49F8D, 0x730AC0CC, 0x7A9073E3


def closing(popups: list, exceptions: list, under: list) -> list:
    """The popups a press closes. ``popups`` and ``exceptions``: (hit, uid) of every placed widget with an
    ``AutoClose`` or an ``AutoCloseException``; ``under``: the hits under the pointer."""
    pressed = [hit.trail for hit in under]
    out = []
    for popup, uid in popups:
        group = value(popup, uid, ID, 0)
        safe = [popup.trail] + [
            other.trail for other, other_uid in exceptions if value(other, other_uid, TARGET, 0) == group
        ]
        if not any(below(trail, top) for trail in pressed for top in safe):
            out.append((popup, uid))
    return out
