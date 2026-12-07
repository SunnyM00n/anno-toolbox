"""The time a file's animations and Timers keep: what each action does to them, the events they and the event
tracks give, in time order, and the values the animations hold at a time.

``CClock(found, react)`` is the entry: ``act`` takes an action, ``run`` plays what is due, ``sample`` and ``values``
read; ``react(event)`` says what an event starts (``animationrun``, ``motionseries``). The rules are the game's
(docs/ui-editor.md "Animations, their events and Timers").
"""

from __future__ import annotations

import heapq
from collections.abc import Callable
from dataclasses import dataclass
from itertools import count
from typing import Any, NamedTuple

from ..formats import phoenixedit
from .animations import SAnimation

# an animation's built-in actions and events
START, STOP, PAUSE, RESUME = (phoenixedit.BUILTIN_ANIMATION[name] for name in ("Start", "Stop", "Pause", "Resume"))
STARTED, STOPPED, PAUSED, RESUMED, COMPLETED = (
    phoenixedit.BUILTIN_ANIMATION[name] for name in ("Started", "Stopped", "Paused", "Resumed", "Completed")
)
ACTIONS = (START, STOP, PAUSE, RESUME)
EVENTS = (STARTED, STOPPED, PAUSED, RESUMED, COMPLETED)
# the Timer component, by its template GUID's first part, with its actions, events and values (components.md)
TIMER = "e06a13a2"
TIMER_START, TIMER_STOP, TIMER_PAUSE, TIMER_RESUME = 0x7EE9FA6B, 0x72E303CC, 0x76648784, 0x71EAB007
TIMER_STARTED, TIMER_STOPPED, TIMER_PAUSED = 0x7BC990D4, 0x714114AC, 0x716984BA
TIMER_RESUMED, TIMER_COMPLETED, TIMER_FIRE = 0x7D7A239A, 0x73E8FD31, 0x7090AF11
TIMER_COUNT, TIMER_INTERVAL = 0x7A85B843, 0x79FC6990
TIMER_ACTIONS = {TIMER_START: START, TIMER_STOP: STOP, TIMER_PAUSE: PAUSE, TIMER_RESUME: RESUME}
MAX_EVENTS = 400  # [I] a chain that feeds itself ends here


class SClockEvent(NamedTuple):
    """An event the clock gives. ``kind`` "animation" (``key`` its GUID) and "timer" (``key``: the Timer's) carry the
    ``event`` id; "track" (``key``: the end index of an event track's key) and "begin" (``key``: the GUID, its first
    keys are due) carry none."""

    kind: str
    key: Any  # by `kind`
    event: int | None = None


class _SQueued(NamedTuple):
    """What waits on the clock, due in this order; ``version`` voids it once its player was stopped or paused."""

    at_s: float
    order: int  # unique, so that nothing behind it is ever compared
    kind: str  # "event", "track", "complete" or "fire"
    key: Any  # by `kind`
    extra: Any  # an "event"'s SClockEvent, a "track"'s end index
    version: int


@dataclass
class SPlaying:
    """One animation or Timer that was started: when, for how long, and where it stands (``held_at`` None: it runs)."""

    start_s: float
    seconds: float
    order: int
    version: int
    held_at: float | None = None  # its own time once stopped, completed or paused
    is_paused: bool = False
    fires: int = 1  # a Timer's OnFire count still to come (below 0: endless)

    def local(self, now_s: float) -> float:
        """The time it has played at ``now_s``, at most its length."""
        if self.held_at is not None:
            return self.held_at
        return min(self.seconds, max(0.0, now_s - self.start_s))


