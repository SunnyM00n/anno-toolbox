"""A placing's animations, event tracks and Timers run through its bindings: what starts them, what their events fire
and the values they leave, for the design view and for Play mode (``animationclock`` keeps their time).

``opening(scope)`` runs what the file's opening starts to its end (the design view); ``CRun`` is what ``playstate``
drives with the input's starts. docs/apps/ui-editor.md "Animations, their events and Timers".
"""

from __future__ import annotations

import functools
from typing import Any, NamedTuple

from ..formats import phoenixedit
from ..infra.i18n import tr
from . import animationclock as clock
from . import animations, arrange, bindings, elements, gamedata, measured, operators
from .scopeinfo import component_default
from .scopevalues import ALPHA, ANIMATION, FADED, FIRES_DEPTH, truthy

VISIBLE = phoenixedit.BUILTIN["Visible"]
TOGGLE = "599c5545"  # EventToBoolChange
RISING, FALLING, CHANGED = "f8fa428f", "5b0e8ff5", "4c9ce34d"  # FalseToTrueChange, TrueToFalseChange, ValueChange
DESIGN_HORIZON_S = 10.0  # [I] the design view: what is due this long after the opening has happened
PLAY_SPAN_S = 30.0  # [I] the longest Play mode's clock runs after a change


class SAction(NamedTuple):
    """One action on the clock: ``kind`` "animation" (``key`` its GUID) or "timer" (``key``: (instance, component)),
    ``action`` one of ``animationclock.ACTIONS``."""

    kind: str
    key: Any  # by `kind`
    action: int


def _timers(scope) -> dict:
    """The Timer components a file's bindings can reach, by the instance they are on (None: the widget's own)."""
    found = {}
    own = arrange.components(scope.m_root).get(clock.TIMER)
    if own is not None:
        found[None] = own
    for guid, node in scope.m_children.items():
        component = arrange.components(node).get(clock.TIMER)
        if component is not None:
            found[guid] = component
    return found


def _is_hidden_value(end: bindings.SEnd, value) -> bool:
    """Whether a track's value hides what it drives: an alpha of 0, or ``Visible`` off."""
    if end.ids == [VISIBLE]:
        return not truthy(value)
    return end.ids == [ALPHA] and isinstance(value, (int, float)) and value < FADED


def _is_close(first, second) -> bool:
    """Whether two track or stored values are the same number or vector."""
    one = first if isinstance(first, (tuple, list)) else (first,)
    two = second if isinstance(second, (tuple, list)) else (second,)
    return len(one) == len(two) and all(
        isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) < 1e-4
        for a, b in zip(one, two, strict=True)
    )


