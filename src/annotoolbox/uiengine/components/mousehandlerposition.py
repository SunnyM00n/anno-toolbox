"""The ``MouseHandlerPosition`` component: the mouse handler that also reports the pointer's place in its widget as a
fraction of the widget's box. In Play mode ``RelativeMousePosition`` is ((pointer in the widget's local space - its
pivot point) / (the box x its ``Scale``)) per axis, kept within 0..1; the box is ``SizeOverride`` where that is not
(0, 0), else the widget's own size. At rest, without a pointer, the declared value stays. ``IsLeftMouseDown`` and
``IsRightMouseDown`` are on while that button is held after a press on the widget [I: the handler's button code is
not read]; ``down`` gives them. Start at ``relative``.
docs/ui/117/coverage.md row 46; the formula is the game's, which local origin it measures from is [I].
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ...formats import phoenixedit, phoenixfields
from ...uicore.matrices import apply, invert
from .core import SComponentKind
from .interaction import value

if TYPE_CHECKING:  # ``playstate`` reaches the layout, which reaches this kind through ``lookup``
    from ..playstate import SHit

MOUSE_HANDLER_POSITION_GUID = "d83f415d"
RELATIVE_MOUSE_POSITION, SIZE_OVERRIDE, IS_LEFT_MOUSE_DOWN, IS_RIGHT_MOUSE_DOWN = (
    0x7CA32BBA,
    0x7C65FD6B,
    0x76F40BC7,
    0x70F2F4F1,
)
PIVOT, SCALE = phoenixedit.BUILTIN["PivotPoint"], phoenixedit.BUILTIN["Scale"]


def _pair(held, default: tuple[float, float]) -> tuple[float, float]:
    """The first two numbers of a stored vector, ``default`` for what is none."""
    if isinstance(held, (tuple, list)) and len(held) >= 2 and all(isinstance(n, (int, float)) for n in held[:2]):
        return float(held[0]), float(held[1])
    return default


def relative(hit: SHit, uid: int, point: tuple[float, float]) -> tuple[float, float] | None:
    """``RelativeMousePosition`` for the pointer at ``point`` (reference space) over the widget ``hit`` holding the
    component ``uid``; None where the box has no positive size on both axes (nothing is written) or the widget's
    place has no inverse."""
    matrix = hit.matrix
    if not matrix[0] * matrix[3] - matrix[1] * matrix[2]:
        return None
    local = apply(invert(matrix), *point)
    override = _pair(value(hit, uid, SIZE_OVERRIDE), (0.0, 0.0))
    size = override if override != (0.0, 0.0) else (float(hit.size[0]), float(hit.size[1]))
    node = getattr(hit.element, "node", {})
    scale = _pair(hit.values.get((SCALE,), phoenixfields.get(node, "Scale")), (1.0, 1.0))
    pivot = _pair(hit.values.get((PIVOT,), phoenixfields.get(node, "PivotPoint")), (0.0, 0.0))
    width, height = size[0] * scale[0], size[1] * scale[1]
    if not (width > 0 and height > 0):
        return None
    x = min(max((local[0] - pivot[0]) / width, 0.0), 1.0)
    y = min(max((local[1] - pivot[1]) / height, 0.0), 1.0)
    return (x, y) if math.isfinite(x) and math.isfinite(y) else None


def down(uid: int, is_left_button: bool, is_right_button: bool) -> dict:
    """The button flags (path -> value) of a widget a press landed on, ``is_left`` and ``is_right`` while that button
    is held; only a flag that is on is given (off is the declared value)."""
    return {
        (uid, flag): True
        for flag, is_held in ((IS_LEFT_MOUSE_DOWN, is_left_button), (IS_RIGHT_MOUSE_DOWN, is_right_button))
        if is_held
    }


KIND = SComponentKind(
    MOUSE_HANDLER_POSITION_GUID,
    pending=(
        "RelativeMousePosition and the two button flags are the pointer's: the declared values stay until Play mode "
        "has a pointer over the widget or a button held on it"
    ),
)
