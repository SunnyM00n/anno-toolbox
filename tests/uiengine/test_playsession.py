"""uiengine.playsession: the play mode's values without a window (what a frame draws, changed choices, the pointer,
the span cache, the components' values)."""

from __future__ import annotations

from types import SimpleNamespace

from annotoolbox.uiengine import playsession
from annotoolbox.uiengine.components import interactions


def test_drawn_lists_what_the_items_show_and_nothing_for_no_frame():
    item = SimpleNamespace(kind="image", matrix=1, size=(2, 3), alpha=1.0, color=None, picture="p", text="")
    assert playsession.drawn(SimpleNamespace(items=[item])) == [("image", 1, (2, 3), 1.0, None, "p", "")]
    assert playsession.drawn(None) == []


def test_changed_choices_include_a_name_that_exists_in_one_set_only():
    assert playsession.changed_choices({"a": 1, "b": 2}, {"a": 1, "b": 3, "c": 4}) == {"b", "c"}
    assert playsession.changed_choices({}, {}) == set()


def test_a_pointer_is_a_pair_or_none():
    assert playsession.pointer_of(None) is None
    assert playsession.pointer_of(SimpleNamespace(x=lambda: 1.5, y=lambda: 2.5)) == (1.5, 2.5)
    assert playsession.hits(None, None, None) == []  # no pointer, nothing under it


def test_the_span_cache_reads_each_file_once_and_reports_a_timer(monkeypatch):
    read = []
    monkeypatch.setattr(playsession.animationrun, "play_span", lambda ctx, root: read.append(root) or (root, root > 1))
    monkeypatch.setattr(playsession.playstate, "walk_spans", lambda spans: [SimpleNamespace(key="b")])
    files = SimpleNamespace(root=lambda key: {"a": 1, "b": 2}[key])
    frame = SimpleNamespace(spans=[])
    cache = playsession.CSpanCache()
    assert cache.longest(frame, files, object(), "a") == 2 and cache.m_has_timer
    cache.longest(frame, files, object(), "a")
    assert read == [1, 2] or read == [2, 1]  # each file once, however often it is asked
    cache.forget()
    assert cache.m_longest == {}
    assert cache.longest(None, None, None, "a") == 0.0 and not cache.m_has_timer  # no game: no span


def test_the_clock_decisions_follow_the_play_state():
    state = playsession.playstate.CPlayState()
    assert playsession.latest_change(state, "f") is None
    state.m_since["f"] = {"a": 1.0, "b": 2.5}
    assert playsession.latest_change(state, "f") == 2.5
    assert playsession.is_still(True, False, (None, []), None)  # nothing drawn before or after
    assert not playsession.is_still(False, False, (None, []), None)  # not a tick
    assert not playsession.is_still(True, True, (None, []), None)  # a Timer may fire
    assert not playsession.is_still(True, False, RuntimeError("x"), None)  # a failed replay


def test_an_outcome_is_kept_and_the_hover_is_taken():
    state = playsession.playstate.CPlayState()
    outcome = SimpleNamespace(kept=[], scrolls=[], removals=[])
    playsession.keep_outcome(state, "f", outcome, 1.0)
    playsession.pass_values(state, "f", {"t": {"k": 1}}, 2.0)
    assert state.m_passing == {"t": {"k": 1}}


def test_component_values_merge_the_press_and_the_pulse_and_the_buttons(monkeypatch):
    monkeypatch.setattr(interactions, "buttons", lambda ctx, frame, session, left, right: {"t": {"down": True}})
    state = playsession.SInput(press_values={"t": {"Close": 1}}, pulse={"u": {"Accept": True}})
    found = playsession.component_values(None, None, None, state)
    assert found == {"t": {"Close": 1, "down": True}, "u": {"Accept": True}}
