"""A scroll panel (``ScrollPanel`` and the game's variant): its content moves under its mask. The files' own masks clip
it, and at rest it stands as stored, so only the input is handled here.

``read(frame, panel)`` finds a placed panel's content, its viewport and how far it can go; ``moved`` and ``wheeled``
give the Play value that moves it; ``is_position_read`` the ``ScrollInfo.Position`` a binding reads, 0 at rest;
``info`` the three ``ScrollInfo`` values (``Position``, ``ContentSize``, ``VisibleSize``) the bindings that read them
get in Play mode, counted from the content's placed size, the viewport and the panel's ``Margin`` [I].
docs/ui/117/clipping-and-masks.md "Scroll areas".
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from ..formats import phoenixedit, phoenixfields
from ..uicore.matrices import bounds

if TYPE_CHECKING:  # ``placeholders`` imports this module, and the Play state reaches the placeholders
    from .elements import SElement
    from .playstate import SHit

SCROLL_PANELS = frozenset({"f38ff209", "175b823f"})  # ScrollPanel and the game's, by their GUIDs' first part
HORIZONTAL = 0x3E067EE7  # the panel's own flag
WHEEL_SIZE = 0x3C3964A9  # the game's panel's MouseWheelScrollSize (x, y)
SCROLL_INFO = (0x398E6315, 0x3556741E)  # a panel's ScrollInfo, a scroll bar's
SCROLL_POSITION = 0x216D33A6  # ScrollInfo's Position field
CONTENT_SIZE, VISIBLE_SIZE = 0x2DCA6B67, 0x20E3944D  # ScrollInfo's ContentSize and VisibleSize
MARGIN = 0x36CD3023  # the game's panel's Margin (x, y)
POSITION, SCALE = phoenixedit.BUILTIN["Position"], phoenixedit.BUILTIN["Scale"]
CONTENT_NAME = "ui_content"  # [I] what the shipped panels call their content (55 of 62)
WHEEL_STEP_PX = 40.0  # [I] a wheel notch where the panel gives no MouseWheelScrollSize; no file value says one


@dataclass(frozen=True)
class SPanelScroll:
    """A placed panel's scroll: its content's hit, the ``axis`` it moves on (0 x, 1 y), how far it has gone and how
    far it can, both in the content's parent's units; ``content_size`` and ``visible_size`` are the content's extent
    (plus the panel's ``Margin``) and the viewport's, ``position`` how far the content has moved, each per axis in the
    same units."""

    content: SHit
    axis: int
    offset: float
    limit: float
    unit: float = 1.0  # reference pixels in one of those units
    content_size: tuple[float, float] = (0.0, 0.0)
    visible_size: tuple[float, float] = (0.0, 0.0)
    position: tuple[float, float] = (0.0, 0.0)


def is_position_read(end) -> bool:
    """Whether a binding end is the ``Position`` of a scroll panel's or bar's ``ScrollInfo``."""
    return end.kind == "path" and len(end.ids) > 1 and end.ids[-1] == SCROLL_POSITION and end.ids[-2] in SCROLL_INFO


def _content(frame, panel, is_marked: Callable[[SHit], bool] = lambda _hit: False):
    """The hit of the panel's content: its child that a ``ScrollGroup`` marks (``is_marked``), else the one named so,
    else its one child that receives the mask [I]."""
    kids = [hit for hit in frame.hits if len(hit.trail) == len(panel.trail) + 1 and hit.trail[:-1] == panel.trail]
    marked = [hit for hit in kids if is_marked(hit)]
    if len(marked) == 1:
        return marked[0]
    named = next((hit for hit in kids if hit.element.name == CONTENT_NAME), None)
    if named is not None:
        return named
    masked = [hit for hit in kids if phoenixfields.get(hit.element.node, phoenixedit.RECEIVES_MASK)]
    return masked[0] if len(masked) == 1 else None


def _position(hit) -> tuple:
    value = hit.values.get((POSITION,), phoenixfields.get(hit.element.node, "Position", (0.0, 0.0, 0.0)))
    return tuple(float(part) for part in (*value, 0.0, 0.0)[:3])


def _units(content) -> tuple[float, float]:
    """The reference pixels in one unit of the content's parent, per axis (what the content's own scale leaves)."""
    scale = content.values.get((SCALE,), phoenixfields.get(content.element.node, "Scale", (1.0, 1.0)))

    def unit(axis: int) -> float:
        return math.hypot(content.matrix[2 * axis], content.matrix[2 * axis + 1]) / (abs(float(scale[axis])) or 1.0)

    return unit(0), unit(1)


def _margin(panel, axis: int) -> float:
    """The panel's ``Margin`` on ``axis``: [I] it lengthens the scrollable content at its end (not known)."""
    held = panel.values.get((MARGIN,))
    if isinstance(held, (tuple, list)) and len(held) > axis and isinstance(held[axis], (int, float)):
        return max(0.0, float(held[axis]))
    return 0.0


