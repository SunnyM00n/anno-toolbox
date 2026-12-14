"""``AutoClose`` and ``AutoCloseException``: a press elsewhere closes the popup, unless an exception names it."""

from __future__ import annotations

from tests.uiengine.components.interactionfakes import frame_of, hit

from annotoolbox.uiengine.components import autoclose, interactions

POPUP, EXCEPTION = 3, 4


def _popup(group: int):
    return hit("Popup", {(POPUP, autoclose.ID): group}, at=(0.0, 0.0))


def _opener(group: int):
    return hit("Opener", {(EXCEPTION, autoclose.TARGET): group}, at=(300.0, 0.0))


def test_a_press_outside_the_popup_closes_it():
    popup = _popup(7)
    world = hit("World", at=(500.0, 0.0))
    assert autoclose.closing([(popup, POPUP)], [], [world]) == [(popup, POPUP)]


def test_a_press_inside_the_popup_or_what_it_holds_does_not_close_it():
    popup = _popup(7)
    inner = hit("Button", at=(10.0, 10.0), parent=popup.trail)
    assert autoclose.closing([(popup, POPUP)], [], [popup]) == []
    assert autoclose.closing([(popup, POPUP)], [], [inner]) == []


def test_a_widget_with_the_popups_id_as_exception_keeps_it_open_even_inside_it():
    popup, opener = _popup(7), _opener(7)
    inside = hit("Icon", parent=opener.trail)
    assert autoclose.closing([(popup, POPUP)], [(opener, EXCEPTION)], [opener]) == []
    assert (
        autoclose.closing([(popup, POPUP)], [(opener, EXCEPTION)], [inside]) == []
    )  # the exception covers its subtree


def test_an_exception_of_another_id_does_not_protect_the_popup():
    popup, opener = _popup(7), _opener(8)
    assert autoclose.closing([(popup, POPUP)], [(opener, EXCEPTION)], [opener]) == [(popup, POPUP)]


def test_a_press_gives_the_close_event_to_the_popup_outside_which_it_lands(carries):
    popup, world, opener = _popup(7), hit("World", at=(500.0, 0.0)), _opener(7)
    carries("Popup", {autoclose.GUID: POPUP})
    carries("Opener", {autoclose.EXCEPTION: EXCEPTION})
    session, frame = interactions.SSession(), frame_of(popup, world, opener)
    assert interactions.pressed(None, frame, session, [world]) == {popup.trail: {(POPUP, autoclose.CLOSE): True}}
    assert interactions.pressed(None, frame, session, [popup]) == {}
    assert interactions.pressed(None, frame, session, [opener]) == {}