class CClock:
    """A file's animations (``found``) and Timers played from time 0. ``react(event)`` is called for each event as its
    time comes, with an ``SClockEvent``; ``timer_values(key)`` gives a Timer's (interval in seconds, execution
    count). ``is_looping`` False: what has run through once is not started again and an endless Timer fires once, so
    that a design view's run ends (the game's loops are bindings that start an animation when it completes)."""

    def __init__(self, found: list[SAnimation], react: Callable[[SClockEvent], None],
                 timer_values: Callable[[object], tuple[float, int]] = lambda _key: (0.0, 0),
                 is_looping: bool = True) -> None:  # fmt: skip
        self.m_animations = {animation.guid: animation for animation in found}
        self.m_react, self.m_timer_values, self.m_is_looping = react, timer_values, is_looping
        self.m_playing: dict[str, SPlaying] = {}
        self.m_timers: dict[object, SPlaying] = {}
        self.m_completed: set = set()  # what has run through once
        self.m_now_s = 0.0
        self._m_queue: list[_SQueued] = []
        self._m_order = count()

    def _later(self, at_s: float, kind: str, key, extra=None, version: int = 0) -> None:
        heapq.heappush(self._m_queue, _SQueued(at_s, next(self._m_order), kind, key, extra, version))

    def _event(self, event: SClockEvent) -> None:
        self._later(self.m_now_s, "event", None, event)

    def act(self, guid: str, action: int) -> None:
        """An animation action taken now: ``Start`` (from 0, also while it plays), ``Stop`` (it holds its values),
        ``Pause`` or ``Resume``."""
        animation = self.m_animations.get(guid)
        if animation is None:
            return
        if action == START:
            if not self.m_is_looping and guid in self.m_completed:
                return
            playing = SPlaying(self.m_now_s, animation.seconds, next(self._m_order), next(self._m_order))
            self.m_playing[guid] = playing
            self._event(SClockEvent("animation", guid, STARTED))
            self._event(SClockEvent("begin", guid))
            for track in animation.tracks:
                for key in track.keys if track.is_event else ():
                    self._later(self.m_now_s + key.time, "track", guid, track.end, playing.version)
            self._later(self.m_now_s + animation.seconds, "complete", guid, None, playing.version)
            return
        playing = self.m_playing.get(guid)
        if action == STOP:
            if playing is not None:
                self._freeze(playing, False)
            self._event(SClockEvent("animation", guid, STOPPED))
        elif action == PAUSE:
            if playing is not None and playing.held_at is None:
                self._freeze(playing, True)
            self._event(SClockEvent("animation", guid, PAUSED))
        elif action == RESUME:
            if playing is not None and playing.is_paused:
                self._thaw(playing, guid, "animation")
            self._event(SClockEvent("animation", guid, RESUMED))

    def act_timer(self, key, action: int) -> None:
        """A Timer action taken now (``START`` ... as for an animation; ``TIMER_ACTIONS`` maps the component's)."""
        playing = self.m_timers.get(key)
        if action == START:
            if not self.m_is_looping and key in self.m_completed:
                return
            interval_s, executions = self.m_timer_values(key)  # copied at the start
            if executions == 0:
                return
            playing = SPlaying(self.m_now_s, max(0.0, interval_s), next(self._m_order), next(self._m_order))
            playing.fires = executions
            self.m_timers[key] = playing
            self._event(SClockEvent("timer", key, TIMER_STARTED))
            if playing.seconds > 0:  # an interval of 0 never elapses
                self._later(self.m_now_s + playing.seconds, "fire", key, None, playing.version)
        elif action == STOP:
            if playing is not None:
                self._freeze(playing, False)
            self._event(SClockEvent("timer", key, TIMER_STOPPED))
        elif action == PAUSE and playing is not None and playing.held_at is None:
            self._freeze(playing, True)
            self._event(SClockEvent("timer", key, TIMER_PAUSED))
        elif action == RESUME and playing is not None and playing.is_paused:
            self._thaw(playing, key, "timer")
            self._event(SClockEvent("timer", key, TIMER_RESUMED))

    def _freeze(self, playing: SPlaying, is_paused: bool) -> None:
        playing.held_at, playing.is_paused = playing.local(self.m_now_s), is_paused
        playing.version = next(self._m_order)  # what was queued for it is void

    def _thaw(self, playing: SPlaying, key, kind: str) -> None:
        """A paused one runs on from where it stood."""
        playing.start_s, playing.held_at, playing.is_paused = self.m_now_s - (playing.held_at or 0.0), None, False
        playing.version = next(self._m_order)
        end_s = playing.start_s + playing.seconds
        if kind == "timer":
            if playing.seconds > 0:
                self._later(end_s, "fire", key, None, playing.version)
            return
        for track in self.m_animations[key].tracks:
            for track_key in track.keys if track.is_event else ():
                if playing.start_s + track_key.time > self.m_now_s:
                    self._later(playing.start_s + track_key.time, "track", key, track.end, playing.version)
        self._later(end_s, "complete", key, None, playing.version)

    def run(self, until_s: float | None = None) -> bool:
        """Play everything due up to ``until_s`` seconds (None: everything), reacting to each event as it comes. True
        where ``MAX_EVENTS`` cut it off with more due: the clock then stays at the last event played."""
        for _ in range(MAX_EVENTS):
            if not self._is_due(until_s):
                break
            at_s, _, kind, key, extra, version = heapq.heappop(self._m_queue)
            self.m_now_s = max(self.m_now_s, at_s)  # an event left over from a cut-off run is due late, not earlier
            if kind == "event":
                self.m_react(extra)
            elif kind == "track" and self.m_playing[key].version == version:
                self.m_react(SClockEvent("track", extra))
            elif kind == "complete" and self.m_playing[key].version == version:
                self._complete(key, self.m_playing[key])
            elif kind == "fire" and self.m_timers[key].version == version:
                self._fire(key, self.m_timers[key])
        if self._is_due(until_s):
            return True
        if until_s is not None:
            self.m_now_s = max(self.m_now_s, until_s)
        return False

    def _is_due(self, until_s: float | None) -> bool:
        return bool(self._m_queue) and (until_s is None or self._m_queue[0][0] <= until_s + 1e-9)

    def _complete(self, guid: str, playing: SPlaying) -> None:
        """An animation reached its end: it stops itself (``Stopped``), then ``Completed``."""
        playing.held_at = playing.seconds
        self.m_completed.add(guid)
        self._event(SClockEvent("animation", guid, STOPPED))
        self._event(SClockEvent("animation", guid, COMPLETED))

    def _fire(self, key, playing: SPlaying) -> None:
        """A Timer's interval has passed: ``OnFire``, and after the last one ``Stopped`` and ``Completed``."""
        playing.fires -= 1 if playing.fires > 0 else 0
        self._event(SClockEvent("timer", key, TIMER_FIRE))
        if playing.fires == 0:
            playing.held_at = playing.seconds
            self.m_completed.add(key)
            self._event(SClockEvent("timer", key, TIMER_STOPPED))
            self._event(SClockEvent("timer", key, TIMER_COMPLETED))
        elif playing.fires > 0 or self.m_is_looping:
            playing.start_s = self.m_now_s
            self._later(self.m_now_s + playing.seconds, "fire", key, None, playing.version)

    def sample(self, guid: str, now_s: float | None = None) -> list[tuple[int, object]]:
        """(end index, value) of the tracks of the animation ``guid`` at ``now_s`` (None: at its end), as far as it
        has played: a stopped or paused one holds where it stood."""
        playing = self.m_playing[guid]
        at_s = playing.local(playing.start_s + playing.seconds if now_s is None else now_s)
        return self.m_animations[guid].values_at(at_s)

    def unfinished(self) -> list[str]:
        """The started animations that still run or are paused, in the order they started."""
        found = [
            (playing.start_s, playing.order, guid)
            for guid, playing in self.m_playing.items()
            if playing.held_at is None or playing.is_paused
        ]
        return [guid for _, _, guid in sorted(found)]

    def values(self, now_s: float) -> list[tuple[int, object]]:
        """(end index, value) of every started animation at ``now_s``; a later entry wins: the held ones first, then
        the running ones in the order they started."""
        played = sorted(
            self.m_playing.items(), key=lambda item: (item[1].held_at is None, item[1].start_s, item[1].order)
        )
        return [value for guid, _ in played for value in self.sample(guid, now_s)]
