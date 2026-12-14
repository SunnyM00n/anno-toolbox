"""What the interaction components share: the components' GUIDs (first part), how a placed widget's value of one is
read, and the event a component holds as a flag. One module per kind uses it (``hitarea``, ``autoclose`` ...);
``interactions`` joins them for Play mode. docs/ui/117/components.md "Interaction".
"""

from __future__ import annotations

HIT_AREA, AUTO_CLOSE, AUTO_CLOSE_EXCEPTION = "1d2ea78a", "95524c3d", "0cd0eee8"
FOCUS_RESTORE, DRAG, DROP_ZONE, ZOOM = "e313a014", "39e5ec3e", "7831a47e", "73bbbbdc"
SCROLL_GROUP, SCROLL_REQUEST, LIST_ANIMATION = "ec808b7a", "1d1cd2f3", "6af13dbf"
SPRITE_ANIMATION, HYPERLINK, CONTEXT_MENU = "47602a46", "08c9dedd", "d44e0d11"
WIDGET_REMOVAL, WIDGET_MARKER, INFO_TIP_AREA = "a4c023ca", "4006cff4", "41f69505"
GAMEPAD_PROMPT, GAMEPAD_CURSOR, INPUT_GAMEPAD = "3ca97be1", "dba862f1", "f9064a8f"
INFO_TIP, SOUND = "d2efb1b6", "0beffa0a"


def value(hit, uid: int | None, property_id: int, default=None):
    """The component ``uid``'s property on a placed widget (``playstate.SHit``): what Play mode, the bindings or the file
    gave it, else ``default``; ``default`` also where the widget has no such component."""
    if uid is None:
        return default
    found = hit.values.get((uid, property_id))
    return default if found is None else found


def is_true(hit, uid: int | None, property_id: int, is_true_by_default: bool) -> bool:
    """A flag of a component of a placed widget (``value``, read as a boolean)."""
    return bool(value(hit, uid, property_id, is_true_by_default))


def below(trail: tuple, top: tuple) -> bool:
    """Whether ``trail`` is the placing ``top`` itself or lies inside it."""
    return trail[: len(top)] == top
