"""``InfoTip``, ``InfoTipArea`` and the ``Blocker``: which tip the pointer asks for [E, 2026-12-06]. The widgets under the
pointer are taken front to back; the first with an enabled ``InfoTip`` that names a tip shows it (one tip at a time), an
enabled ``Blocker`` on a widget without one hides it. An ``InfoTipArea`` is not a source: it is where a tip whose
``InfoTipID`` is one of the area's flags ``ID_1`` to ``ID_10`` that are on hangs [I: how the game anchors it is
not known]. ``request`` is the entry; ``infotips`` builds the tip and ``infotipplace`` puts it.
docs/ui/117/tooltips.md "The infotip in the preview".
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import playinput
from ..layout import apply
from ..playstate import SHit
from .interaction import is_true, value

GUID = "41f69505"  # InfoTipArea
ENABLED = 0x784DEEC8
IDS = (0x7068A54E, 0x76A3D49F, 0x78AF92FD, 0x71A35170, 0x7986678D, 0x7832DA25, 0x7909F13F, 0x7B00DE3E,
       0x7DCE57FE, 0x79F1D49E)  # fmt: skip
AREA_SIZE, AREA_ALIGNMENT = 0x7D4F71AF, 0x7067B646
# the InfoTip component's properties (components.md "InfoTip")
TIP_ENABLED, TIP_GUID, TIP_REF, TIP_TEXT = 0x7489E04E, 0x728D7F13, 0x7B839511, 0x79BB3A2E
TIP_ID, TIP_AT_POINTER = 0x7EAF344B, 0x782B7A7A
TIP_AREA_ADDITION, TIP_AREA_OFFSET = 0x74E26D40, 0x7B2E1C68
TIP_AREA_ALIGNMENT, TIP_ALIGNMENT = 0x7AA54E8A, 0x72A18628
# the entries of halo.InfoTipID (ID_1 .. ID_10) and halo.InfoTipDirection (docs/formats/enums-117.md)
ID_ENTRIES = (0x5AB45D70, 0x53510DE5, 0x5F48A3B2, 0x53461CC3, 0x50154B73, 0x5F28CE74, 0x55C44E08, 0x5AA9AEF0,
              0x5AFC88F7, 0x5D025D8E)  # fmt: skip
DIRECTIONS = {0x5C930D67: "Right", 0x56E002DC: "Bottom", 0x59E5E38C: "Left", 0x511E2094: "Top",
              0x579B803E: "TopRight", 0x5DCED2D4: "TopLeft", 0x5F58E2D2: "BottomRight", 0x565850E2: "BottomLeft",
              0x5985BBBB: "Center"}  # fmt: skip


@dataclass(frozen=True)
class STipRequest:
    """One tip the pointer asks for: the ``InfoTip`` component's definition, asset and text line, the box it hangs on
    (reference space: left, top, right, bottom), the area's and the tip's alignment names ("" where not set) and
    whether it follows the pointer (``ShowOnMousePosition``)."""

    hit: SHit
    definition: int
    ref: int
    text_id: str
    area: tuple[float, float, float, float]
    area_alignment: str
    tip_alignment: str
    is_at_pointer: bool


def tip_ids(hit, uid: int) -> list[int]:
    """The numbers (1 to 10) of the tips an enabled area shows; none where it is off."""
    if not is_true(hit, uid, ENABLED, True):
        return []
    return [number for number, property_id in enumerate(IDS, 1) if is_true(hit, uid, property_id, False)]


def box_of(hit) -> tuple[float, float, float, float]:
    """A placed widget's box as left, top, right, bottom of the reference space (a turned one: its bounds)."""
    corners = [apply(hit.matrix, x, y) for x in (0.0, hit.size[0]) for y in (0.0, hit.size[1])]
    xs, ys = [x for x, _ in corners], [y for _, y in corners]
    return min(xs), min(ys), max(xs), max(ys)


def _pair(found) -> tuple[float, float]:
    return (float(found[0]), float(found[1])) if isinstance(found, (tuple, list)) and len(found) >= 2 else (0.0, 0.0)


def _grown(box: tuple, addition, offset) -> tuple[float, float, float, float]:
    """The box with ``AreaSizeAddition`` grown by and ``AreaOffset`` shifted [I: how the game reads the pair]."""
    (add_x, add_y), (move_x, move_y) = _pair(addition), _pair(offset)
    left, top, right, bottom = box
    return left + move_x, top + move_y, right + move_x + add_x, bottom + move_y + add_y


def _direction(hit, uid: int, property_id: int) -> str:
    """The name of the ``halo.InfoTipDirection`` a property holds, "" where it holds none."""
    found = value(hit, uid, property_id)
    return DIRECTIONS.get(found, "") if isinstance(found, int) else ""


def _request(hit, uid: int, box: tuple, area_alignment: str) -> STipRequest:
    return STipRequest(
        hit,
        int(value(hit, uid, TIP_GUID, 0) or 0),
        int(value(hit, uid, TIP_REF, 0) or 0),
        value(hit, uid, TIP_TEXT, "") or "",
        _grown(box, value(hit, uid, TIP_AREA_ADDITION), value(hit, uid, TIP_AREA_OFFSET)),
        area_alignment or _direction(hit, uid, TIP_AREA_ALIGNMENT),
        _direction(hit, uid, TIP_ALIGNMENT),
        is_true(hit, uid, TIP_AT_POINTER, False),
    )


def _area_of(tip_hit, tip_uid: int, areas: list) -> tuple[tuple, str] | None:
    """The box and alignment name of the enabled ``InfoTipArea`` where the tip ``tip_uid`` hangs: the one with the flag
    on of the tip's ``InfoTipID`` [I: how the game anchors it is not known]; None where there is none."""
    wanted = value(tip_hit, tip_uid, TIP_ID)
    for hit, uid in reversed(areas):
        if wanted in ID_ENTRIES and ID_ENTRIES.index(wanted) + 1 in tip_ids(hit, uid):
            return box_of(hit), _direction(hit, uid, AREA_ALIGNMENT)
    return None


def request(tips: list, areas: list, blockers: list, under: list) -> tuple[STipRequest | None, bool]:
    """The one tip the pointer asks for [E, 2026-12-06] and whether a blocker hid it: ``tips``, ``areas`` and
    ``blockers`` are the (hit, uid) of every ``InfoTip``, ``InfoTipArea`` and ``Blocker`` of the frame, ``under`` the
    widgets under the pointer (drawing order). The widgets are taken front to back: the first with an enabled ``InfoTip``
    that names a tip decides; an enabled ``Blocker`` on a widget with none hides the tip, and so ends the search. An
    area is not asked: it is where a tip with its ``InfoTipID`` hangs."""
    for widget in reversed(under):
        for hit, uid in reversed(tips):
            if hit.trail == widget.trail and is_true(hit, uid, TIP_ENABLED, True) and value(hit, uid, TIP_GUID, 0):
                found = _area_of(hit, uid, areas)
                box, named = found if found is not None else (box_of(hit), "")
                return _request(hit, uid, box, named), False
        if any(
            hit.trail == widget.trail and is_true(hit, uid, playinput.BLOCKER_ENABLED, True) for hit, uid in blockers
        ):
            return None, True
    return None, False
