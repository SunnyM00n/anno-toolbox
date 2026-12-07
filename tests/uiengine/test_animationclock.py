"""``uiengine/animationclock``: Start, Stop, Pause and Resume of animations and Timers, the events they give in time
order, the keys of event tracks and the values the animations hold."""

from __future__ import annotations

from annotoolbox.uiengine import animationclock as clock
from annotoolbox.uiengine.animations import SAnimation, SKey, STrack

FADE, SHOW = "f0000000-0000-0000-0000-000000000001", "f0000000-0000-0000-0000-000000000002"
EVENT_NAMES = {clock.STARTED: "started", clock.STOPPED: "stopped", clock.PAUSED: "paused",
               clock.RESUMED: "resumed", clock.COMPLETED: "completed"}  # fmt: skip
TIMER_NAMES = {clock.TIMER_STARTED: "started", clock.TIMER_STOPPED: "stopped", clock.TIMER_FIRE: "fire",
               clock.TIMER_COMPLETED: "completed", clock.TIMER_PAUSED: "paused"}  # fmt: skip


def _fade(guid: str = FADE, tracks: list | None = None) -> SAnimation:
    """One second from 1 to 0 on end 0."""
    track = STrack(0, "00000001", [SKey(0.0, 1.0), SKey(1.0, 0.0)])
    return SAnimation({}, guid, guid, 60, 60, [track, *(tracks or [])])


class Played:
    """A clock whose events are written down with their time."""

    def __init__(self, found=(), values=lambda _key: (1.0, 1), is_looping: bool = True) -> None:
        self.m_events: list[tuple] = []
        self.m_clock = clock.CClock(list(found), self._react, values, is_looping)

    def _react(self, event: clock.SClockEvent) -> None:
        if event.kind == "animation":
            self.m_events.append((round(self.m_clock.m_now_s, 2), EVENT_NAMES[event.event]))
        elif event.kind == "timer":
            self.m_events.append((round(self.m_clock.m_now_s, 2), TIMER_NAMES[event.event]))
        elif event.kind == "track":
            self.m_events.append((round(self.m_clock.m_now_s, 2), f"track {event.key}"))

    def names(self) -> list[str]:
        return [name for _, name in self.m_events]


def test_a_natural_end_stops_and_then_completes_after_its_start():
    played = Played([_fade()])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run()
    assert played.m_events == [(0.0, "started"), (1.0, "stopped"), (1.0, "completed")]
    assert played.m_clock.sample(FADE) == [(0, 0.0)] and played.m_clock.unfinished() == []


def test_a_stop_holds_the_values_it_had_and_does_not_complete():
    played = Played([_fade()])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run(0.25)
    played.m_clock.act(FADE, clock.STOP)
    played.m_clock.run()
    assert played.m_clock.sample(FADE) == [(0, 0.75)]
    assert played.names() == ["started", "stopped"]
    played.m_clock.act(FADE, clock.STOP)  # stopped already: the event all the same
    played.m_clock.run()
    assert played.names()[-1] == "stopped" and played.m_clock.sample(FADE) == [(0, 0.75)]


def test_a_pause_keeps_the_time_and_a_resume_plays_on():
    played = Played([_fade()])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run(0.25)
    played.m_clock.act(FADE, clock.PAUSE)
    played.m_clock.run(5.0)
    assert played.m_clock.sample(FADE, 5.0) == [(0, 0.75)] and played.m_clock.unfinished() == [FADE]
    played.m_clock.act(FADE, clock.RESUME)
    played.m_clock.run()
    assert played.m_events[-1] == (5.75, "completed") and played.m_clock.sample(FADE) == [(0, 0.0)]


def test_an_event_track_acts_at_its_keys_time():
    played = Played([_fade(tracks=[STrack(3, "45432180", [SKey(0.5, None)])])])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run()
    assert played.m_events[1] == (0.5, "track 3")


def test_a_key_after_a_stop_does_not_fire():
    played = Played([_fade(tracks=[STrack(3, "45432180", [SKey(0.5, None)])])])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run(0.2)
    played.m_clock.act(FADE, clock.STOP)
    played.m_clock.run()
    assert "track 3" not in played.names()


def test_a_timer_fires_its_count_of_times_then_stops_and_completes():
    played = Played(values=lambda _key: (0.5, 2))
    played.m_clock.act_timer("t", clock.START)
    played.m_clock.run()
    assert played.m_events == [(0.0, "started"), (0.5, "fire"), (1.0, "fire"), (1.0, "stopped"), (1.0, "completed")]


def test_a_timer_of_no_executions_never_starts_and_one_of_no_interval_never_fires():
    none = Played(values=lambda _key: (0.5, 0))
    none.m_clock.act_timer("t", clock.START)
    none.m_clock.run()
    assert none.m_events == []
    still = Played(values=lambda _key: (0.0, 1))
    still.m_clock.act_timer("t", clock.START)
    still.m_clock.run()
    assert still.names() == ["started"]


def test_a_stopped_timer_completes_no_more_and_an_endless_one_ends_the_design_run():
    played = Played()
    played.m_clock.act_timer("t", clock.START)
    played.m_clock.run(0.5)
    played.m_clock.act_timer("t", clock.STOP)
    played.m_clock.run()
    assert played.names() == ["started", "stopped"]
    once = Played(values=lambda _key: (0.1, -1), is_looping=False)
    once.m_clock.act_timer("t", clock.START)
    once.m_clock.run()
    assert once.names() == ["started", "fire"]


def test_a_loop_of_starts_ends_in_a_design_run_and_plays_on_otherwise():
    for is_looping, expected in ((False, 1), (True, 3)):
        played = Played([_fade()], is_looping=is_looping)
        played.m_clock.act(FADE, clock.START)
        for _ in range(3):
            played.m_clock.run(played.m_clock.m_now_s + 1.0)
            played.m_clock.act(FADE, clock.START)
        assert played.names().count("completed") == expected


def test_a_restart_while_playing_begins_at_zero():
    played = Played([_fade()])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run(0.75)
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run(1.0)
    assert played.m_clock.sample(FADE, 1.0) == [(0, 0.75)]


def test_a_chain_that_feeds_itself_is_cut_off_without_time_moving_back_and_said_so():
    """A 0 s animation its own ``Completed`` starts again: the clock jumped to the asked time and then back."""
    seen: list[float] = []

    def react(event: clock.SClockEvent) -> None:
        seen.append(played.m_now_s)
        if event.kind == "animation" and event.event == clock.COMPLETED:
            played.act(FADE, clock.START)

    played = clock.CClock([SAnimation({}, FADE, FADE, 60, 0, [])], react)
    played.act(FADE, clock.START)
    assert played.run(1.0) is True and played.m_now_s == 0.0
    assert played.run(2.0) is True and played.m_now_s == 0.0
    assert seen == sorted(seen)
    quiet = clock.CClock([_fade()], lambda _event: None)
    quiet.act(FADE, clock.START)
    assert quiet.run(2.0) is False and quiet.m_now_s == 2.0


def test_the_later_start_wins_over_a_held_one():
    played = Played([_fade(), _fade(SHOW)])
    played.m_clock.act(FADE, clock.START)
    played.m_clock.run(0.5)
    played.m_clock.act(FADE, clock.STOP)
    played.m_clock.act(SHOW, clock.START)
    played.m_clock.run(0.75)
    assert played.m_clock.values(0.75)[-1] == (0, 0.75)
