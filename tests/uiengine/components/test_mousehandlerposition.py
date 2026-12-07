"""``MouseHandlerPosition``: in Play mode the pointer's place in the widget as a fraction of its box, kept within 0..1;
at rest the declared value stays."""

from __future__ import annotations

import pytest
from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine import playinput
from annotoolbox.uiengine.components import interactions, lookup
from annotoolbox.uiengine.components import mousehandlerposition as m

UID = 4


def _widget(at=(100.0, 50.0), size=(200.0, 80.0), **values):
    held = {(UID, m.SIZE_OVERRIDE): values["override"]} if "override" in values else {}
    held.update({(m.SCALE,): values["scale"]} if "scale" in values else {})
    held.update({(m.PIVOT,): values["pivot"]} if "pivot" in values else {})
    return hit("Bar", held, at=at, size=size)


def test_the_pointer_is_a_fraction_of_the_widgets_box():
    assert m.relative(_widget(), UID, (200.0, 70.0)) == pytest.approx((0.5, 0.25))  # 100/200, 20/80
    assert m.relative(_widget(), UID, (100.0, 50.0)) == (0.0, 0.0)


def test_the_fraction_stays_within_zero_and_one():
    assert m.relative(_widget(), UID, (900.0, -40.0)) == (1.0, 0.0)


def test_the_size_override_is_the_box_unless_it_is_zero_and_the_scale_widens_it():
    assert m.relative(_widget(override=(100.0, 40.0)), UID, (150.0, 70.0)) == pytest.approx((0.5, 0.5))
    assert m.relative(_widget(override=(0.0, 0.0)), UID, (200.0, 70.0)) == pytest.approx((0.5, 0.25))  # own size
    assert m.relative(_widget(scale=(2.0, 1.0, 1.0)), UID, (200.0, 70.0)) == pytest.approx((0.25, 0.25))


def test_the_pivot_point_is_the_origin_of_the_fraction():
    assert m.relative(_widget(pivot=(100.0, 0.0, 0.0)), UID, (200.0, 70.0)) == pytest.approx((0.0, 0.25))


def test_nothing_is_written_without_a_box_to_divide_by():
    assert m.relative(_widget(size=(0.0, 80.0)), UID, (200.0, 70.0)) is None
    assert m.relative(_widget(scale=(-1.0, 1.0, 1.0)), UID, (200.0, 70.0)) is None
    assert m.relative(_widget(override=(100.0, -4.0)), UID, (200.0, 70.0)) is None


def test_the_pointer_over_the_widget_gives_the_dispatcher_its_value_and_a_resting_one_none(carries):
    carries("Bar", {m.MOUSE_HANDLER_POSITION_GUID: UID})
    bar = _widget()
    held = interactions.hovering(None, [bar], (200.0, 70.0))[bar.trail]
    assert held[(UID, m.RELATIVE_MOUSE_POSITION)] == pytest.approx((0.5, 0.25))
    assert interactions.hovering(None, [], (200.0, 70.0)) == {}  # the pointer elsewhere: the declared value stays


def test_the_kind_computes_nothing_for_the_scope_and_says_what_waits_for_the_pointer():
    assert lookup.KINDS[m.MOUSE_HANDLER_POSITION_GUID].outputs == {}
    assert "pointer" in lookup.PENDING[m.MOUSE_HANDLER_POSITION_GUID]


def test_a_button_held_after_a_press_on_the_widget_turns_its_flag_on(carries):
    carries("Bar", {m.MOUSE_HANDLER_POSITION_GUID: UID})
    bar, other = _widget(), hit("Other")
    session = interactions.SSession()
    left = interactions.button_trails(None, [other, bar])
    assert left == {bar.trail}  # a press lands on the topmost widget with a handler, here this one
    carries("Over", {playinput.MOUSE[0]: 9})
    assert interactions.button_trails(None, [bar, hit("Over")]) == frozenset()  # another handler is on top of it
    assert interactions.button_trails(None, [bar, other]) == {bar.trail}  # a widget without a handler is no cover
    got = interactions.buttons(None, frame_of(bar, other), session, left, frozenset())
    assert got == {bar.trail: {(UID, m.IS_LEFT_MOUSE_DOWN): True}}
    both = interactions.buttons(None, frame_of(bar), session, left, left)
    assert both[bar.trail] == {(UID, m.IS_LEFT_MOUSE_DOWN): True, (UID, m.IS_RIGHT_MOUSE_DOWN): True}
    assert interactions.buttons(None, frame_of(bar), session, frozenset(), frozenset()) == {}  # released: declared
