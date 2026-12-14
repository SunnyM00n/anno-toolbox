"""The bars of a scroll box in 2070's interface: where the track and the thumb stand and which pictures draw them.

Start at ``bar_of(scroll, bar, looks)`` (a ``CScroll`` and a bar's background states in, an ``SBar`` out) and ``items``
(its quads). ``template_name`` and ``looks_of`` find the bar's background from the box's template reference.

The thickness, the end buttons and the thumb's least length are the background's tiles [F]; the bar's edge and the
thumb's length along the travel are [I] (docs/ui/old-gui-engine.md, "O2: scroll bars, card flips and the tilt").
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ..sources.assetdb import decimal
from ..uicore.matrices import Rect
from . import backgrounds, placing
from .backgrounds import SItem
from .files import SLook
from .placed import SPlaced
from .placing import SNode
from .scroll2070 import AXES, CScroll

if TYPE_CHECKING:
    from .files import COldGui

DEFAULT_TEMPLATES = {"vert": "SCROLLBAR_VERT_TEMPLATE", "horz": "SCROLLBAR_HORZ_TEMPLATE"}
TRACK_STATES = ("Normal", "Disabled")
THUMB_STATES = ("Thumb_Normal", "Thumb_Disabled")


@dataclass(frozen=True)
class SBar:
    """One shown bar: its track's rectangle, its thumb's and the two end buttons', absolute."""

    bar: str
    track: Rect
    thumb: Rect
    ends: tuple[Rect, Rect]
    track_look: SLook | None
    thumb_look: SLook | None


def template_name(node: placing.SNode, bar: str) -> str:
    """The template a box takes its bar from: its own reference, else the shared one."""
    named = placing.prop(node, f"SCROLLBAR_{bar.upper()}_TEMPLATE_REF_ID", "")
    return named or DEFAULT_TEMPLATES[bar]


def looks_of(files: COldGui, name: str) -> Mapping[str, SLook]:
    """The background states of a bar template; empty for a name the game's files do not have."""
    templates = files.templates()
    widget = templates.m_by_name.get(name)
    if widget is None:
        return {}
    path = str(templates.effective(widget).get("BACKGROUND") or "")
    return files.background(path) if path else {}


def _fixed(look: SLook | None) -> tuple[float, float]:
    """The size a state's tiles take at their own size (``backgrounds.design_size``): the bar's thickness across, its
    least length along."""
    return backgrounds.design_size(look) if look is not None else (0.0, 0.0)


def _end_length(look: SLook | None, bar: str) -> float:
    """The length of an end button: the track's first tile along the axis [I: it is the button]."""
    if look is None or not look.tiles:
        return 0.0
    tile = look.tiles[0]
    return float(tile.h if bar == "vert" else tile.w)


def is_autosized(node: placing.SNode) -> bool:
    return decimal(node.props.get("SLIDER_AUTOSIZE_THUMB"), 0.0) != 0.0  # [F] ``DEFAULT_TEMPLATE`` 0, a scroll box 1


def _thumb_length(scroll: CScroll, bar: str, travel: float, least: float, is_sized: bool) -> float:
    """The thumb's length: the share of the content the view shows times the travel, at least its tiles' own size
    [I]; a thumb that is not sized keeps that size."""
    axis = AXES[bar]
    content, view = scroll.m_content[axis], scroll.m_view[axis]
    if not is_sized or content <= 0:
        return min(travel, least)
    return min(travel, max(least, travel * min(1.0, view / content)))


def thickness_of(looks: Mapping[str, SLook], bar: str) -> float:
    """How thick a bar is: its track's tiles across the axis."""
    return _fixed(backgrounds.shown_look(looks, TRACK_STATES[0]))[0 if bar == "vert" else 1] if looks else 0.0


def bar_of(
    scroll: CScroll, bar: str, looks: Mapping[str, SLook], crossing: float = 0.0, is_enabled: bool = True
) -> SBar | None:
    """The bar a box shows along ``bar`` ("vert" or "horz") at its scroll position, None when it shows none. The bar
    lies along the box's right (bottom) edge, shortened by ``crossing``, the other bar's thickness [I]."""
    if not scroll.is_shown(bar) or not looks:
        return None
    state = 0 if is_enabled else 1
    track_look = backgrounds.shown_look(looks, TRACK_STATES[state])
    thumb_look = backgrounds.shown_look(looks, THUMB_STATES[state])
    thickness = thickness_of(looks, bar)
    x, y, width, height = scroll.m_node.rect
    if bar == "vert":
        track = (x + width - thickness, y, thickness, max(0.0, height - crossing))
    else:
        track = (x, y + height - thickness, max(0.0, width - crossing), thickness)
    along = 3 if bar == "vert" else 2
    end = _end_length(track_look, bar)
    travel = max(0.0, track[along] - 2 * end)
    thumb_least = _fixed(thumb_look)[1 if bar == "vert" else 0]
    length = _thumb_length(scroll, bar, travel, thumb_least, is_autosized(scroll.m_node))
    reach = scroll.reach(bar)
    share = scroll.m_offset[AXES[bar]] / reach if reach > 0 else 0.0
    start = end + (travel - length) * share
    if bar == "vert":
        thumb = (track[0], track[1] + start, track[2], length)
        ends = ((track[0], track[1], track[2], end), (track[0], track[1] + track[3] - end, track[2], end))
    else:
        thumb = (track[0] + start, track[1], length, track[3])
        ends = ((track[0], track[1], end, track[3]), (track[0] + track[2] - end, track[1], end, track[3]))
    return SBar(bar, track, thumb, ends, track_look, thumb_look)


def bars_of(scroll: CScroll, looks: Mapping[str, Mapping[str, SLook]], is_enabled: bool = True) -> list[SBar]:
    """The bars a box shows now (``looks``: each bar's background states by "vert" and "horz"), the vertical first."""
    found = []
    for bar, other in (("vert", "horz"), ("horz", "vert")):
        crossing = thickness_of(looks.get(other, {}), other) if scroll.is_shown(other) else 0.0
        shown = bar_of(scroll, bar, looks.get(bar, {}), crossing, is_enabled)
        if shown is not None:
            found.append(shown)
    return found


def due_after(entries: list[SPlaced], bars_of: Callable[[SNode], list[SBar]]) -> dict[int, list[tuple[SPlaced, SBar]]]:
    """Where a frame's bars are drawn: over the box's whole subtree [I], so after the last entry of it. The key is the
    position of the entry that follows it (``len(entries)``: the end of the frame)."""
    out: dict[int, list[tuple[SPlaced, SBar]]] = {}
    for index, entry in enumerate(entries):
        found = bars_of(entry.node)
        if not found:
            continue
        below = set(entry.node.walk())
        end = index + 1
        while end < len(entries) and entries[end].node in below:
            end += 1
        out.setdefault(end, []).extend((entry, bar) for bar in found)
    return out


def items(bar: SBar) -> list[SItem]:
    """The bar's quads in draw order: the track, then the thumb over it."""
    return backgrounds.tile_items(bar.track_look, bar.track) + backgrounds.tile_items(bar.thumb_look, bar.thumb)