class CRun:
    """One scope's animations and Timers played (``act`` for what starts them, then ``play``). ``is_design``: a value
    that hides is not written where an animation that never ran shows it again (a game event is still to come).
    ``is_looping`` False: loops run through once (``animationclock.CClock``)."""

    def __init__(self, scope, is_design: bool = False, is_looping: bool = True) -> None:
        self.m_scope, self.m_is_design = scope, is_design
        self.m_graph = scope.m_graph
        self.m_timers = _timers(scope)
        found = animations.read(scope.m_root)
        self.m_clock = clock.CClock(found, self._react, self._timer_values, is_looping and not is_design)
        self.m_alpha: set[str] = set()  # the instances whose alpha an animation's value settled
        self._m_touched: set[tuple] = set()  # what the run changed: what reads it runs again

    def timer_of(self, end: bindings.SEnd) -> tuple | None:
        """(key, the property id) where an end names a Timer's action, event or value, else None."""
        if end.kind != "path" or len(end.ids) < 2:
            return None
        target = None if end.mode == bindings.SELF else self.m_scope.target_of(end)
        if end.mode != bindings.SELF and target is None:
            return None
        component = self.m_timers.get(target)
        if component != end.ids[-2] or len(end.ids) != 2:
            return None
        return (target, component), end.ids[-1]

    def action_of(self, end: bindings.SEnd) -> SAction | None:
        """What a target end starts or holds: an animation's action or a Timer's."""
        if end.mode == ANIMATION and end.steps and end.ids and end.ids[-1] in clock.ACTIONS:
            return SAction("animation", end.steps[-1][1], end.ids[-1])
        found = self.timer_of(end)
        if found is not None and found[1] in clock.TIMER_ACTIONS:
            return SAction("timer", found[0], clock.TIMER_ACTIONS[found[1]])
        return None

    def act(self, action: SAction) -> None:
        """Take the action on the clock."""
        (self.m_clock.act if action.kind == "animation" else self.m_clock.act_timer)(action.key, action.action)

    def _timer_values(self, key) -> tuple[float, int]:
        """A Timer's interval and execution count: what the bindings write, else the instance's, else the default."""
        target, component = key
        scope = self.m_scope
        node = scope.m_root if target is None else scope.m_children[target]
        stored = scope.m_ctx.values(node)
        out = []
        for uid, fallback in ((clock.TIMER_INTERVAL, 1.0), (clock.TIMER_COUNT, 1)):
            path = (component, uid)
            value = scope.m_writes.get(target, {}).get(path, stored.get(path))
            value = component_default(scope.m_ctx, node, path) if value is None else value
            out.append(value if isinstance(value, (int, float)) else fallback)
        return float(out[0]), int(out[1])

    # events

    def _identity(self, end: bindings.SEnd) -> clock.SClockEvent | None:
        """The event a source end listens to."""
        if end.mode == ANIMATION and end.steps and end.ids and end.ids[-1] in clock.EVENTS:
            return clock.SClockEvent("animation", end.steps[-1][1], end.ids[-1])
        found = self.timer_of(end)
        if found is not None:
            return clock.SClockEvent("timer", found[0], found[1])
        return None

    def _react(self, event: clock.SClockEvent) -> None:
        if event.kind == "track":
            self._track(event.key)
            return
        if event.kind == "begin":  # its first keys apply as it starts
            self._write_values(self.m_clock.sample(event.key, self.m_clock.m_now_s))
            return
        is_held = event.kind == "animation" and event.event in (clock.STOPPED, clock.PAUSED)
        if is_held and event.key in self.m_clock.m_playing:
            self._write_values(self.m_clock.sample(event.key, self.m_clock.m_now_s))  # what it holds from now on
        self._fire(lambda end: self._identity(end) == event)

    def _track(self, index: int) -> None:
        """An event or action track's key: its action taken, or its event fired for the bindings that read it."""
        if index >= len(self.m_graph.ends):
            return
        end = self.m_graph.ends[index]
        action = self.action_of(end)
        if action is not None:
            self.act(action)
            return
        self._write(end, True)
        same = (end.kind, end.mode, end.instance, tuple(end.ids))
        self._fire(lambda source: (source.kind, source.mode, source.instance, tuple(source.ids)) == same)

    def _fire(self, is_event) -> None:
        """Run the bindings with a source the event names, that source reading true."""
        for binding in self.m_graph.bindings:
            if not any(is_event(source) for source in binding.sources):
                continue
            values = [
                True if is_event(source) else self.m_scope.m_ctx.resolved(self.m_scope.read(source))
                for source in binding.sources
            ]
            if binding.operator == TOGGLE:
                for target in binding.targets:
                    self._write(target, not truthy(self.m_scope.read(target)))
                continue
            for target, value in zip(binding.targets, operators.evaluate(binding.operator, values) or [], strict=False):
                self._apply(target, value)

    def _apply(self, target: bindings.SEnd, value) -> None:
        action = self.action_of(target)
        if action is None:
            self._write(target, value)
        elif truthy(value):
            self.act(action)

    def _write(self, end: bindings.SEnd, value) -> None:
        """Write what an event or a track gives, then take the actions a changed flag starts."""
        changed = self.m_scope.write_tracked(end, value)
        self._m_touched.update(changed)
        for dep in changed:
            for i in self.m_scope.bindings_reading(dep):
                self._follow(self.m_graph.bindings[i])

    def _follow(self, binding: bindings.SBinding) -> None:
        """A binding that starts something from a value a run changed: an edge operator by its rule, else a true
        output. Bindings on an event are fired by the event itself."""
        if any(self._identity(source) is not None for source in binding.sources):
            return
        for i, target in enumerate(binding.targets):
            action = self.action_of(target)
            if action is None:
                continue
            values = [self.m_scope.read(source) for source in binding.sources]
            if binding.operator in (RISING, CHANGED):
                fires = binding.operator == CHANGED or truthy(values[0])
            elif binding.operator == FALLING:
                fires = not truthy(values[0])
            else:
                outs = operators.evaluate(binding.operator, values) or []
                fires = i < len(outs) and truthy(outs[i])
            if fires:
                self.act(action)

    def _unstarted_tracks_driving(self, end: bindings.SEnd):
        """(animation, track, the end it drives) for each value track of a not yet started animation that drives what
        ``end`` names (any field of it)."""
        same = (end.instance, tuple(end.ids))
        for guid, animation in self.m_clock.m_animations.items():
            if guid in self.m_clock.m_playing:
                continue
            for track in animation.tracks:
                if track.is_event or not track.keys or track.end >= len(self.m_graph.ends):
                    continue
                driven = self.m_graph.ends[track.end]
                if (driven.instance, tuple(driven.ids)) == same:
                    yield animation, track, driven

    def _is_shown_later(self, end: bindings.SEnd) -> bool:
        """Whether an animation that was not started drives what ``end`` names to a value that shows it."""
        return any(
            not _is_hidden_value(driven, track.value_at(animation.seconds))
            for animation, track, driven in self._unstarted_tracks_driving(end)
        )

    def _is_undone_later(self, end: bindings.SEnd, value) -> bool:
        """Whether ``value`` is the starting pose of an animation that was not started and that ends at what the widget
        stores: a reset the game follows by starting it (a panel's ``Anim_In``) [I], measured from one scene."""
        node = self.m_scope.m_children.get(end.instance)
        if node is None or len(end.ids) != 1 or not measured.value("layout.reset_before_its_animation_skipped"):
            return False
        stored = self.m_scope.stored_value(node, tuple(end.ids))
        if end.field != 1:
            axis = end.field - 2
            stored = stored[axis] if isinstance(stored, (tuple, list)) and 0 <= axis < len(stored) else None
        for animation, track, driven in self._unstarted_tracks_driving(end):
            if driven.field != end.field:
                continue
            first, last = track.value_at(0.0), track.value_at(animation.seconds)
            if _is_close(value, first) and _is_close(stored, last) and not _is_close(first, last):
                return True
        return False

    def _write_values(self, values: list) -> None:
        """An animation's values written into the instances its tracks drive."""
        for index, value in values:
            if index >= len(self.m_graph.ends):
                continue
            end = self.m_graph.ends[index]
            if self.m_is_design and (
                (_is_hidden_value(end, value) and self._is_shown_later(end)) or self._is_undone_later(end, value)
            ):
                continue
            self._m_touched.update(self.m_scope.write_tracked(end, value))
            if end.kind == "path" and end.ids == [ALPHA] and end.instance:
                self.m_alpha.add(end.instance)

    def play(self, until_s: float | None = None) -> bool:
        """Play the started things up to ``until_s`` (None: to their end), write the values and run the bindings that
        read what changed. True where anything happened. A run the event limit cut off is noted on the scope, for the
        placed frame's notes."""
        if self.m_clock.run(until_s):
            self.m_scope.m_notes.append(tr("ui.animation_events_cut_off", n=clock.MAX_EVENTS, name=self.m_scope.m_key))
        for guid in self.m_clock.unfinished():
            self._write_values(self.m_clock.sample(guid, self.m_clock.m_now_s))
        self.m_scope.m_run_alpha |= self.m_alpha
        self.m_scope.rerun(self._m_touched)
        return bool(self.m_clock.m_playing or self.m_clock.m_timers)


