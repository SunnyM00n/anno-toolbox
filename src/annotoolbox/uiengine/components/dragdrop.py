"""``Drag`` and ``DropZone``: dragging an object onto something (docs/ui/117/input.md "Drag and drop"). A press on a
widget with an enabled ``Drag`` whose ``DragType`` is not ``Invalid`` starts the drag: its ``IsCurrentlyDragged`` is on
until the release. Each enabled ``DropZone`` whose ``AllowedDragType`` is the dragged ``DragType`` is valid
(``IsValidDropTarget``); the first valid zone under the pointer is the current one (``IsCurrentDropTarget``), and a
release over it fires ``DropSuccessful``. The game's extra check of the dragged reference and the ghost are not run.
Which zone is "first" is the drawing order here [I: the game's is the registration order]. Nothing shows at rest.
"""

from __future__ import annotations

from .interaction import is_true, value

DRAG, ZONE = "39e5ec3e", "7831a47e"
D_ENABLED, D_TYPE, D_ACTIVE = 0x728EA097, 0x75E70C39, 0x7FE44E6C
Z_ENABLED, Z_ALLOWED, Z_VALID, Z_CURRENT, Z_DROPPED = 0x783A81B7, 0x7D386CA7, 0x718B7A23, 0x7D007F24, 0x705CAD81
INVALID = 0x597164C6  # halo.DragType Invalid


def source(hit, uid: int) -> bool:
    """Whether the widget can be dragged: its ``Drag`` is enabled and has a drag type."""
    return is_true(hit, uid, D_ENABLED, True) and value(hit, uid, D_TYPE, INVALID) != INVALID


def is_valid(zone, zone_uid: int, drag, drag_uid: int) -> bool:
    """Whether the drop zone takes what ``drag`` carries: enabled, and its allowed type is the drag's type."""
    return is_true(zone, zone_uid, Z_ENABLED, True) and value(zone, zone_uid, Z_ALLOWED) == value(
        drag, drag_uid, D_TYPE
    )


def current(zones: list, drag, drag_uid: int, under: list):
    """The (hit, uid) of the current drop zone: the first valid one under the pointer, None where there is none."""
    over = {hit.trail for hit in under}
    return next(
        ((zone, uid) for zone, uid in zones if zone.trail in over and is_valid(zone, uid, drag, drag_uid)), None
    )


def values(zones: list, drag, drag_uid: int, under: list) -> dict:
    """The flags of a drag under way (trail -> {path: value}): the dragged widget's ``IsCurrentlyDragged`` and, for
    each drop zone (``zones``: (hit, uid)), its validity and whether it is the current one."""
    out = {drag.trail: {(drag_uid, D_ACTIVE): True}}
    found = current(zones, drag, drag_uid, under)
    for zone, uid in zones:
        out[zone.trail] = {
            (uid, Z_VALID): is_valid(zone, uid, drag, drag_uid),
            (uid, Z_CURRENT): found is not None and found[0].trail == zone.trail,
        }
    return out
