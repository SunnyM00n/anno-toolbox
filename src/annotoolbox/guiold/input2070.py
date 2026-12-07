"""Which widget of a placed dialog of 2070's interface the mouse reaches, and what its properties say about input.

Start at ``hit(root, x, y)``: the widget offered the mouse at a point of the virtual screen. The order is the
game's own [E]: only inside a widget's drawn rectangle, its children first from the one drawn last, then itself;
a transparent widget and one faded below alpha 0.001 do not take it (docs/ui/old-gui-engine.md §1.8).
"""

from __future__ import annotations

from ..sources.assetdb import decimal
from . import placed, placing
from .gui2070 import is_on
from .placing import SNode

FADED = 0.001
DRAG_THRESHOLD = 15  # ``DNDSTARTTHRESHOLD``'s default


def _inside(rect: tuple, x: float, y: float) -> bool:
    return rect[0] <= x < rect[0] + rect[2] and rect[1] <= y < rect[1] + rect[3]


def is_transparent(node: SNode) -> bool:
    return is_on(node.props, "TRANSPARENT")


def hit(root: SNode, x: float, y: float) -> SNode | None:
    """The widget that takes the mouse at a point, None where none does."""
    entries = {entry.node: entry for entry in placed.frame_of(root)}

    def offered(node: SNode) -> SNode | None:
        entry = entries.get(node)
        if entry is None or not _inside(entry.drawn, x, y) or (entry.clip and not _inside(entry.clip, x, y)):
            return None
        for child in reversed(node.children):
            found = offered(child)
            if found is not None:
                return found
        return None if is_transparent(node) or entry.alpha < FADED else node

    return offered(root)


def drag_threshold(node: SNode) -> float:
    """The pixels the pointer moves before a drag source starts to drag."""
    return decimal(node.props.get("DNDSTARTTHRESHOLD"), DRAG_THRESHOLD)


def is_drag_source(node: SNode) -> bool:
    return node.kind == "DRAG" and is_on(node.props, "ENABLEDND", True)


def is_drop_zone(node: SNode) -> bool:
    """Whether a widget names what it accepts (``ACCEPTDNDTYPES``, or the number ``ACCEPTDNDTYPE``)."""
    return bool(str(node.props.get("ACCEPTDNDTYPES") or "").strip()) or placing.prop(node, "ACCEPTDNDTYPE") not in (
        "0",
        "None",
    )


def drop_zones(root: SNode) -> list[SNode]:
    """The zones that light up during a drag. [I] Which type a drag source's number is is not read, so every zone of
    the shown dialog counts as accepting it."""
    return [node for node in root.walk() if is_drop_zone(node)]


def zone_at(zones: list[SNode], x: float, y: float) -> SNode | None:
    """The zone drawn last under the pointer."""
    return next((zone for zone in reversed(zones) if zone.is_visible and _inside(zone.rect, x, y)), None)