@functools.lru_cache(maxsize=1)
def _shipped_names() -> gamedata.CFieldTable:
    """117's field names as the package ships them: the show event is the engine's, with or without game data."""
    return gamedata.CFieldTable.load(None, game="anno117")


def _shows(scope, binding: bindings.SBinding) -> bool:
    """Whether the scene's show event starts the binding: a source is a field of its animation object named
    ``Show...`` (``ShowSingle``)."""
    return any(
        source.kind == "path"
        and len(source.ids) > 1
        and (gamedata.field_name(scope.m_ctx, source.ids[-1]) or _shipped_names().name(source.ids[-1])).startswith(
            "Show"
        )
        for source in binding.sources
    )


def opening(scope) -> bool:
    """In the design view, what the file's opening starts (``AddedToScene``, a flag that is on, the scene's show
    event), run with everything its events then start: the file as it stands once open (layout.md "Values the game
    gives at run time"). True where anything ran."""
    if not scope.m_graph.bindings:
        return False
    run = None
    for binding in scope.m_graph.bindings:
        for target in binding.targets:
            if not (target.mode == ANIMATION or len(target.ids) == 2):
                continue
            run = run or CRun(scope, is_design=True)
            action = run.action_of(target)
            if action is None:
                continue
            is_opened = binding.operator != RISING and scope.m_opening.fires(
                binding, FIRES_DEPTH
            )  # [I] no made-up flag edges
            if is_opened or (action.action == clock.START and _shows(scope, binding)):
                run.act(action)
    if run is None or not (run.m_clock.m_playing or run.m_clock.m_timers):
        return False
    return run.play(DESIGN_HORIZON_S)