def measure(frame, panel, is_marked: Callable[[SHit], bool] = lambda _hit: False) -> SPanelScroll | None:
    """The scroll state of the placed panel ``panel`` (a hit), also where the content fits (``limit`` 0): None
    without a content, a mask over it or a content with no extent. It moves on x where the panel says ``Horizontal``
    or only x overflows [I], else on y."""
    content = _content(frame, panel, is_marked)
    if content is None or not content.clips:
        return None
    viewport = bounds(content.clips[-1].matrix, *content.clips[-1].size)  # the panel's own mask is the nearest
    box = bounds(content.matrix, *content.size)
    over = [max(0.0, (box[2 + axis] - box[axis]) - (viewport[2 + axis] - viewport[axis])) for axis in (0, 1)]
    axis = 0 if panel.values.get((HORIZONTAL,)) or (over[0] > 0 and over[1] <= 0) else 1
    units = _units(content)
    if units[axis] <= 0:
        return None
    stored = phoenixfields.get(content.element.node, "Position", (0.0, 0.0, 0.0))
    now = _position(content)
    sizes = [
        ((box[2 + a] - box[a]) / units[a] + _margin(panel, a), (viewport[2 + a] - viewport[a]) / units[a])
        if units[a] > 0
        else (0.0, 0.0)
        for a in (0, 1)
    ]
    moves = (float(stored[0]) - now[0], float(stored[1]) - now[1])
    extent, visible = sizes[axis]
    return SPanelScroll(content, axis, moves[axis], max(0.0, extent - visible), units[axis],
                        (sizes[0][0], sizes[1][0]), (sizes[0][1], sizes[1][1]), moves)  # fmt: skip


def read(frame, panel, is_marked: Callable[[SHit], bool] = lambda _hit: False) -> SPanelScroll | None:
    """The scroll of the placed panel ``panel`` (a hit): ``measure``, None where the content fits the viewport."""
    found = measure(frame, panel, is_marked)
    return found if found is not None and found.limit > 0 else None


def info(frame, panel, is_marked: Callable[[SHit], bool] = lambda _hit: False) -> dict:
    """The ``ScrollInfo`` values a binding reads from the placed panel (path -> value; the object's three vec2, one
    component per axis [R]): ``Position`` (how far the content has moved), ``ContentSize`` (its extent plus
    ``Margin``) and ``VisibleSize`` (the viewport), in the content's parent's units [I: how the game writes them is
    not known]. Empty where the panel has no content under a mask."""
    found = measure(frame, panel, is_marked)
    if found is None:
        return {}
    return {
        (SCROLL_INFO[0], SCROLL_POSITION): found.position,
        (SCROLL_INFO[0], CONTENT_SIZE): found.content_size,
        (SCROLL_INFO[0], VISIBLE_SIZE): found.visible_size,
    }


def moved(state: SPanelScroll, offset: float) -> tuple:
    """The Play value (trail, path, position) that stands the content ``offset`` past its stored place."""
    position = list(_position(state.content))
    element = cast("SElement", state.content.element)
    stored = phoenixfields.get(element.node, "Position", (0.0, 0.0, 0.0))
    position[state.axis] = float(stored[state.axis]) - min(state.limit, max(0.0, offset))
    return state.content.trail, (POSITION,), tuple(position)


def wheeled(frame, panel, steps: int, is_marked: Callable[[SHit], bool] = lambda _hit: False) -> tuple | None:
    """``moved`` after the wheel turned ``steps`` notches over the panel, None where it stays."""
    state = read(frame, panel, is_marked)
    if state is None:
        return None
    size = panel.values.get((WHEEL_SIZE,))
    step = abs(float(size[state.axis])) if isinstance(size, (tuple, list)) and size[state.axis] else WHEEL_STEP_PX
    offset = min(state.limit, max(0.0, state.offset + steps * step))
    return moved(state, offset) if abs(offset - state.offset) > 1e-6 else None
