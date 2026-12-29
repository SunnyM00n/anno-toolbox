"""The play mode's state, without Qt: what the pointer and the keyboard pass to the widgets, what the interaction
components hold, which choices changed, and how long the animations of the shown files may play.

The functions take the session's state as arguments and return values; the controller (``uiedit.playmode``) keeps the
state and draws. A pointer is a ``(x, y)`` pair of the reference space, or None.
docs/apps/ui-editor.md, "Play mode".
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from . import animationrun, playinput, playstate
from .components import interactions

Point = tuple[float, float]


@dataclass
class SInput:
    """The input state of a play session that the values below are made from (the controller fills it)."""

    focus: playstate.Trail | None = None  # the keyboard's widget
    pressed: playstate.Trail | None = None  # the widget a press went to, until the release
    drag: playinput.SDrag | None = None
    press_values: dict = field(default_factory=dict)  # what the press held gives the widgets
    pulse: dict = field(default_factory=dict)  # events a key fired, held until the next key or press
    carry: interactions.SCarry | None = None
    session: interactions.SSession = field(default_factory=interactions.SSession)
    is_pad: bool = False
    down: tuple[frozenset, frozenset] = (frozenset(), frozenset())  # trails a left, a right press landed on


def drawn(frame) -> list:
    """What a frame draws, to tell whether a step of the animations' clock moved anything."""
    return (
        [(item.kind, item.matrix, item.size, item.alpha, item.color, item.picture, item.text) for item in frame.items]
        if frame
        else []
    )


def changed_choices(new: Mapping, old: Mapping) -> set:
    """The names whose choice differs between two sets, one that exists in only one of them included."""
    return {name for name in {*new, *old} if new.get(name) != old.get(name)}


def hits(frame, ctx, pointer: Point | None) -> list:
    """The widgets under the pointer, none without one."""
    return [] if pointer is None else playinput.under(frame, pointer[0], pointer[1], ctx)


def component_values(ctx, frame, pointer: Point | None, state: SInput) -> dict:
    """What the interaction components hold now: a ``Zoom`` under the pointer, the press's ``Close``, a drag's and the
    drop zones' flags, the pad cursor's state (pad mode). ``state`` has ``press_values``, ``pulse``, ``carry``,
    ``session``, ``is_pad`` and ``down`` (the controller's own record)."""
    found: dict = {trail: dict(values) for trail, values in state.press_values.items()}
    for trail, values in state.pulse.items():
        found.setdefault(trail, {}).update(values)
    sources = []
    if pointer is not None:
        under = hits(frame, ctx, pointer)
        sources.append(interactions.hovering(ctx, under, pointer))
        if state.carry is not None:
            sources.append(interactions.carry_values(ctx, frame, state.session, state.carry, under, pointer))
    if state.is_pad:
        sources.append(interactions.pad_values(ctx, frame, state.session))
    sources.append(interactions.buttons(ctx, frame, state.session, *state.down))
    for source in sources:
        for trail, values in source.items():
            found.setdefault(trail, {}).update(values)
    return found


def passing_values(ctx, frame, pointer: Point | None, state: SInput) -> dict:
    """The hover (and the press held) on what the pointer is over, the keyboard's widget and a wheel's segment, then
    the components' values. ``state`` adds ``focus``, ``pressed`` and ``drag`` to what ``component_values`` reads."""
    out: dict = {}
    for hit in hits(frame, ctx, pointer):
        values = playinput.hover_values(ctx, hit)
        if values:
            out[hit.trail] = values
    focused = playinput.by_trail(frame, state.focus) if state.focus is not None else None
    if focused is not None:
        out.setdefault(focused.trail, {}).update(playinput.hover_values(ctx, focused))
    if pointer is not None:
        wheel = playinput.wheel_focus(ctx, frame, pointer)
        if wheel is not None:
            out.setdefault(wheel[0].trail, {})[(playinput.FOCUSED,)] = wheel[1]
    if state.pressed is not None and state.pressed in out:
        held = playinput.by_trail(frame, state.pressed)
        if held is not None:
            out[state.pressed].update(playinput.press_values(ctx, held, False))
    if state.drag is not None and state.drag.kind == "draggable":  # its DragStarted while the drag lasts
        out.setdefault(state.drag.trail, {})[(playinput.DRAG_STARTED,)] = True
    for trail, values in component_values(ctx, frame, pointer, state).items():
        out.setdefault(trail, {}).update(values)
    return out


class CSpanCache:
    """How long the animations of the shown files may play (``animationrun.play_span``), kept per file; a file the
    frame placed is read once per frame."""

    def __init__(self) -> None:
        self.m_longest: dict[str, tuple[float, bool]] = {}
        self.m_keys: tuple[object, set[str]] = (None, set())
        self.m_has_timer = False

    def forget(self) -> None:
        """A file changed: every span is read again."""
        self.m_longest.clear()
        self.m_keys = (None, set())

    def longest(self, frame, files, ctx, own_key: str) -> float:
        """The longest play of the file ``own_key`` and the files ``frame`` placed; ``m_has_timer`` says whether one of
        them has a Timer. ``files`` is None before a game is open."""
        if self.m_keys[0] is not frame:
            self.m_keys = (frame, {span.key for span in playstate.walk_spans(frame.spans if frame is not None else ())})
        keys: set[str] = {own_key, *self.m_keys[1]}
        for key in keys - set(self.m_longest):
            root = files.root(key) if files is not None else None
            self.m_longest[key] = (0.0, False) if root is None or ctx is None else animationrun.play_span(ctx, root)
        self.m_has_timer = any(self.m_longest.get(k, (0.0, False))[1] for k in keys)
        return max((self.m_longest.get(k, (0.0, False))[0] for k in keys), default=0.0)


def pointer_of(position) -> Point | None:
    """A pointer position (anything with ``x()`` and ``y()``) as a pair; None stays None."""
    return None if position is None else (position.x(), position.y())


def keep_outcome(state: playstate.CPlayState, file: str, outcome: playinput.SOutcome, now: float) -> None:
    """Take what an input's outcome changed in the play state of ``file`` (kept values, scrolls, removals) and time
    the changes from ``now``."""
    before = state.entries(file)
    for trail, path, value in outcome.kept:
        state.keep(file, trail, path, value)
    for trail, first in outcome.scrolls:
        state.scroll(file, trail, first)
    for trail, shown in outcome.removals:
        state.remove(file, trail, shown)
    state.touch(file, before, state.entries(file), now)


def pass_values(state: playstate.CPlayState, file: str, passing: dict, now: float) -> None:
    """Take the hover values the input passes now and time the changes."""
    before = state.entries(file)
    state.m_passing = passing
    state.touch(file, before, state.entries(file), now)


def latest_change(state: playstate.CPlayState, file: str):
    """The time of the newest change in ``file``'s play state; None before any."""
    return max(state.m_since.get(file, {}).values(), default=None)


def clock_should_run(state: playstate.CPlayState, file: str, now: float, longest: float, still) -> bool:
    """Whether the animations' clock runs: a change's animation is still playing and it is not the one the clock
    last found standing still (``still``)."""
    return state.running(file, now, longest) and latest_change(state, file) != still


def is_still(is_tick: bool, has_timer: bool, result, before) -> bool:
    """Whether a step of the clock changed nothing (a replay ``result`` of ``(frame, items)`` or an error draws what
    ``before`` drew) with no Timer that may fire: the clock then stops until the next change."""
    return is_tick and not has_timer and not isinstance(result, Exception) and drawn(result[0]) == drawn(before)
