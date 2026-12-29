"""The keyboard's and the pad's focus over a placed frame: the widgets that take it, where a direction, Tab or
Shift+Tab moves it, and the flags and events a move gives the widgets (docs/ui/117/input.md "Keyboard focus").

``candidates(ctx, frame)`` lists the widgets that take the focus (``SFocusable``); ``move(candidates, current, step)``
finds the next one; ``change(ctx, frame, old, new)`` is what Play mode keeps for a move; ``route(key)`` turns a key or
a pad button into a step. It runs on what the layout left (``layout.SFrame.hits``), as ``playinput`` does.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..formats import phoenixfields
from . import playinput
from .layout import apply
from .library import template_properties
from .playstate import SHit, Trail

FOCUS, FOCUS_GROUP, NAVIGATION = "9c262e49", "4c573242", "d58344b7"  # the game's Focus, FocusGroup, its pad config
# the game's Focus component (components.md "Focus")
GAME_FOCUSABLE, PRIORITY, AUTOMATIC = 0x7F48A2ED, 0x7E2B6A51, 0x7F9A95AD
IS_FOCUSED, IS_CHILD_FOCUSED = 0x75A09F6B, 0x70E83136
RECEIVED, LOST, CHILD_CHANGED = 0x73E4F1C7, 0x7DE8796D, 0x7375D812
GAME_DIRECTIONS = {"up": 0x7F3AC02F, "down": 0x7BB25A0A, "left": 0x76BA367C, "right": 0x7A2959B6,
                   "up_left": 0x7BAF21C7, "up_right": 0x73B78E3E, "down_left": 0x7E6CE63E, "down_right": 0x7D45AFB4}  # fmt: skip
BLOCK_OUTGOING = 0x7EC74397  # FocusGroup's BlockOutgoingEvents (default true)
DPAD_NAVIGATION = 0x743FD88D  # FocusNavigationConfig's DpadNavigationEnabled
# a widget type's own focus properties by name: each interactive type repeats InteractiveWidget's under its own ids
TYPE_DIRECTIONS = {"up": "NeighborUp", "down": "NeighborDown", "left": "NeighborLeft", "right": "NeighborRight",
                   "next": "NeighborNext", "previous": "NeighborPrevious"}  # fmt: skip
_SIDE = math.sqrt(0.5)
VECTORS = {"up": (0.0, -1.0), "down": (0.0, 1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0),
           "up_left": (-_SIDE, -_SIDE), "up_right": (_SIDE, -_SIDE), "down_left": (-_SIDE, _SIDE),
           "down_right": (_SIDE, _SIDE)}  # fmt: skip
ORDER_STEPS = ("next", "previous")
# a key (Qt's name) or a pad button (the editor's PadButton names) -> the step it makes (input.md "Keyboard focus")
KEYS = {"Tab": "next", "Shift+Tab": "previous", "Backtab": "previous", "Up": "up", "Down": "down", "Left": "left",
        "Right": "right", "DpadUp": "up", "DpadDown": "down", "DpadLeft": "left", "DpadRight": "right"}  # fmt: skip
PAD_KEYS = {"DpadUp", "DpadDown", "DpadLeft", "DpadRight"}
PRESS_KEYS = {"Enter", "Return", "NumPadEnter", "Space", "Accept", "Button1"}  # ButtonInput's defaults, the pad's
DISTANCE_ACROSS = 2.0  # the walk by distance weighs the distance across the way twice (as the pad's walk) [I]


@dataclass(frozen=True)
class SFocusable:
    """A widget that takes the focus: its hit, its ``priority`` (the game's Focus), the neighbours its data names
    (step, instance GUID), whether a step without one goes to the nearest widget that way, and the trail of the
    focus group that keeps the focus inside (None: the whole frame)."""

    hit: SHit
    priority: int = 0
    neighbours: tuple[tuple[str, str], ...] = ()
    is_by_distance: bool = True
    group: Trail | None = None


@dataclass(frozen=True)
class SFocusData:
    """What one widget's data says of the focus (``focus_data``): taken or not, and the values ``SFocusable`` holds."""

    is_focusable: bool
    priority: int = 0
    neighbours: tuple[tuple[str, str], ...] = ()
    is_by_distance: bool = True


# the widgets' data

_g_type_names: dict[str, dict[str, int]] = {}  # a widget file's GUID -> its type chain's property names -> ids


def forget() -> None:
    """Drop the type properties read so far (an edit may have changed a widget type)."""
    _g_type_names.clear()


def type_names(ctx, hit: SHit) -> dict[str, int]:
    """The properties of the widget type of the file an instance places, by name, through the types it extends."""
    element = hit.element  # an ``elements.SElement`` (the hit keeps it as an object)
    template = getattr(element, "template", None) if getattr(element, "kind", None) == "container" else None
    if not template:
        return {}
    if template not in _g_type_names:
        if len(_g_type_names) > 20_000:
            _g_type_names.clear()
        _g_type_names[template] = _type_chain_names(ctx.m_files, ctx.m_files.root(template))
    return _g_type_names[template]


def _type_chain_names(files, root: dict | None) -> dict[str, int]:
    out: dict[str, int] = {}
    seen: set[str] = set()
    widget_type = phoenixfields.get(root, "WidgetType") if root is not None else None
    while widget_type and widget_type not in seen:
        seen.add(widget_type)
        type_root = files.root(widget_type)
        if type_root is None:
            break
        for uid, (name, _kind) in template_properties(type_root).items():
            out.setdefault(name, uid)  # the type's own id first: a derived type repeats a base's name
        widget_type = phoenixfields.get(type_root, "ParentWidgetType")
    return out


def _named(value) -> str | None:
    """A sibling reference's instance GUID, None for an empty one."""
    return value if isinstance(value, str) and value.strip("0-") else None


def focus_data(ctx, hit: SHit) -> SFocusData:
    """Whether a widget takes the focus and how it moves on: the game's Focus component first, then its widget
    type's focus properties, else a widget that takes a press (today's rule for files without either) [I]."""
    values, game = hit.values, playinput.comps(ctx, hit).get(FOCUS)
    typed = type_names(ctx, hit)
    neighbours = []
    if game is not None:
        neighbours += [
            (step, found) for step, uid in GAME_DIRECTIONS.items() if (found := _named(values.get((game, uid))))
        ]
    neighbours += [(step, found) for step, name in TYPE_DIRECTIONS.items()
                   if name in typed and (found := _named(values.get((typed[name],))))]  # fmt: skip
    if game is not None:
        return SFocusData(
            bool(values.get((game, GAME_FOCUSABLE), True)),
            int(values.get((game, PRIORITY), 0) or 0),
            tuple(neighbours),
            bool(values.get((game, AUTOMATIC), True)),
        )
    if "Focusable" in typed:
        is_enabled = bool(values.get((typed["Enabled"],), True)) if "Enabled" in typed else True
        by_distance = typed.get("UseNavigationByDistance")
        return SFocusData(
            bool(values.get((typed["Focusable"],), True)) and is_enabled,
            0,
            tuple(neighbours),
            bool(values.get((by_distance,), True)) if by_distance is not None else True,
        )
    return SFocusData(bool(playinput.kinds(ctx, hit) & set(playinput.PRESSABLE)), 0, tuple(neighbours))


def _blocks(ctx, hit: SHit) -> bool:
    group = playinput.comps(ctx, hit).get(FOCUS_GROUP)
    return group is not None and bool(hit.values.get((group, BLOCK_OUTGOING), True))


def candidates(ctx, frame) -> list[SFocusable]:
    """The widgets that take the focus, in drawing order, one per trail, each with its focus group."""
    hits: dict[Trail, SHit] = {}
    for hit in frame.hits if frame is not None else ():
        hits.setdefault(hit.trail, hit)
    groups = {trail for trail, hit in hits.items() if _blocks(ctx, hit)}
    out = []
    for trail, hit in hits.items():
        data = focus_data(ctx, hit) if hit.size[0] > 0 and hit.size[1] > 0 else None
        if data is None or not data.is_focusable:
            continue
        group = max((other for other in groups if _below(trail, other)), key=len, default=None)
        out.append(SFocusable(hit, data.priority, data.neighbours, data.is_by_distance, group))
    return out


def _below(trail: Trail, top: Trail) -> bool:
    return len(trail) > len(top) and trail[: len(top)] == top


# the walk


def initial(found: list[SFocusable]) -> SFocusable | None:
    """The widget that takes the focus first: the highest ``Priority``, the first drawn among equal ones [I]."""
    return max(found, key=lambda candidate: candidate.priority, default=None)


def move(found: list[SFocusable], current: Trail | None, step: str) -> SFocusable | None:
    """The widget the focus goes to from ``current`` by ``step`` (a direction, ``next`` or ``previous``): the
    neighbour the data names, else the next in drawing order for Tab, else the nearest that way where the widget
    allows it; within the focus group that holds ``current``. None: the focus stays."""
    by_trail = {candidate.hit.trail: candidate for candidate in found}
    here = by_trail.get(current) if current is not None else None
    if here is None:
        return initial(found)
    pool = [candidate for candidate in found if candidate.group == here.group]
    named = dict(here.neighbours).get(step)
    if named is not None:
        target = by_trail.get((*here.hit.trail[:-1], (named, here.hit.trail[-1][1])))
        if target is not None and target.group == here.group:
            return target
    if step in ORDER_STEPS:
        index = pool.index(here)
        return pool[(index + (1 if step == "next" else -1)) % len(pool)] if len(pool) > 1 else None
    if step not in VECTORS or not here.is_by_distance:
        return None
    return nearest(here, pool, VECTORS[step])


def nearest(here: SFocusable, pool: list[SFocusable], way: tuple[float, float]) -> SFocusable | None:
    """The widget nearest ``here`` along ``way``: the distance along it plus twice the distance across it."""
    centre_x, centre_y = _centre(here.hit)
    best, score = None, math.inf
    for candidate in pool:
        if candidate is here:
            continue
        x, y = _centre(candidate.hit)
        along = (x - centre_x) * way[0] + (y - centre_y) * way[1]
        across = abs((x - centre_x) * way[1] - (y - centre_y) * way[0])
        if along > 0.5 and along + DISTANCE_ACROSS * across < score:
            best, score = candidate, along + DISTANCE_ACROSS * across
    return best


def _centre(hit: SHit) -> tuple[float, float]:
    return apply(hit.matrix, hit.size[0] / 2, hit.size[1] / 2)


def route(key: str, dpad_navigation_enabled: bool = True) -> str:
    """The step a key or a pad button makes (``KEYS``), "press" for one that presses the focused widget, "" else;
    ``dpad_navigation_enabled`` False: the D-pad does not move the focus (a FocusNavigationConfig says so)."""
    if key in PRESS_KEYS:
        return "press"
    if key in PAD_KEYS and not dpad_navigation_enabled:
        return ""
    return KEYS.get(key, "")


def is_dpad_navigating(ctx, frame) -> bool:
    """Whether the D-pad moves the focus: off where a shown FocusNavigationConfig switches it off [I: the last wins]."""
    is_found = True
    for hit in frame.hits if frame is not None else ():
        config = playinput.comps(ctx, hit).get(NAVIGATION)
        if config is not None:
            is_found = bool(hit.values.get((config, DPAD_NAVIGATION), True))
    return is_found


# what a move gives the widgets


def change(ctx, frame, old: Trail | None, new: Trail | None) -> list[tuple[Trail, tuple, object]]:
    """What Play mode keeps when the focus moves from ``old`` to ``new``: (trail, path, value). The widget's flags
    (the game's ``IsFocused``, a type's ``Focused``), its events held as flags while the focus stays (``FocusReceived``
    and ``FocusLost``, ``OnGotFocus`` and ``OnLostFocus``) [I], and its ancestors' ``IsChildFocused`` /
    ``ChildFocused`` with their events."""
    if old == new:
        return []
    out: list[tuple[Trail, tuple, object]] = []
    for trail, has_focus in ((old, False), (new, True)):
        hit = playinput.by_trail(frame, trail) if trail is not None else None
        if hit is not None:
            out += _own(ctx, hit, has_focus)
    above_new = _ancestors(frame, new)
    above_old = _ancestors(frame, old)
    for hit in above_old:
        if hit.trail not in {above.trail for above in above_new}:
            out += _parent(ctx, hit, False)
    for hit in above_new:
        if hit.trail not in {above.trail for above in above_old}:
            out += _parent(ctx, hit, True)
    return out


def _ancestors(frame, trail: Trail | None) -> list[SHit]:
    if trail is None:
        return []
    found = (playinput.by_trail(frame, trail[:length]) for length in range(1, len(trail)))
    return [hit for hit in found if hit is not None]


def _own(ctx, hit: SHit, has_focus: bool) -> list[tuple[Trail, tuple, object]]:
    out = []
    game = playinput.comps(ctx, hit).get(FOCUS)
    if game is not None:
        out += [((game, IS_FOCUSED), has_focus), ((game, RECEIVED), has_focus), ((game, LOST), not has_focus)]
    typed = type_names(ctx, hit)
    for name, value in (("Focused", has_focus), ("OnGotFocus", has_focus), ("OnLostFocus", not has_focus)):
        if name in typed:
            out.append(((typed[name],), value))
    return [(hit.trail, path, value) for path, value in out]


def _parent(ctx, hit: SHit, has_child_focus: bool) -> list[tuple[Trail, tuple, object]]:
    out = []
    game = playinput.comps(ctx, hit).get(FOCUS)
    if game is not None:
        out += [((game, IS_CHILD_FOCUSED), has_child_focus), ((game, CHILD_CHANGED), True)]
    typed = type_names(ctx, hit)
    for name, value in (("ChildFocused", has_child_focus), ("OnEnterFocus", has_child_focus),
                        ("OnLeaveFocus", not has_child_focus)):  # fmt: skip
        if name in typed:
            out.append(((typed[name],), value))
    return [(hit.trail, path, value) for path, value in out]
