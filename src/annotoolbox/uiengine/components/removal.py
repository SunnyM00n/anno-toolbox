"""``DynamicWidgetRemoval``: a list item plays an animation before it leaves its list (components.md
"DynamicWidgetRemoval"). The list keeps the item only where a binding reads ``StartRemovingFromWidget`` (``is_asked``),
fires it, and finishes on the component's ``RemovingCompleted`` event (the preview holds an event as a flag a binding
writes) or when the widget leaves the scene, whichever comes first [E, 2026-12-06]; else the item goes at once. In Play
mode the Delete key starts it (``begin``; ``is_done`` ends it, ``CPlayState.remove``).
"""

from __future__ import annotations

from .interaction import is_true

GUID = "a4c023ca"
START_REMOVING, COMPLETED = 0x7AF456C1, 0x7B0A5714


def begin(uid: int) -> dict:
    """The values a removal that begins gives the item (property id -> value)."""
    return {(uid, START_REMOVING): True}


def is_done(hit, uid: int) -> bool:
    """Whether the item's animation has told that it may leave."""
    return is_true(hit, uid, COMPLETED, False)


def is_asked(graphs) -> bool:
    """Whether a binding in one of the binding ``graphs`` (the file around the item, the file it places) reads the
    component's ``StartRemovingFromWidget``: only then does the list wait for the animation."""
    return any(
        end.kind == "path" and len(end.ids) == 2 and end.ids[1] == START_REMOVING
        for graph in graphs
        for binding in graph.bindings
        for end in binding.sources
    )