class SCall(NamedTuple):
    """What a call the engine raises on a scene (``ShowSingle``, ``HideSingle``) makes the file do: ``animation`` the
    longest animation it starts (GUID and seconds, None when it starts none), ``is_bound`` whether anything in the file
    reacts to it and ``is_answered`` whether the file then writes the call's answer (``ShowCompleted``,
    ``HideCompleted``): from the end of a started animation, or at once."""

    name: str
    animation: tuple[str, float] | None
    is_bound: bool
    is_answered: bool


SHOW, HIDE = "ShowSingle", "HideSingle"
ANSWERS = {SHOW: "ShowCompleted", HIDE: "HideCompleted"}


def read_call(root: dict, call: str) -> SCall:
    """What the call ``call`` (``SHOW`` or ``HIDE``) starts in the file ``root`` and whether the file answers it. A
    hide that never answers leaves the scene on screen for good (docs/ui/2070-transitions.md, the check's rule 11)."""
    names = _shipped_names()
    by_guid = {item.guid: item for item in animations.read(root)}
    graph = bindings.read(root)

    def named(end: bindings.SEnd, wanted: str) -> bool:
        return end.kind == "path" and len(end.ids) > 1 and names.name(end.ids[-1]) == wanted

    started: dict[str, float] = {}
    is_bound = False
    for binding in graph.bindings:
        if not any(named(source, call) for source in binding.sources):
            continue
        is_bound = True
        for target in binding.targets:
            animation = by_guid.get(target.steps[-1][1]) if target.mode == ANIMATION and target.steps else None
            if (
                animation is not None
                and animation.guid is not None
                and target.ids[-1:] == [phoenixedit.BUILTIN_ANIMATION["Start"]]
            ):
                started[animation.guid] = animation.seconds
    ends = set(started)
    answered = any(
        any(named(target, ANSWERS[call]) for target in binding.targets)
        and any(
            named(source, call)  # answered at once (the echo)
            or (
                source.mode == ANIMATION
                and source.ids[-1:] == [phoenixedit.BUILTIN_ANIMATION["Completed"]]
                and source.steps
                and source.steps[-1][1] in ends
            )
            for source in binding.sources
        )
        for binding in graph.bindings
    )
    longest = max(started.items(), key=lambda item: item[1], default=None)
    return SCall(call, longest, is_bound, answered)


def play_span(ctx, root: dict) -> tuple[float, bool]:
    """How long Play mode's clock may have to run for a file: its animations one after another (a chain) and its
    finite Timers, at most ``PLAY_SPAN_S``; and whether it has a Timer (nothing moves while one waits)."""
    seconds = sum(animation.seconds for animation in animations.read(root))
    has_timer = False
    holders = [element.node for element in elements.tree(root).walk()]
    for node in holders:
        component = arrange.components(node).get(clock.TIMER)
        if component is None:
            continue
        has_timer = True
        stored = ctx.values(node)
        interval, executions = (
            stored.get((component, uid), component_default(ctx, node, (component, uid)))
            for uid in (clock.TIMER_INTERVAL, clock.TIMER_COUNT)
        )
        if isinstance(interval, (int, float)):
            seconds += float(interval) * max(1, executions if isinstance(executions, int) else 1)
    return min(seconds, PLAY_SPAN_S), has_timer


def is_event_input(scope, uid: int) -> bool:
    """Whether an own property is an event or action the placing file has fired into this one."""
    kinds = (phoenixedit.PROPERTY_TYPES["event"], phoenixedit.PROPERTY_TYPES["action"])
    return scope.m_inputs.get(uid) is True and scope.m_own_info.get(uid, {}).get("type") in kinds
