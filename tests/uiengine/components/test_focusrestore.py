"""``FocusRestore``: the popup remembers where the focus came from and went, and gives it back on ``RestoreFocus``."""

from __future__ import annotations

from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine.components import focusrestore, interactions

UID = 6


def _popup(values: dict | None = None):
    return hit("Popup", {**(values or {})}, at=(300.0, 0.0))


def _inside(popup):
    return (*popup.trail, ("Close", None))


def test_the_focus_that_entered_the_popup_is_saved_as_the_outer_one_and_given_back_from_inside():
    popup, outside = _popup(), (("Button", None),)
    saved = focusrestore.SSaved()
    focusrestore.note(saved, [(popup, UID)], outside, _inside(popup))
    assert saved.outer == {popup.trail: outside}
    assert focusrestore.restored(saved, popup, UID, outside) == (False, None)  # an outer one acts from inside only
    assert focusrestore.restored(saved, popup, UID, _inside(popup)) == (True, outside)
    assert focusrestore.restored(saved, popup, UID, _inside(popup)) == (False, None)  # restoring forgets it


def test_a_focus_that_came_from_nowhere_is_saved_as_none():
    popup, saved = _popup(), focusrestore.SSaved()
    focusrestore.note(saved, [(popup, UID)], None, _inside(popup))
    assert focusrestore.restored(saved, popup, UID, _inside(popup)) == (True, None)


def test_the_focus_that_left_the_popup_is_the_inner_one_and_acts_from_outside():
    popup = _popup({(UID, focusrestore.TYPE): focusrestore.INNER})
    inside, outside = _inside(popup), (("Button", None),)
    saved = focusrestore.SSaved()
    focusrestore.note(saved, [(popup, UID)], inside, outside)
    assert focusrestore.restored(saved, popup, UID, inside) == (False, None)
    assert focusrestore.restored(saved, popup, UID, outside) == (True, inside)


def test_a_popup_saves_only_what_its_type_asks_for():
    outer = hit("Outer")
    inner = hit("Inner", {(UID, focusrestore.TYPE): focusrestore.INNER})
    neither = hit("Neither", {(UID, focusrestore.TYPE): 0x12345678})
    outside = (("Button", None),)
    saved = focusrestore.SSaved()
    for popup in (outer, inner, neither):
        focusrestore.note(saved, [(popup, UID)], outside, _inside(popup))  # enters
        focusrestore.note(saved, [(popup, UID)], _inside(popup), outside)  # leaves
    assert saved.outer == {outer.trail: outside} and saved.inner == {inner.trail: _inside(inner)}
    assert focusrestore.restored(saved, neither, UID, outside) == (False, None)


def test_a_saved_focus_is_kept_unless_the_component_allows_overwriting():
    first, second = (("A", None),), (("B", None),)
    for allowed, wanted in ((False, first), (True, second)):
        popup = _popup({(UID, focusrestore.OVERWRITE): allowed})
        saved = focusrestore.SSaved()
        focusrestore.note(saved, [(popup, UID)], first, _inside(popup))
        focusrestore.note(saved, [(popup, UID)], _inside(popup), None)
        focusrestore.note(saved, [(popup, UID)], second, _inside(popup))
        assert saved.outer[popup.trail] == wanted


def test_the_fired_event_takes_the_focus_back(carries):
    popup, outside = _popup(), hit("Button")
    carries("Popup", {focusrestore.GUID: UID})
    session = interactions.SSession()
    frame = frame_of(outside, popup)
    interactions.focus_moved(None, frame, session, outside.trail, _inside(popup))
    assert interactions.fired(None, frame, session, 0.0, _inside(popup)).focus is None
    fired = frame_of(outside, _popup({(UID, focusrestore.RESTORE): True}))
    assert interactions.fired(None, fired, session, 0.0, _inside(popup)).focus == outside.trail
    assert interactions.fired(None, fired, session, 0.1, _inside(popup)).focus is None  # a true event fires once


def test_a_saved_none_clears_the_focus(carries):
    popup = _popup({(UID, focusrestore.RESTORE): True})
    carries("Popup", {focusrestore.GUID: UID})
    session, frame = interactions.SSession(), frame_of(popup)
    interactions.focus_moved(None, frame, session, None, _inside(popup))
    out = interactions.fired(None, frame, session, 0.0, _inside(popup))
    assert out.is_focus_cleared and out.focus is None
